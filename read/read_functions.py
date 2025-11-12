# -*- encoding: utf-8 -*-
'''
Created on 2024/09/19 15:51:15

@author: BOJUN WANG
'''
#%%
import re
import os
import io
import gzip
import xarray as xr
import numpy as np
import pandas as pd
import scipy.interpolate as interpolate
from scipy import stats
from typing import Union, Any, Callable
from osgeo import gdal, osr
import rasterio

from .plot_simple import plot_contourf_simple
from .read_configs.functions import *

tprint = lambda time: time.strftime("%Y-%m-%dT%H")

def check_extent(extent):
    
    if extent is None:
        return False
    
    if isinstance(extent, (tuple, np.ndarray, pd.Series)):
        extent = list(extent)
    
    if not isinstance(extent, list):
        return False
    
    if len(extent) != 4:
        return False
    
    if all(isinstance(x, (int, float)) for x in extent):
        return True
    
    return False


def check_files(files):
	if files is None:
		return False
	
	files = [f for f in files if f is not None]
	
	if len(files)==0:
		return False
	
	return True


def extract_files(
    get_filepath_func : Callable[[pd.DatetimeIndex, bool, Any], str], 
    time_range : pd.DatetimeIndex, 
    ignore_na : bool = False, 
    **kwargs: Any, 
):
	''''
	抓取文件列表
	'''
	files = []
	
	start = time_range[0]
	stop = time_range[-1]
    
	for time, in zip(time_range):
		file_path = get_filepath_func(time=time, **kwargs)
		files.append(file_path)
	
	# files = [fp for fp in files if fp is not None]
	target_counts = len(time_range)
	vaild_counts = sum(1 for fp in files if fp is not None)
	
	if vaild_counts != target_counts:
		print(f"[WARNING] [{tprint(start)} - {tprint(stop)}] 文件存在缺失! \t ({vaild_counts}/{target_counts})")
		if not ignore_na:
			# print(f"[WARNING] 将不获取存在缺失的文件组")
			return None
		else:
			print(f"[WARNING] 将获取存在缺失的文件组")
	
	if vaild_counts == 0:
		return None
	
	# [print(f"Add -> {f}") for f in files]
	
	return files


def check_data_to_composite(array:np.ndarray):
	if not (type(array) is np.ndarray):
		return False
	if not (len(array.shape) <= 2):
		return False
	return True


def composite_data(array_list:list[np.ndarray], method:str):
	'''
	将多个二维数组沿第3个维度拼接、合成
	
	:param method:
	:param array_list: List[np.ndarray], ( 2维数组 )
	'''
	if array_list is None:
		print("[ERROR] 没有数据用于合成")

	if  isinstance(array_list, np.ndarray) and array_list.ndim == 3:
		stack_array = array_list

	elif  isinstance(array_list, np.ndarray) and array_list.ndim == 2:
		return array_list

	elif isinstance(array_list, list):
		# print(f"堆叠数据 ...")
		
		if not check_list(array_list):
			print("[ERROR] 没有数据用于堆叠")
			return None
		
		filtered_arrays = [arr for arr in array_list if check_data_to_composite(arr)]
		
		if len(filtered_arrays) == 0:
			print("[ERROR] 没有有效的数据用于堆叠")
			return None
		
		stack_array = np.dstack(filtered_arrays)
	
	else:
		print("[ERROR] 输入的数据类型不正确")
		return None
	
	if method is None:
		return stack_array
	
	elif method.lower() == 'none':
		return stack_array
	
	# print(f"合成数据 ...")
	
	if method=="max":
		composite = np.nanmax(stack_array, axis=2)
	
	elif method=="min":
		composite = np.nanmin(stack_array, axis=2)
	
	elif method=="sum":
		composite = np.sum(stack_array, axis=2)
	
	elif (method=="avg") or (method=="mean"):
		composite = np.nanmean(stack_array, axis=2)
	
	elif method=="median":
		composite = np.nanmedian(stack_array, axis=2)
	
	elif method=="most":
		composite, _ = stats.mode(stack_array, axis=2, nan_policy='omit')
	
	# elif method=="most":
	# 	bins = np.array([0, 45, 90, 135, 180, 225, 270, 315, 360])
	# 	# 使用 np.digitize 将第三维的数据分到区间，得到区间编号（0-7）
	# 	digitized_array = np.digitize(stack_array, bins) - 1
	# 	# 在第三维度上统计每个区间编号的出现频率
	# 	hist_counts = np.apply_along_axis(
	# 		lambda x: np.bincount(x, minlength=8), axis=2, arr=digitized_array
	# 	)
	# 	composite = np.argmax(hist_counts, axis=2)
	
	elif method=="diff":
		if stack_array.shape[-1] == 1:
			composite = stack_array[..., 0]
		else:
			composite = stack_array[..., -1] - stack_array[..., 0]
	elif method=="diffs":
		if stack_array.shape[-1] == 1:
			composite = stack_array[..., 0]
		else:
			composite = np.diff(stack_array, axis=2)
	elif method=="first":
		composite = stack_array[..., 0]
	elif method=="last":
		composite = stack_array[..., -1]
	
	else:
		print(f"[WARNING] 输入的合成方式 '{method}' 无效`")
		return stack_array
	
	# print_ndarray_info(filtered_arrays[0])
	# print_ndarray_info(stack_array)
	# print_ndarray_info(composite)
	
	return composite


def interpolate_data(data_list):
	# 确定非 None 的索引和对应数据
	valid_indices = [i for i, arr in enumerate(data_list) if arr is not None]
	invalid_indices = [i for i, arr in enumerate(data_list) if arr is None]

	if len(valid_indices) == len(data_list):
		print(f"[INFO] 数据列表无缺失，无需插值")
		return data_list

	if not valid_indices:
		print(f"[WARNING] 数据列表中全部为 None, 无法插值")
		return data_list

	if len(valid_indices) < len(invalid_indices):
		print(f"[WARNING] 数据列表中 None 超过列表长度一半, 无法插值")
		return data_list

	if len(valid_indices) == 1:
		print(f"[WARNING] 数据列表中只有一个有效值, 无法插值")
		return data_list

	arr_shape = data_list[valid_indices[0]].shape
	height, width = arr_shape
	list_len = len(data_list)


def interp1d_data(data_list, method):
	# 确定非 None 的索引和对应数据
	valid_indices = [i for i, arr in enumerate(data_list) if arr is not None]
	invalid_indices = [i for i, arr in enumerate(data_list) if arr is None]

	# 全部有效，无需插值
	if len(valid_indices) == len(data_list):
		# print("[INFO] 数据列表无缺失，无需插值")
		return data_list

	# 全部无效，无法插值
	if not valid_indices:
		print("[WARNING] 数据列表中全部为 None, 无法插值")
		return data_list

	# None 超过一半，无法插值
	if len(valid_indices) < len(invalid_indices):
		print("[WARNING] 数据列表中 None 超过列表长度一半, 无法插值")
		return data_list

	# 只有一个有效值，无法插值
	if len(valid_indices) == 1:
		print("[WARNING] 数据列表中只有一个有效值, 无法插值")
		return data_list

	# 获取数组形状
	arr_shape = data_list[valid_indices[0]].shape
	height, width = arr_shape
	list_len = len(data_list)

	# 创建数组并填充有效值
	data_array = np.full((list_len, height, width), np.nan, dtype=float)
	for i in valid_indices:
		data_array[i] = data_list[i]

	# 提取有效数据
	valid_array = data_array[valid_indices, :, :]
	valid_indices = np.array(valid_indices)

	try:
		# 选择插值方法
		if len(valid_indices) > 3:
			# 三次样条插值
			interpolator = interpolate.CubicSpline(valid_indices, valid_array, axis=0, extrapolate='periodic')
		else:
			# 线性插值
			interpolator = interpolate.interp1d(valid_indices, valid_array, axis=0, kind='slinear', fill_value='extrapolate')
		
		interp_array = interpolator(np.arange(list_len))

	except Exception as e:
		print(f"[WARNING] 插值失败，错误信息: {e}")
		return data_list
	
	for i in invalid_indices:
		if method in ["sum"]:
			data_list[i] = np.zeros_like(interp_array[i])
		else:
			data_list[i] = interp_array[i]

	print(f"[INFO] 插值完成")
	return data_list


'''
重采样
'''
class Resample(object):
	def __init__(self, lons: np.ndarray, lats: np.ndarray, data:np.ndarray, extent:list=None, res:float=None):
		'''
		1. reshape (经度小到大, 纬度大到小) ; 2. 插值
		
		:param lons:
		:param lats:
		:param data:
		:param extent: 格点范围
		:param res: 格点分辨率
		'''
		self.lons = lons
		self.lats = lats
		self.data = data
		
		if not check_extent(extent):
			self.extent = [
				np.round(np.nanmin(lons), 3), np.round(np.nanmax(lons), 3), 
				np.round(np.nanmin(lats), 3), np.round(np.nanmax(lats), 3) 
			]
		else:
			self.extent = extent
		
		if res is None or not isinstance(res, (float, int)):
			res_lon = (np.nanmax(lons) - np.nanmin(lons)) / (np.max(data.shape) - 1)
			res_lat = (np.nanmax(lats) - np.nanmin(lats)) / (np.max(data.shape) - 1)
			self.res = np.round(np.max([res_lon, res_lat]), 3)
		else:
			self.res  = res
		
		# print(f"[Resampl] EXTENT:{self.extent} RES:{self.res}")
		
		self.data_check = self.__check_data__()
		self.__generate_grid_lonlat__()
		
	def __generate_grid_lonlat__(self):
		lon_min, lon_max, lat_min, lat_max = self.extent
		lon_line = np.arange(lon_min, lon_max, self.res)
		lat_line = np.arange(lat_max, lat_min-self.res, -self.res)
		lon_grid, lat_grid = np.meshgrid(lon_line, lat_line)
		self.lon_grid = lon_grid
		self.lat_grid = lat_grid
	
	def __check_data__(self):
		lons_shape = self.lons.shape
		lats_shape = self.lats.shape
		data_shape = self.data.shape
		
		# 首先，经纬度的维度必须相等
		if len(lons_shape) != len(lats_shape):
			print("[ERROR] 输入的经度和纬度应有相同的维度")
			print(f"纬度形状: {lats_shape}, 经度形状: {lons_shape}, 数据形状: {data_shape}")
			return False
		
		# 其次，判断数据与经纬度的维度是否相等
		# 如果相等，都是一维或者都是二维
		if len(data_shape) == len(lons_shape):
			if lons_shape!=data_shape or lats_shape!=data_shape:
				print("[ERROR] 输入的经度、纬度及数据应有相同的形状")
				print(f"纬度形状: {lats_shape}, 经度形状: {lons_shape}, 数据形状: {data_shape}")
				return False
		
		# 如果不相等，经纬度是一维，数据是二维
		elif (len(data_shape) == 2) & (len(lons_shape) == 1):
			if self.data.size != (self.lons.size*self.lats.size):
				print("[ERROR] 输入的经度、纬度与数据的形状应相互匹配")
				print(f"纬度形状: {lats_shape}, 经度形状: {lons_shape}, 数据形状: {data_shape}")
				return False
			
			if not(set(lons_shape) <= set(data_shape)):
				print("[ERROR] 输入的经度、纬度与数据的形状应相互匹配")
				print(f"纬度形状: {lats_shape}, 经度形状: {lons_shape}, 数据形状: {data_shape}")
				return False
			
			else:
				lons_new, lats_new = np.meshgrid(self.lons, self.lats)
				if lons_new.shape == data_shape:
					self.lons = lons_new
					self.lats = lats_new
				else:
					self.lons = lons_new.T
					self.lats = lats_new.T
		
		else:
			print("[ERROR] 输入的经度、纬度及数据应为 1D 或 2D")
			print(f"纬度形状: {lats_shape}, 经度形状: {lons_shape}, 数据形状: {data_shape}")
			return False
		
		if self.lons.shape!=data_shape or self.lats.shape!= data_shape:
			print("[ERROR] Opps...! 输入的经度、纬度及数据的形状还是不一样")
			print(f"纬度形状: {lats_shape}, 经度形状: {lons_shape}, 数据形状: {data_shape}")
			return False
		
		return True
	
	
	def resample_data(self, method='nearest'):
		
		if not self.data_check:
			return None
		
		lon_raw = self.lons.flatten().astype(np.float32)
		lat_raw = self.lats.flatten().astype(np.float32)
		data_raw = self.data.flatten().astype(np.float32)
		
		# # 去掉 nan
		# data_sel = ~(np.isnan(lon_raw) | np.isnan(lat_raw) | np.isnan(data_raw))
		# lon_raw = lon_raw[data_sel]
		# lat_raw = lat_raw[data_sel]
		# data_raw = data_raw[data_sel]
		
		if len(data_raw) == 0:
			print("[ERROR] No valid data to interpolate.")
			return None
		
		try:
			if method in ['nearest', 'linear']:
				data_interp = interpolate.griddata(
					points=(lon_raw, lat_raw),
					values=data_raw,
					xi=(self.lon_grid, self.lat_grid),
					method=method
				)
			
			else:
				print(f"[ERROR] 方法：{method} 出错")
				return None
			
		except Exception as e:
			print(f"[ERROR] 重采样出错：{str(e)}")
			return None
			
		return data_interp


'''
转换 TIFF
'''
def write_tiff(data, extent:list, outfile):
	data = np.asarray(data, dtype=np.float32)
    # 创建 GeoTIFF 文件
	driver = gdal.GetDriverByName('GTiff')
	im_height, im_width = data.shape
	out_tif = driver.Create(outfile, im_width, im_height, 1, gdal.GDT_Float32)
	# 设置影像显示区域
	lon_min, lon_max, lat_min, lat_max = extent
	res = np.round((lon_max - lon_min)/im_width, 3)
	
	# print(f"[To TIFF] EXTENT:{extent} RES:{res}")
	
	geotransform = (lon_min, res, 0, lat_max, 0, -res)
	out_tif.SetGeoTransform(geotransform)
	
	# 设置地理信息
	srs = osr.SpatialReference()
	srs.ImportFromEPSG(4326)					# 定义输出的坐标为 WGS84, Authority['EPSG', '4326']
	out_tif.SetProjection(srs.ExportToWkt())	# 新建图层投影
	out_tif.GetRasterBand(1).WriteArray(data)
	out_tif.FlushCache()
	out_tif = None
	return outfile


def read_tiff(tif_path):

	if not os.path.exists(tif_path):
		print(f"ERROR - 读取 TIFF 出错, TIFF 文件不存在: {tif_path}")
		return None, None, None

	try:
		with rasterio.open(tif_path) as src:
			data = src.read(1)
			height, width = data.shape
			transform = src.transform
			lons, lats = np.meshgrid(
				np.arange(width),
				np.arange(height)
			)
			lons, lats = rasterio.transform.xy(transform, lats, lons, offset='center')
			lons = np.array(lons)
			lats = np.array(lats)
	except Exception as e:
		print(f"ERROR - 读取 TIFF 出错: {e}, 请检查: {tif_path}")
		return None, None, None

	return lons, lats, data


def convert_source_totiff(lons:np.ndarray, lats:np.ndarray, data:np.ndarray, outfile, extent:list=None, res:float=None):
	try:
		resample = Resample(lons, lats, data, extent=extent, res=res)
		# lon_grid = resample.lon_grid
		# lat_grid = resample.lat_grid
		data_grid = resample.resample_data(method='nearest')
	except Exception as e:
		print(f"ERROR - 重采样 data 出错: {e}, 请检查")
		return None
	
	try:
		write_tiff(data_grid, resample.extent, outfile)
		return outfile
	except Exception as e:
		print(f"ERROR - 写入 TIFF 出错: {e}, 请检查: {outfile}")
		return None
	
	return None


'''
绘制 PNG
'''
def convert_tiff_topng(tif_path, outfile, extent=None, res=None, border=None):
    
    # 读取 TIFF
	lons, lats, data = read_tiff(tif_path=tif_path)
	if data is None: return None
	
	return convert_source_topng(lons, lats, data, outfile, extent=extent, res=res, border=border)


def convert_source_topng(lons:np.ndarray, lats:np.ndarray, data:np.ndarray, outfile, extent:list=None, res:float=None, border=None):
	try:
		resample = Resample(lons, lats, data, extent=extent, res=res)
		data_grid = resample.resample_data(method='nearest')
		lon_grid = resample.lon_grid
		lat_grid = resample.lat_grid
	except Exception as e:
		print(f"ERROR - 重采样 data 出错: {e}, 请检查")
		return None
	
	try:
		plot_contourf_simple(lon_grid, lat_grid, data_grid, outfile, extent=extent, border=border)
		# print(outfile)
		return outfile
	except Exception as e:
		print(f"ERROR - 绘制 PNG 出错: {e}, 请检查: {outfile}")
		return None
	
	return None


'''
转换 TXT
'''
def write_txt(data, outfile):
    data = np.asarray(data, dtype=np.float32)
    bio = io.BytesIO()
    data = np.round(data, decimals=4)
    data_str = data.astype(np.str_)
    np.savetxt(bio, data_str, fmt="%s", delimiter=' ')
    content = bio.getvalue().decode('utf-8')
    content = content.replace('nan', 'n')
    with gzip.open(outfile, 'wb') as f:
        f.write(content.encode('utf-8'))
    return outfile


def convert_tiff_totxt(tif_path, outfile, extent=None, res=None):
    
    # 读取 TIFF
	lons, lats, data = read_tiff(tif_path=tif_path)
	if data is None: return None
	
	return convert_source_totxt(lons, lats, data, outfile, extent=extent, res=res)


def convert_source_totxt(lons:np.ndarray, lats:np.ndarray, data:np.ndarray, outfile, extent:list=None, res:float=None):
	try:
		resample = Resample(lons, lats, data, extent=extent, res=res)
		data_grid = resample.resample_data(method='nearest')
	except Exception as e:
		print(f"ERROR - 重采样 data 出错: {e}, 请检查")
		return None
	
	try:
		write_txt(data_grid, outfile)
		return outfile
	except Exception as e:
		print(f"ERROR - 写入 TXT 文件出错: {e}, 请检查: {outfile}")
		return None
	
	return None

