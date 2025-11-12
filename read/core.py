# -*- encoding: utf-8 -*-
'''
Created on 2024/10/31 15:22:42

@author: BOJUN WANG
'''
import os
import copy
import datetime
import xarray as xr
import numpy as np
import pandas as pd
from typing import Union, Callable, Any, List, Dict
from joblib import Parallel, delayed

from .read_config import output_prefix, folder_mapping, get_outpath
from .read_functions import tprint, check_files, composite_data, interp1d_data, convert_unit, extract_files
from .read_functions import convert_source_totiff, convert_source_totxt, convert_tiff_totxt
from .read_functions import convert_source_topng, convert_tiff_topng
from .read_functions import read_tiff


class Reader_OBS_sep(object):
	def __init__(self, time_start:Union[datetime.datetime, pd.Timestamp], length:int, interval:int, dsname:str, **kwargs):
		'''
		适用于 各个变量单独文件 的数据获取
		
		:param time_start: 开始时间
		:param length: 长度, hours
		:param interval: 间隔, hours
		'''
		self.dsname: str = dsname
		# 文件信息
		self.file_root: str
		self.file_format: str
		self.file_re: str
		self.file_interval: int
		self.file_timefmt: str
		self.time_start: Union[datetime.datetime, pd.Timestamp] = pd.to_datetime(time_start)
		self.time_end: Union[datetime.datetime, pd.Timestamp]
		self.time_range: pd.DatetimeIndex
		self.time_length: int = length
		self.time_length_sec: int = int(length*3600)
		self.time_interval: int = interval
		self.time_interval_sec: int = int(interval*3600)
		self.time_check: bool = False
		self.renames: dict = {}
		self.units: dict = {}
		self.other_vars: dict  = {}
		self.obs_interval: int
		self.tar_file_groups: int = 0
		self.file_infos: list[dict] = []
		self.files: list[Union[list, None]] = []
		self.time_ranges:list[tuple[Union[pd.Timestamp, None], Union[pd.Timestamp, None]]] = []
		self.lon : Union[float, None] = None
		self.lat : Union[float, None] = None
		self.data_shape : tuple[Union[float, None], Union[float, None]] = (None, None)
		self.data_extent : list[float, float, float, float] = [None, None, None, None]
		self.get_filepath: Callable[[pd.DatetimeIndex, bool, Any], str]
		self.get_data: Callable[[str, str, bool, str], np.ndarray]
		self.outroot : Union[str, None] = kwargs.get('outroot', output_prefix)
		self.tifroot : Union[str, None] = kwargs.get('tifroot', self.outroot)
		self.pngroot : Union[str, None] = kwargs.get('pngroot', self.outroot)
		self.pngborder : Union[str, None] = kwargs.get('pngborder', None)
		self.txtroot : Union[str, None] = kwargs.get('txtroot', self.outroot)
		self.region : Union[str, None] = kwargs.get('region', None)
		self.data_type : Union[str, None] = kwargs.get('data_type', 'scene')
		self.extent : Union[list, None] = kwargs.get('extent', None)
		self.res : Union[float, None] = kwargs.get('res', None)
		self.ignore_na : bool = kwargs.get('ignore_na', True)
		self.folder_mapping : dict = copy.deepcopy(folder_mapping)
		self.folder_mapping.update(kwargs.get('folder_mapping', {}))
		self.zone : str = kwargs.get('zone', None)
		self.ignore_exists:bool = kwargs.get('ignore_exists', True)		# 是否忽略已存在的 TIFF, 若忽略，则覆盖，默认忽略
		pass
	
	def composite_data(self, data_list: List[Dict], varname: str, method: str, to_tiff: bool = True):
		return composite_data_from_datalist(self, data_list, varname, method, to_tiff)
	
	def composite_prec_from_ptype(self, ptype_list, prec_list, snowfall_list=None, to_tiff=True):
		return composite_prec_from_ptype(self, ptype_list, prec_list, snowfall_list, to_tiff)
	
	def composite_prec_from_temp(self, ptype_list, prec_list, snowfall_list=None, to_tiff=True):
		return composite_prec_from_temp(self, ptype_list, prec_list, snowfall_list, to_tiff)
	
	def composite_preclev(self, prec_list, to_tiff, to_txt):
		return composite_preclev(self, prec_list, to_tiff, to_txt)
	
	def composite_winslev(self, wins_list, to_tiff, to_txt):
		return composite_winslev(self, wins_list, to_tiff, to_txt)
	
	def save_to_png(self, data_dict: dict, **kwargs):
		# return save_to_png(self, data_dict, **kwargs)
		return None
	
	def extract_storm(self, read=True, to_tiff=True, to_txt=False, n_jobs=None):
		return self.extract_data('storm', 'first', read=False, to_tiff=False, to_txt=False)
	
	def save_to_txt(self, data_dict: dict, **kwargs):
		return save_to_txt(self, data_dict, **kwargs)
	
	def save_to_tiff(self, data_dict: dict, **kwargs):
		return save_to_tiff(self, data_dict, **kwargs)
	
	def extract_single_data_dict(self, variable, method, read, to_tiff, to_txt, epoch_infos, cal_func, varlist, **kwargs):
		data_dict = copy.deepcopy(epoch_infos)
		lon=None; lat=None; unit=None; data=None
		files=[]
		# epoch_infos['files']: None / [t1, t2, ...] / [t1[v1, v2, ..], t2[v1, v2, ..], ...]
		if not check_files(epoch_infos['files']):
			# epoch_infos['files'] 不能为None或者空，也不能全是None
			pass
		
		else:
			arr_list = []
			if method in ['diff']:
				files.append(epoch_infos['files'][0])
				files.append(epoch_infos['files'][-1])
			elif method in ['diffs', 'mean']:
				files.extend(epoch_infos['files'])
			elif method in ['first']:
				files.append(epoch_infos['files'][0])
			elif method in ['last']:
				files.append(epoch_infos['files'][-1])
			elif method in ['sum', 'max', 'min', 'avg']:
				files.extend(epoch_infos['files'][1:])
			else:
				files.extend(epoch_infos['files'][:-1])
			
			for file_item in files:
				if cal_func is None:
					file = file_item
					arr = self.get_data(file_item, variable=variable)
				else:
					# 多个变量计算得到
					arr_args = list()
					for var, file in zip(varlist, file_item):
						arr_var = self.get_data(file, variable=var)
						arr_args.append(arr_var)
					try:
						arr = cal_func(*arr_args)
					except Exception as e:
						print(*arr_args)
						print(cal_func, varlist)
						print(f"[ERROR] 计算多个变量时出错 {e}, 请检查函数和数据 ↑ ")
						arr = None
				
				if lon is None or lat is None:
					if file is not None:
						lon = self.get_data(file, variable=varlist[0], attribute='lon')
						lat = self.get_data(file, variable=varlist[0], attribute='lat')
				
				arr_list.append(arr)
			
			arr_list = interp1d_data(arr_list, method)
			data = composite_data(arr_list, method=method)
		
		if data is not None:
			# 单位换算
			if variable in self.units:
				data, unit = convert_unit(data, self.units[variable])
			# 保留小数
			data = np.round(data, 3)
		
		data_dict.update({
			'data': data,
			'method': method,
			'variable': variable, 
			'unit': unit, 
			'lon': lon,
			'lat': lat,
			'files': files,
			'tiff_path': None, 
		})
		
		# 特殊的变量命名 
		if method in ['min', 'max']:
			if variable.lower() in ['t2', 't2m', 'tmp', 'temp']:
				data_dict.update({'variable': f't{method}'})
			else:
				data_dict.update({'variable': f'{variable}_{method}'})
		else:
			pass
		
		if to_tiff:
			# print(f"[Convert to TIFF -> ({variable}, '{method}')]")
			tiff_path = self.save_to_tiff(data_dict)
			data_dict.update({'tiff_path': tiff_path})
		
		if to_txt:
			# print(f"[Convert to TIFF -> ({variable}, '{method}')]")
			txt_path = self.save_to_txt(data_dict)
			data_dict.update({'txt_path': txt_path})
		
		return data_dict
	
    
	def extract_data(self, variable, method, read=True, to_tiff=True, to_txt=False, n_jobs=None, **kwargs):
		'''
		根据变量名 `variable` 获取并合成数据, 合成方法为 `method`
		'''
		print(f"[Load Data Group -> ({variable}, '{method}')]")
		
		if variable=='storm' and read and not kwargs.get('called', False):
			return self.extract_storm(read=read, to_tiff=to_tiff, to_txt=to_txt, n_jobs=n_jobs)
		
		if isinstance(variable, dict):
			var_info = list(variable.values())[0]
			variable = list(variable.keys())[0]
		else:
			var_info = self.other_vars.get(variable, variable)
		
		if not isinstance(var_info, str):
			cal_func, varlist = var_info
			file_infos = self.extract_file_infos(varlist)
		else:
			cal_func = None
			varlist = [variable]
			file_infos = self.extract_file_infos(variable)
		
		# print(cal_func)
		# print(varlist)
		# print(file_infos)
		
		kwargs_extract = dict(
			variable=variable, method=method, 
			read=read, to_tiff=to_tiff, to_txt=to_txt,
			cal_func=cal_func, varlist=varlist)
		
		if isinstance(n_jobs, int) and n_jobs > 0:
			data_list:list[dict] = Parallel(n_jobs=n_jobs)(
				delayed(self.extract_single_data_dict)(epoch_infos=epoch_infos, **kwargs_extract) for epoch_infos in file_infos
			)
		else:
			data_list:list[dict] = [self.extract_single_data_dict(epoch_infos=epoch_infos, **kwargs_extract) for epoch_infos in file_infos]
		
		data_list = sorted(data_list, key=lambda x:x.get("time_start",None))
		return data_list
	
	
	def extract_tiff(self, variable, method, read=True, to_txt=True, to_png=False, n_jobs=None, **kwargs):
		'''
		根据变量名 `variable` 获取并合成数据, 合成方法为 `method`
		'''
		print(f"[Load TIFF -> ({variable}, '{method}')]")
		
		if isinstance(variable, dict):
			var_info = list(variable.values())[0]
			variable = list(variable.keys())[0]
		else:
			var_info = self.other_vars.get(variable, variable)
		
		if not isinstance(var_info, str):
			cal_func, varlist = var_info
			file_infos = self.extract_file_infos(varlist)
		else:
			cal_func = None
			varlist = [variable]
			file_infos = self.extract_file_infos(variable)
		
		kwargs_extract = dict(
			variable=variable, method=method, 
			read=True, to_tiff=True, to_txt=to_txt, to_png=to_png, 
			cal_func=cal_func, varlist=varlist, **kwargs
		)
		tiff_list = []
		for epoch_infos in file_infos:
			tiff_dict = copy.deepcopy(epoch_infos)
			tiff_dict.update({'data': None, 'variable': variable, })
			# 特殊的变量命名 
			if method in ['min', 'max']:
				if variable.lower() in ['t2', 't2m', 'tmp', 'temp']:
					tiff_dict.update({'variable': f't{method}'})
				else:
					tiff_dict.update({'variable': f'{variable}_{method}'})
			
			tiff_path = self.save_to_tiff(tiff_dict)
			
			if tiff_path is None and variable == 'storm':
				return self.extract_storm(read=read, to_tiff=True, to_txt=to_txt, n_jobs=n_jobs)
			
			elif tiff_path is None:
				tiff_dict.update(self.extract_single_data_dict(epoch_infos=epoch_infos, **kwargs_extract))
			
			else:
				# 1. 更新 tiff 路径
				tiff_dict.update(tiff_path=tiff_path)
				# 2. 转 txt
				if to_txt:
					tiff_dict.update(txt_path=self.save_to_txt(tiff_dict, **kwargs))
				# 3. 转 png
				if to_png:
					tiff_dict.update(png_path=self.save_to_png(tiff_dict, **kwargs))
				if read is True:
					lon, lat, data = read_tiff(tiff_path)
					tiff_dict.update(data=data, lon=lon, lat=lat)
			
			tiff_list.append(tiff_dict)
		
		return tiff_list
	
	
	def extract_field_info(self):
		# print("[Get `LON, LAT` infos]")
		
		self.lon    = None
		self.lat    = None
		self.data_shape  = None
		self.data_extent = None
		
		# 文件获取方式 1 (Reader_OBS_sep, 适用于 各个变量单独文件 的数据获取)
		file0 = None
		for tstamp in self.time_range:
			file0 = self.get_filepath('lon', tstamp)
			if file0 is not None:
				break
		
		# 文件获取方式 2 (Reader_OBS_com, 适用于 各个变量存放于一个文件 的数据获取)
		# files = [file for sublist in self.files if check_files(sublist) for file in sublist]
		# if len(files) == 0: file0 = None
		# else： file0 = files[0]
		
		if file0 is None:
			print(f"[ERROR] 获取 LON, LAT 信息失败: 缺失相关时间段的数据文件")
			return
		
		try:
			# 读取数据
			self.lon   = self.get_data(file0, variable='lon', select=True)
			self.lat   = self.get_data(file0, variable='lat', select=True)
			self.data_shape = self.get_data(file0, variable='any', select=True).shape
			
			self.data_extent = [
				np.nanmin(self.lon), np.nanmax(self.lon), 
				np.nanmin(self.lat), np.nanmax(self.lat)]
			
			print(f"[Field Infos: Extent: {self.data_extent}, Shape: {self.data_shape}]")
			
		except Exception as e:
			print(f"[ERROR] 获取 LON, LAT 信息失败: {e}")
			return
	
	
	def check_time(self):

		self.obs_interval_sec = int(self.obs_interval*3600)

		# 检查结束时间是否与时间间隔匹配
		if (self.time_length_sec % self.time_interval_sec) != 0:
			time_length_new = self.time_length + (self.time_interval - (self.time_length_sec % self.time_interval_sec))
			print(f"[WARNING] 输入的 (length, interval) 不匹配, 已自动更正为: ({time_length_new}, {self.time_interval})")
			self.time_length = time_length_new
			self.time_length_sec = int(self.time_length*3600)
		
		# 生成时间数组
		self.time_end = self.time_start + pd.Timedelta(seconds=self.time_length_sec)
		self.time_range = pd.date_range(self.time_start, self.time_end, freq=f'{self.time_interval}h')
		
		if self.time_length < self.time_interval:
			print("[ERROR] 输入的时间有误: 时间跨度应大于等于 `interval`")
			return False
		
		if self.time_length < 0:
			print("[ERROR] 输入的时间有误: `time_length >= 0 hour`")
			return False
		
		if (self.time_interval_sec % self.obs_interval_sec) != 0:
			print(f"[ERROR] 数据间隔为逐 {self.obs_interval} 小时, 输入的间隔应为数据间隔的`倍数`!")
			return False
		
		return True
	
	
	def extract_base_infos(self):
		self.tar_file_groups = len(self.time_range) - 1
		self.time_ranges = [(None, None)] * self.tar_file_groups
		self.file_infos = []
		for i in range(self.tar_file_groups):
			time_start_i = self.time_range[i]
			time_stop_i = self.time_range[i+1]
			self.time_ranges[i] = (time_start_i, time_stop_i)
			file_info_i = {
				'time_start': time_start_i, 
				'time_stop': time_stop_i,
				'file_counts':0,
				'files': []
			}
			self.file_infos.append(file_info_i)
	
	
	def extract_file_infos(self, variables: Union[str, list[str]]):
		
		if isinstance(variables, str):
			varlist = [variables]
		else:
			varlist = variables
		
		file_groups = 0
		files = [[]] * self.tar_file_groups
		file_counts = 0
		tar_file_counts = (len(self.time_range)-1) * int(self.time_interval / self.obs_interval + 1) * len(varlist)
		file_infos = copy.deepcopy(self.file_infos)
		
		if not self.time_check:
			print(f"[WARNING] Time_Check is False, 请检查输入的时间、跨度和间隔等信息是否恰当")
			return
		
		for i in range(self.tar_file_groups):
			start_i, stop_i = self.time_ranges[i]
			
			# 获取文件的列表，一组变量放在一个 files
			# files: [list_var1, list_var2, ..., list_varN]
			# files: (len(varlist), len(epoch))
			# [[t1v1, t2v1], 	... v1
			#  [t1v2, t2v2], 	... v2
			#  [t1v3, t2v3], ]	... v3
			files_i = []
			all_valid = True
			for var in varlist:
				print(f"[Get Files -> {tprint(start_i)} - {tprint(stop_i)}]")
				times = pd.date_range(start_i, stop_i, freq=f"{self.file_interval}h")
				files_var = extract_files(self.get_filepath, time_range=times, varname=var, ignore_na=self.ignore_na)
				# start_i ~ stop_i
				# files_var 
				if not check_files(files_var):
					files_i.append(None)
					all_valid = False
				else:
					files_i.append(files_var)
			
			# 判断变量是否存在没有文件的情况
			if not all_valid:
				continue
			
			if isinstance(variables, str):
				files_i = files_i[0]
				file_counts_i = sum(1 for f in files_i if f is not None)
			else:
				# files: [list_t1, list_t2, ..., list_tM]
				# files: (len(epoch), len(varlist))
				# [[t1v1, t1v2, t1v3],		... t1
				#  [t2v1, t2v2, t2v3], ]	... t2
				files_i = [list(item) for item in zip(*files_i)]  # 转置
				file_counts_i = sum(1 for flist in files_i for f in flist if f is not None)
			
			file_counts += file_counts_i
			file_groups += 1
			files[i] = files_i
			file_infos[i].update({
				'file_counts': file_counts_i,
				'files':files_i, 
			})
		
		if file_counts == tar_file_counts:
			print(
				f"[INFO] 成功获取所需的所有文件!", 
				f"文件组:({file_groups}/{self.tar_file_groups}) 文件数:({file_counts}/{tar_file_counts})")
		else:
			print(
				f"[WARNING] 文件获取存在缺失!",
				f"文件组:({file_groups}/{self.tar_file_groups}) 文件数:({file_counts}/{tar_file_counts})")
		
		return file_infos


class Reader_Fcst(object):
	def __init__(
		self, 
		time_start:Union[datetime.datetime, pd.Timestamp], 
		length:int, 
		interval:int, 
		dsname:str, 
		**kwargs
	):
		'''
		:param time_start: 开始时间
		:param length: 长度, hours
		:param interval: 间隔, hours
		'''
		self.dsname: str = dsname
		# 文件信息
		self.file_root: str
		self.file_format: str
		self.file_re: str
		self.file_interval: int
		self.file_fbtfmt: str
		self.file_ybtfmt: str
		self.time_start: Union[datetime.datetime, pd.Timestamp] = pd.to_datetime(time_start)
		self.time_end: Union[datetime.datetime, pd.Timestamp]
		self.time_range: pd.DatetimeIndex
		self.time_length: int = length
		self.time_interval: int = interval
		self.time_length_sec: int = int(length*3600)
		self.time_interval_sec: int = int(interval*3600)
		self.time_init:Union[datetime.datetime, pd.Timestamp] = kwargs.get('time_init', None)
		self.time_check: bool = False
		self.renames: dict = {}
		self.units: dict = {}
		self.other_vars: dict  = {}
		self.fcst_length: int
		self.fcst_interval: int
		self.fcst_inithours: list[int]
		self.file_counts: int = 0
		self.file_groups: int = 0
		self.tar_file_counts: int = 0
		self.tar_file_groups: int = 0
		self.tar_fb_times: list[Union[datetime.datetime, pd.Timestamp]] = []
		self.file_infos: list[dict] = []
		self.files: list[Union[list, None]] = []
		self.fb_times:list[Union[pd.Timestamp, None]] = []
		self.time_ranges:list[tuple[Union[pd.Timestamp, None], Union[pd.Timestamp, None]]] = []
		self.lon : Union[float, None] = None
		self.lat : Union[float, None] = None
		self.data_shape : tuple[Union[float, None], Union[float, None]] = (None, None)
		self.data_extent : list[float, float, float, float] = [None, None, None, None]
		self.get_filepath: Callable[[pd.DatetimeIndex, bool, Any], str]
		self.get_data: Callable[[str, str, bool, str], np.ndarray]
		self.outroot : Union[str, None] = kwargs.get('outroot', output_prefix)
		self.tifroot : Union[str, None] = kwargs.get('tifroot', self.outroot)
		self.pngroot : Union[str, None] = kwargs.get('pngroot', self.outroot)
		self.pngborder : Union[str, None] = kwargs.get('pngborder', None)
		self.txtroot : Union[str, None] = kwargs.get('txtroot', self.outroot)
		self.region : Union[str, None] = kwargs.get('region', None)
		self.data_type : Union[str, None] = kwargs.get('data_type', 'forecast')
		self.extent : Union[list, None] = kwargs.get('extent', None)
		self.res : Union[float, None] = kwargs.get('res', None)
		self.same_fcstset : bool = kwargs.get('same_fcstset', False)
		self.ignore_na : bool = kwargs.get('ignore_na', False)
		self.folder_mapping : dict = copy.deepcopy(folder_mapping)
		self.folder_mapping.update(kwargs.get('folder_mapping', {}))
		self.zone: str = kwargs.get('zone', None)
		self.ignore_exists:bool = kwargs.get('ignore_exists', True)		# 是否忽略已存在的 TIFF, 若忽略，则覆盖，默认忽略
		pass
	
	def composite_data(self, data_list: List[Dict], varname: str, method: str, to_tiff: bool = True):
		return composite_data_from_datalist(self, data_list, varname, method, to_tiff)
	
	def composite_prec_from_ptype(self, ptype_list, prec_list, snowfall_list=None, to_tiff=True):
		return composite_prec_from_ptype(self, ptype_list, prec_list, snowfall_list, to_tiff)
	
	def composite_prec_from_temp(self, ptype_list, prec_list, snowfall_list=None, to_tiff=True):
		return composite_prec_from_temp(self, ptype_list, prec_list, snowfall_list, to_tiff)
	
	def composite_preclev(self, prec_list, to_tiff, to_txt):
		return composite_preclev(self, prec_list, to_tiff, to_txt)
	
	def composite_winslev(self, wins_list, to_tiff, to_txt):
		return composite_winslev(self, wins_list, to_tiff, to_txt)
	
	def extract_storm(self, read=True, to_tiff=True, to_txt=False, n_jobs=None):
		return self.extract_data('storm', 'first', read=False, to_tiff=False, to_txt=False, to_png=False)
	
	def save_to_png(self, data_dict: dict, **kwargs):
		return save_to_png(self, data_dict, **kwargs)
		# return None
	
	def save_to_txt(self, data_dict: dict, **kwargs):
		return save_to_txt(self, data_dict, **kwargs)
	
	def save_to_tiff(self, data_dict: dict):
		return save_to_tiff(self, data_dict)
	
	def extract_single_data_dict(self, variable, method, read, to_tiff, to_txt, to_png, epoch_infos, cal_func, varlist, **kwargs):
		
		data_dict = copy.deepcopy(epoch_infos)
		lon=None; lat=None; unit=None; data=None
		files = []
		# epoch_infos['files']: None / [...] / [[var1, var2, var3], ...]
		if not check_files(epoch_infos['files']):
			pass
		
		elif read == False:
			# 若 read=False, 仅返回 files 列表
			pass
		
		else:
			arr_list = []
			if method in ['diff']:
				files.append(epoch_infos['files'][0])
				files.append(epoch_infos['files'][-1])
			elif method in ['diffs', 'mean']:
				files.extend(epoch_infos['files'])
			elif method in ['first']:
				files.append(epoch_infos['files'][0])
			elif method in ['last']:
				files.append(epoch_infos['files'][-1])
			elif method in ['sum', 'max', 'min', 'avg']:
				files.extend(epoch_infos['files'][1:])
			else:
				files.extend(epoch_infos['files'][:-1])
			
			for file in files:
				if cal_func is None:
					arr = self.get_data(file, variable=variable)
				else:
					# 多个变量计算得到
					arr_args = list()
					for var in varlist:
						arr_var = self.get_data(file, variable=var)
						arr_args.append(arr_var)
					try:
						arr = cal_func(*arr_args)
					except Exception as e:
						# print(*arr_args)
						print(cal_func, varlist)
						print(f"[ERROR] 计算多个变量时出错 {e}, 请检查函数和数据 ↑ ")
						arr = None
				arr_list.append(arr)
			
			data = composite_data(arr_list, method=method)
		
		if data is not None:
			# 单位换算
			if variable in self.units:
				data, unit = convert_unit(data, self.units[variable])
			# 保留小数
			data = np.round(data, 3)
			lon = self.get_data(file, variable=varlist[0], attribute='lon')
			lat = self.get_data(file, variable=varlist[0], attribute='lat')
		
		data_dict.update({
			'data': data,
			'method': method,
			'variable': variable, 
			'unit': unit, 
			'lon': lon,
			'lat': lat,
			'files': files,
			'tiff_path': None, 
		})
		
		# 特殊的变量命名 
		if method in ['min', 'max']:
			if variable.lower() in ['t2', 't2m', 'tmp', 'temp']:
				data_dict.update({'variable': f't{method}'})
			else:
				data_dict.update({'variable': f'{variable}_{method}'})
		else:
			pass
		
		if to_tiff:
			# print(f"[Convert to TIFF -> ({variable}, '{method}')]")
			tiff_path = self.save_to_tiff(data_dict)
			data_dict.update({'tiff_path': tiff_path})
		
		if to_txt:
			txt_path = self.save_to_txt(data_dict, **kwargs)
			data_dict.update({'txt_path': txt_path})
		
		if to_png:
			png_path = self.save_to_png(data_dict, **kwargs)
			data_dict.update({'png_path': png_path})
		
		# data_list.append(data_dict)
		return data_dict
	
	
	def extract_data(self, variable, method, read=True, to_tiff=True, to_txt=False, to_png=False, n_jobs=None, **kwargs):
		'''
		根据变量名 `variable` 获取并合成数据, 合成方法为 `method`
		'''
		print(f"[Load Data Group -> ({variable}, '{method}')]")
		
		if variable=='storm' and read and not kwargs.get('called', False):
			return self.extract_storm(read=read, to_tiff=to_tiff, to_txt=to_txt, n_jobs=n_jobs)
		
		if isinstance(variable, dict):
			var_info = list(variable.values())[0]
			variable = list(variable.keys())[0]
		else:
			var_info = self.other_vars.get(variable, variable)
		
		if not isinstance(var_info, str):
			cal_func, varlist = var_info
		else:
			cal_func = None
			varlist = [variable]
		
		kwargs_extract = dict(
			variable=variable, method=method, 
			read=read, to_tiff=to_tiff, to_txt=to_txt, to_png=to_png, 
			cal_func=cal_func, varlist=varlist, **kwargs
		)
		
		if isinstance(n_jobs, int) and n_jobs > 0:
			data_list = Parallel(n_jobs=n_jobs)(
				delayed(self.extract_single_data_dict)(epoch_infos=epoch_infos, **kwargs_extract) for epoch_infos in self.file_infos
			)
		else:
			data_list = [self.extract_single_data_dict(epoch_infos=epoch_infos, **kwargs_extract) for epoch_infos in self.file_infos]
		
		data_list = sorted(data_list, key=lambda x:x.get("time_start",None))
		return data_list
	
	
	def extract_tiff(self, variable, method, read=True, to_txt=True, to_png=False, **kwargs):
		'''
		根据变量名 `variable` 获取并合成数据, 合成方法为 `method`
		'''
		print(f"[Load TIFF -> ({variable}, '{method}')]")
		
		if isinstance(variable, dict):
			var_info = list(variable.values())[0]
			variable = list(variable.keys())[0]
		else:
			var_info = self.other_vars.get(variable, variable)
		
		if not isinstance(var_info, str):
			cal_func, varlist = var_info
		else:
			cal_func = None
			varlist = [variable]
		
		kwargs_extract = dict(
			variable=variable, method=method, 
			read=True, to_tiff=True, to_txt=to_txt, to_png=to_png, 
			cal_func=cal_func, varlist=varlist, **kwargs
		)
		
		tiff_list = []
		for epoch_infos in self.file_infos:
			tiff_dict = copy.deepcopy(epoch_infos)
			tiff_dict.update({'data': None, 'variable': variable, })
			# 特殊的变量命名 
			if method in ['min', 'max']:
				if variable.lower() in ['t2', 't2m', 'tmp', 'temp']:
					tiff_dict.update({'variable': f't{method}'})
				else:
					tiff_dict.update({'variable': f'{variable}_{method}'})
			
			tiff_path = self.save_to_tiff(tiff_dict)
			
			if tiff_path is None and variable == 'storm':
				return self.extract_storm(read=read, to_tiff=True, to_txt=to_txt)
			
			elif tiff_path is None:
				tiff_dict.update(self.extract_single_data_dict(epoch_infos=epoch_infos, **kwargs_extract))
			
			else:
				# 1. 更新 tiff 路径
				tiff_dict.update(tiff_path=tiff_path)
				# 2. 转 txt
				if to_txt:
					tiff_dict.update(txt_path=self.save_to_txt(tiff_dict, **kwargs))
				# 3. 转 png
				if to_png:
					tiff_dict.update(png_path=self.save_to_png(tiff_dict, **kwargs))
				if read is True:
					lon, lat, data = read_tiff(tiff_path)
					tiff_dict.update(data=data, lon=lon, lat=lat)
			
			tiff_list.append(tiff_dict)
		
		return tiff_list
	
	
	def extract_field_info(self):
		# print("[Get `LON, LAT` infos]")
		
		self.lon    = None
		self.lat    = None
		self.data_shape  = None
		self.data_extent = None
		
		files = [file for sublist in self.files if check_files(sublist) for file in sublist]
		
		if len(files) == 0:
			print(f"[ERROR] 获取 LON, LAT 信息失败: 缺失相关时间段的数据文件")
			return
		
		file0 = files[0]
		
		try:
			# 读取数据
			self.lon   = self.get_data(file0, variable='lon', select=True)
			self.lat   = self.get_data(file0, variable='lat', select=True)
			
			self.data_extent = [
				np.nanmin(self.lon), np.nanmax(self.lon), 
				np.nanmin(self.lat), np.nanmax(self.lat)]
			
			try:
				self.data_shape = self.get_data(file0, variable='any', select=True).shape
			except Exception as e:
				self.data_shape = (self.lat.shape[0], self.lon.shape[-1])
			
			print(f"[Field Infos: Extent: {self.data_extent}, Shape: {self.data_shape}]")
			
		except Exception as e:
			print(f"[ERROR] 获取 LON, LAT 信息失败: {e}")
			return
	
	
	def check_time(self):

		self.fcst_interval_sec = int(self.fcst_interval*3600)
		self.fcst_length_sec = int(self.fcst_length*3600)

		## 检查开始时间是否与预报时间匹配
		#fcst_hours = set()
		#for h in self.fcst_inithours:
		#	fcst_hours.update(np.arange(h, h+24, self.fcst_interval) % 24)
		#fcst_hours = list(fcst_hours)
		#time_start_hour = self.time_start.hour
		#if not (time_start_hour in fcst_hours):
		# 	time_start_hour_new = min(fcst_hours, key=lambda fh: min(abs(fh-time_start_hour), 24-abs(fh-time_start_hour)))
		#	time_start_new = self.time_start.replace(hour=time_start_hour_new)
		#	print(f"[WARNING] 输入的开始时间的时刻有误, 已自动更正为: {time_start_new}")
		#	self.time_start = time_start_new
		
		# 检查结束时间是否与时间间隔匹配
		if (self.time_length_sec % self.time_interval_sec) != 0:
			time_length_new = self.time_length + (self.time_interval - (self.time_length % self.time_interval))
			print(f"[WARNING] 输入的 (length, interval) 不匹配, 已自动更正为: ({time_length_new}, {self.time_interval})")
			self.time_length = time_length_new
			self.time_length_sec = int(self.time_length*3600)
		
		# 生成时间数组
		self.time_end = self.time_start + pd.Timedelta(seconds=self.time_length_sec)
		self.time_range = pd.date_range(self.time_start, self.time_end, freq=f'{self.time_interval}h')
		
		if self.time_length < self.time_interval:
			print("[ERROR] 输入的时间有误: 时间跨度应大于等于 `interval`")
			return False
		
		if (self.time_length < 0) | (self.time_length > self.fcst_length):
			print("[ERROR] 输入时间错误: `0 <= time_length <= self.fcst_length hour`")
			return False
		
		if self.time_length < 0:
			print("[ERROR] 输入的时间有误: `time_length >= 0 hour`")
			return False
		
		if (self.time_interval_sec % self.fcst_interval_sec) != 0:
			print(f"[ERROR] 数据间隔为逐 {self.fcst_interval} 小时, 输入的间隔应为数据间隔的`倍数`!")
			return False
		
		return True
		
		
	def extract_fbtimes(self):
		
		self.tar_fb_times = []
		
		if not self.time_check:
			return
		
		if not (self.time_init is None):
			self.tar_fb_times.append(self.time_init)
			return 
		
		fb_time_min = self.time_end - pd.Timedelta(seconds=self.fcst_length_sec)
		fb_time_max = self.time_start
		
		ddays = (fb_time_max - fb_time_min).days
		
		for dday in range(ddays + 2):
			for hour in sorted(self.fcst_inithours)[::-1]:
				fb_time_i = (fb_time_max - pd.Timedelta(days=dday)).replace(hour=hour)
				fb_time_i_end   = fb_time_i + pd.Timedelta(seconds=self.fcst_length_sec)

				if not ((fb_time_i <= self.time_end) and (fb_time_i_end >= self.time_start)):
					continue
				if fb_time_i > self.time_start:
					continue
				
				self.tar_fb_times.append(fb_time_i)
		
		# print(f"[获取临近的发报时间]: {self.tar_fb_times}")
	
	
	def extract_file_infos(self):
		self.file_counts = 0
		self.file_groups = 0
		self.tar_file_counts = (len(self.time_range)-1) * int(self.time_interval / self.fcst_interval + 1)
		self.tar_file_groups = len(self.time_range) - 1
		
		self.fb_times = [None] * self.tar_file_groups
		self.files = [[]] * self.tar_file_groups
		self.time_ranges = [(None, None)] * self.tar_file_groups
		self.file_infos = []
		for i in range(len(self.time_ranges)):
			start_i = self.time_range[i]
			stop_i = self.time_range[i+1]
			self.time_ranges[i] = (start_i, stop_i)
			
			file_info_i = {
				'time_fb': None,
				'time_start': start_i, 
				'time_stop': stop_i,
				'file_counts':0,
				'files': []
			}
			self.file_infos.append(file_info_i)
		
		if not self.time_check:
			print(f"[WARNING] Time_Check is False, 请检查输入的时间、跨度和间隔等信息是否恰当")
			return
		
		yb_tranges_extracted = []
		for fb_time_i in self.tar_fb_times:
			print(f"查询发报时间: {tprint(fb_time_i)}")
			
			yb_begin = fb_time_i
			yb_end   = fb_time_i + pd.Timedelta(seconds=self.fcst_length_sec)
			
			file_counts_i = 0
			file_groups_i = 0
			
			for i in range(self.tar_file_groups):
				start_i, stop_i = self.time_ranges[i]
				if (start_i, stop_i) in yb_tranges_extracted:
					continue
				if not (yb_begin <= start_i <= yb_end):
					continue
				if not (yb_begin <= stop_i <= yb_end):
					continue
				print(f"[Get Files -> {tprint(start_i)} - {tprint(stop_i)}]")

				fcst_interval_minutes = self.fcst_interval * 60
				yb_times = pd.date_range(start_i, stop_i, freq=f"{fcst_interval_minutes}min")
				files = extract_files(self.get_filepath, time_range=yb_times, fb_time=fb_time_i, ignore_na=self.ignore_na)

				# 没有文件就不加入 self 了
				if not check_files(files):
					continue

				self.files[i] = files
				self.fb_times[i] = fb_time_i
				self.file_infos[i].update({
					'time_fb': fb_time_i,
					'file_counts': len(files),
					'files':files, })

				file_counts_i += len(files)
				file_groups_i += 1

				if self.same_fcstset == False:
					yb_tranges_extracted.append((start_i, stop_i))
					self.file_counts += len(files)
					self.file_groups += 1
				else:
					self.file_counts = copy.deepcopy(file_counts_i)
					self.file_groups = copy.deepcopy(file_groups_i)
			
			if self.file_groups == self.tar_file_groups:
				break
		
		if self.file_counts == self.tar_file_counts:
			print(
				f"[INFO] 成功获取所需的所有文件!", 
				f"文件组:({self.file_groups}/{self.tar_file_groups}) 文件数:({self.file_counts}/{self.tar_file_counts})")
		else:
			print(
				f"[WARNING] 文件获取存在缺失!",
				f"文件组:({self.file_groups}/{self.tar_file_groups}) 文件数:({self.file_counts}/{self.tar_file_counts})")


def save_to_png(self: Union[Reader_Fcst, Reader_OBS_sep], data_dict: dict, **kwargs):

	var = data_dict.get('variable', None)
	start = data_dict.get('time_start', None)
	stop = data_dict.get('time_stop', None)
	border = kwargs.get('border', self.pngborder)
	outroot = kwargs.get('pngroot', self.pngroot)

	filepath = get_outpath(
		var=var, time_start=start, time_stop=stop, region=self.region, type=self.data_type, 
		filetype='png', 
		outroot=outroot, 
		folder_mapping=self.folder_mapping,
		zone=self.zone, 
	)
	
	# 1. 检查是否有数据, TIFF / DATA
	
	tiff_path = data_dict.get('tiff_path', None)
	data = data_dict.get('data', None)
	if tiff_path is None and data is None:
		if os.path.exists(filepath):
			# print('WARNING -', f'TIFF 和 Data 均为 None, PNG 路径为 {filepath}')
			return filepath
		else:
			# print('WARNING -', f'TIFF 和 Data 均为 None, PNG 路径为 None')
			return None
	
	png_path = None
	
	# 2. TIFF -> TXT
	if tiff_path is not None and png_path is None:
		png_path = convert_tiff_topng(tif_path=tiff_path, outfile=filepath, extent=self.extent, res=self.res, border=border)
	
	# 3. DATA -> TXT
	if data is not None and png_path is None:
		lon = data_dict.get('lon', self.lon)
		lat = data_dict.get('lat', self.lat)
		png_path = convert_source_topng(lon, lat, data, outfile=filepath, extent=self.extent, res=self.res, border=border)
	
	return png_path


def save_to_txt(self: Union[Reader_Fcst, Reader_OBS_sep], data_dict: dict, **kwargs):

	var = data_dict.get('variable', None)
	start = data_dict.get('time_start', None)
	stop = data_dict.get('time_stop', None)
	outroot = kwargs.get('txtroot', self.txtroot)

	filepath = get_outpath(
		var=var, time_start=start, time_stop=stop, region=self.region, type=self.data_type, 
		filetype='txt', 
		outroot=outroot, 
		folder_mapping=self.folder_mapping,
		zone=self.zone, 
	)
	
	# 1. 检查是否有数据, TIFF / DATA
	
	tiff_path = data_dict.get('tiff_path', None)
	data = data_dict.get('data', None)
	if tiff_path is None and data is None:
		if os.path.exists(filepath):
			# print('WARNING -', f'TIFF 和 Data 均为 None, TXT 路径为 {filepath}')
			return filepath
		else:
			# print('WARNING -', f'TIFF 和 Data 均为 None, TXT 路径为 None')
			return None
	
	txt_path = None
	
	# 2. TIFF -> TXT
	if tiff_path is not None and txt_path is None:
		txt_path = convert_tiff_totxt(tif_path=tiff_path, outfile=filepath, extent=self.extent, res=self.res)
	
	# 3. DATA -> TXT
	if data is not None and txt_path is None:
		lon = data_dict.get('lon', self.lon)
		lat = data_dict.get('lat', self.lat)
		txt_path = convert_source_totxt(lon, lat, data, outfile=filepath, extent=self.extent, res=self.res)
	
	return txt_path


def save_to_tiff(self: Union[Reader_Fcst, Reader_OBS_sep], data_dict: dict, **kwargs):
	
	var = data_dict['variable']
	start = data_dict['time_start']
	stop = data_dict['time_stop']
	outroot = kwargs.get('tifroot', self.tifroot)
	
	filepath = get_outpath(
		var=var, time_start=start, time_stop=stop, region=self.region, type=self.data_type, 
		filetype='tif', 
		outroot=outroot, 
		folder_mapping=self.folder_mapping,
		zone=self.zone, 
	)

	if self.ignore_exists is False:
		if os.path.exists(filepath):
			return filepath

	data = data_dict.get('data', None)
	if data is None:
		if os.path.exists(filepath):
			# print('WARNING -', f'Data 为 None, TIFF 路径为 {filepath}')
			return filepath
		else:
			# print('WARNING -', f'Data 为 None, TIFF 路径为 None')
			return None
	
	tiff_path = None
	
	if data is not None and tiff_path is None:
		lon = data_dict.get('lon', self.lon)
		lat = data_dict.get('lat', self.lat)
		tiff_path = convert_source_totiff(lon, lat, data, outfile=filepath, extent=self.extent, res=self.res)
	
	return tiff_path


def composite_data_from_datalist(
    self: Union[Reader_Fcst, Reader_OBS_sep], 
    data_list: List[Dict], 
    varname: str, 
    method: str, 
    to_tiff: bool = False
):
	'''
	根据 `method` 合成数据
	'''
	for i, data_dict in enumerate(data_list):
		arr_list = data_dict['data']
		data = composite_data(arr_list, method=method)
		data_dict.update({
			'data': data,
			'method': method,
			'variable': varname, 
			'tiff_path': None, 
		})
		
		# 特殊的变量命名 
		if method in ['min', 'max']:
			if varname.lower() in ['t2', 't2m', 'tmp', 'temp']:
				data_dict.update({'variable': f't{method}'})
			elif not any(sub in varname.lower() for sub in ['min', 'max']):
				data_dict.update({'variable': f'{varname}_{method}'})
		else:
			pass
		
		if to_tiff:
			# print(f"[Convert to TIFF -> ({varname}, '{method}')]")
			tiff_path = self.save_to_tiff(data_dict)
			data_dict.update({'tiff_path': tiff_path})
		
		data_list[i] = data_dict
	return data_list


def composite_prec_from_ptype(
    self: Union[Reader_Fcst, Reader_OBS_sep], 
    ptype_list, 
    prec_list, 
    snowfall_list=None, 
    to_tiff=True
):

	if snowfall_list is None:
		snowfall_list = copy.deepcopy(prec_list)

	rain_list = copy.deepcopy(prec_list)
	snow_list = copy.deepcopy(snowfall_list)
	sleet_list = copy.deepcopy(snowfall_list)

	for i, ptype in enumerate(ptype_list):
		
		if ptype['data'] is None:
			continue
		
		if prec_list[i]['data'] is not None:
			rain_list[i]['data'][np.where( ~(ptype['data']==1) )] = 0
		
		if snowfall_list[i]['data'] is not None:
			sleet_list[i]['data'][np.where( ~(ptype['data']==2) )] = 0
			snow_list[i]['data'][np.where( ~(ptype['data']==3) )] = 0
	
	rain_list = self.composite_data(rain_list, 'rain', 'sum', to_tiff=to_tiff)
	snow_list = self.composite_data(snow_list, 'snow', 'sum', to_tiff=to_tiff)
	sleet_list = self.composite_data(sleet_list, 'sleet', 'sum', to_tiff=to_tiff)
	
	for prec, snowfall, rain, snow, sleet in zip(prec_list, snowfall_list, rain_list, snow_list, sleet_list):
		
		if any(item['data'] is None for item in [rain, snow]):
			continue
		
		prec.update(data=np.nansum([rain['data'], snow['data'], sleet['data']], axis=0))
		snowfall.update(data=np.nansum([snow['data'], sleet['data']], axis=0))
	
	prec_list = self.composite_data(prec_list, 'prec', None, to_tiff=to_tiff)
	snowfall_list = self.composite_data(snowfall_list, 'snowfall', None, to_tiff=to_tiff)
	
	return prec_list, snowfall_list, rain_list, snow_list, sleet_list


def composite_prec_from_temp(
    self: Union[Reader_Fcst, Reader_OBS_sep], 
    temp_list, 
    prec_list, 
    snowfall_list=None, 
    to_tiff=True
):

	if snowfall_list is None:
		snowfall_list = copy.deepcopy(prec_list)
	
	rain_list = copy.deepcopy(prec_list)
	snow_list = copy.deepcopy(snowfall_list)
	sleet_list = copy.deepcopy(snowfall_list)
	
	for i, temp in enumerate(temp_list):
		
		if temp['data'] is None:
			continue
		
		if prec_list[i]['data'] is not None:
			rain_list[i]['data'][np.where( temp['data']<4.0 )] = 0
		
		if snowfall_list[i]['data'] is not None:
			sleet_list[i]['data'][np.where( (temp['data']>=4.0)|(temp['data']<0.0) )] = 0
			snow_list[i]['data'][np.where( temp['data']>=0.0 )] = 0
	
	rain_list = self.composite_data(rain_list, 'rain', 'sum', to_tiff=to_tiff)
	snow_list = self.composite_data(snow_list, 'snow', 'sum', to_tiff=to_tiff)
	sleet_list = self.composite_data(sleet_list, 'sleet', 'sum', to_tiff=to_tiff)
	
	for prec, snowfall, rain, snow, sleet in zip(prec_list, snowfall_list, rain_list, snow_list, sleet_list):
		
		if any(item['data'] is None for item in [rain, snow]):
			continue
		
		prec.update(data=np.nansum([rain['data'], snow['data'], sleet['data']], axis=0))
		snowfall.update(data=np.nansum([snow['data'], sleet['data']], axis=0))
	
	prec_list = self.composite_data(prec_list, 'prec', None, to_tiff=to_tiff)
	snowfall_list = self.composite_data(snowfall_list, 'snowfall', None, to_tiff=to_tiff)
	
	return prec_list, snowfall_list, rain_list, snow_list, sleet_list


def composite_preclev(
    self: Union[Reader_Fcst, Reader_OBS_sep], 
    prec_list, 
    to_tiff=True, 
    to_txt=True, 
):
	preclev_list = copy.deepcopy(prec_list)
	for item in preclev_list:
		# 初始化
		prec_data = item.get('data', None)
		
		if prec_data is None:
			lons, lats, prec_data = read_tiff(item.get('tiff_path', None))
			item.update(lon=lons, lat=lats, data=None)
		
		item.update(variable='preclev', tiff_path=None, txt_path=None, png_path=None)
		
		if prec_data is None:
			continue
		
		preclev_data = np.zeros(prec_data.shape)
		
		if self.time_interval >= 24:
			prec_lv1 = np.where((prec_data>=50)&(prec_data<100))
			prec_lv2 = np.where((prec_data>=100)&(prec_data<250))
			prec_lv3 = np.where(prec_data>=250)
		else:
			prec_lv1 = np.where((prec_data>=10)&(prec_data<20))
			prec_lv2 = np.where((prec_data>=20)&(prec_data<50))
			prec_lv3 = np.where(prec_data>=50)
		
		preclev_data[prec_lv1] = 1
		preclev_data[prec_lv2] = 2
		preclev_data[prec_lv3] = 3
		
		item.update(data=preclev_data)
		
		if to_tiff:
			item.update(tiff_path=self.save_to_tiff(item))
		if to_txt:
			item.update(txt_path=self.save_to_txt(item))
	
	return preclev_list


def composite_winslev(
    self: Union[Reader_Fcst, Reader_OBS_sep], 
    wins_list, 
    to_tiff=True, 
    to_txt=True, 
):
	winslev_list = copy.deepcopy(wins_list)
	for item in winslev_list:
		# 初始化
		wins_data = item.get('data', None)
		
		if wins_data is None:
			lons, lats, wins_data = read_tiff(item.get('tiff_path', None))
			item.update(lon=lons, lat=lats, data=None)
		
		item.update(variable='winslev', tiff_path=None, txt_path=None, png_path=None)
		
		if wins_data is None:
			continue
		
		winslev_data = np.zeros(wins_data.shape)
		
		wins_lv8  = np.where((wins_data>=17.2)&(wins_data<20.8)) # 8级
		wins_lv9  = np.where((wins_data>=20.8)&(wins_data<24.5)) # 9级风
		wins_lv10 = np.where((wins_data>=24.8)&(wins_data<28.4)) # 10级风
		wins_lv11 = np.where((wins_data>=28.4))  # 11级
		winslev_data[wins_lv8]  = 8
		winslev_data[wins_lv9]  = 9
		winslev_data[wins_lv10] = 10
		winslev_data[wins_lv11] = 11
		
		item.update(data=winslev_data)
		
		if to_tiff:
			item.update(tiff_path=self.save_to_tiff(item))
		if to_txt:
			item.update(txt_path=self.save_to_txt(item))
	
	return winslev_list
