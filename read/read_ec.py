# -*- encoding: utf-8 -*-
'''
Created on 2024/09/12 09:21:58

@author: BOJUN WANG
'''
#%%
import copy
import re
import os
import datetime
import numpy as np
import pandas as pd
import pygrib
from glob import glob
from typing import Union, Any

from .read_config import file_info, data_info
from .read_functions import tprint, check_extent, predict_storm_TAverage, predict_storm_TStamp
from .core import Reader_Fcst

class Reader_EC(Reader_Fcst):
    def __init__(self, time_start:Union[datetime.datetime, pd.Timestamp], length:int, interval:int, dsname='C1D_sfc', **kwargs):
        '''
        :param time_start: 开始时间, 世界时
        :param length: 长度, hours
        :param interval: 间隔, hours
        :param dsname: 数据集
        '''
        super().__init__(time_start, length, interval, dsname, **kwargs)
        
        # 这里继续定义 GFS 特有的属性和逻辑
        # 文件信息
        self.file_root      = file_info[self.dsname]['file_root']
        self.file_format    = file_info[self.dsname]['file_format']
        self.file_re        = file_info[self.dsname]['file_re']
        self.file_interval  = file_info[self.dsname]['file_interval']
        self.file_fbtfmt = file_info[self.dsname]['file_fbtfmt']        # 起报时间格式
        self.file_ybtfmt = file_info[self.dsname]['file_ybtfmt']        # 预报时间格式
        
        # 预报信息
        self.fcst_inithours = file_info[self.dsname]['fcst_inithours']    # 起报时刻
        self.fcst_length    = file_info[self.dsname]['fcst_length']        # 预报时长
        self.fcst_interval  = file_info[self.dsname]['fcst_interval']    # 预报间隔
        
        # 其他特有的初始化逻辑
        self.renames = data_info[self.dsname]['renames']
        self.units = data_info[self.dsname]['units']
        self.other_vars = data_info[self.dsname]['other_vars']
        
        # 输入信息检查
        self.time_check = self.check_time()
        # 获取信息
        self.extract_fbtimes()
        self.extract_file_infos()
        self.extract_field_info()
        


    def get_filepath(self, time:Union[pd.Timestamp, datetime.datetime], fb_time:Union[pd.Timestamp, datetime.datetime]):
        '''
        根据文件关键字获取对应文件
        '''
        
        filepaths = []
        
        fbyear_str = fb_time.strftime("%Y")
        ybyear_str = time.strftime("%Y")
        fbtime_folder = fb_time.strftime("%Y%m%d%H")
        fbtime_str = fb_time.strftime("%m%d%H")
        ybtime_str = time.strftime("%m%d%H")
        fbdate_str = fb_time.strftime("%Y%m%d")
        ybdate_str = time.strftime("%Y%m%d")
        yb_step = time - fb_time
        yb_step_hour = str(int((yb_step.days * 24) + (yb_step.seconds // 3600)))
        
        file_format = self.file_format
        filename_glob = file_format.format(
            fb_time=fbtime_str, 
            yb_time=ybtime_str, 
            fb_date=fbdate_str, 
            yb_date=ybdate_str, 
            yb_step=yb_step_hour)
        
        file_roots = [self.file_root,]
        for file_root in file_roots:
            filepaths.extend(glob(os.path.join(file_root, filename_glob)))
            filepaths.extend(glob(os.path.join(file_root, fbtime_folder, filename_glob)))
            filepaths.extend(glob(os.path.join(file_root, fbyear_str, fbtime_folder, filename_glob)))
            if len(filepaths) > 0:
                return filepaths[0]
        
        print(os.path.join(self.file_root, fbtime_folder, filename_glob))
        
        if self.dsname.startswith("D1D"):
            filename_globs = [
                filename_glob,
                f"W_NAFP_C_ECMF_*_P_D1D{fbtime_str}00{ybtime_str}*-ACHN",
                f"W_NAFP_C_ECMF_*_P_D1D{fbtime_str}00{ybtime_str}*-ACHN.grib*",
            ]
            file_roots = [
                self.file_root,
                "/share/Datasets/ECMWF/D1D/grib",]
            
            for file_root in file_roots:
                for filename_glob in filename_globs:
                    filepaths.extend(glob(os.path.join(file_root, filename_glob)))
                    filepaths.extend(glob(os.path.join(file_root, fbtime_folder, filename_glob)))
                    filepaths.extend(glob(os.path.join(file_root, fbyear_str, fbtime_folder, filename_glob)))
                    if len(filepaths) > 0:
                        return filepaths[0]
        
        if any(x in self.dsname for x in ("_sfc", "_pl")):
            
            file_format = self.file_format
            filename_globs = [
                filename_glob,
            ]
            file_roots = [
                self.file_root,
                "/share/Datasets/ECMWF/D1D-grib",
                "/data/Datasets/ECMWF/D1D-grib",
                "/nas/Datasets/ECMWF/D1D-grib",
                "/share/Datasets/ECMWF/C1D-grib",
                "/data/Datasets/ECMWF/C1D-grib",
                "/nas/Datasets/ECMWF/C1D-grib",]
            
            for file_root in file_roots:
                for filename_glob in filename_globs:
                    filepaths.extend(glob(os.path.join(file_root, filename_glob)))
                    filepaths.extend(glob(os.path.join(file_root, fbtime_folder, filename_glob)))
                    filepaths.extend(glob(os.path.join(file_root, fbyear_str, fbtime_folder, filename_glob)))
                    if len(filepaths) > 0:
                        return filepaths[0]
        
        if len(filepaths) == 0:
            return None
        
        return filepaths[0]


    def get_data(self, filepath:str, variable:str, select=True, attribute='value'):
        
        var_list = []
        var_list.append(self.renames.get(variable, variable))
        if variable in ['gust', 'tmax', 'tmin']:
            var_list.append(self.renames.get(variable+'3', variable+'3'))
            var_list.append(self.renames.get(variable+'6', variable+'6'))
        
        var_kwargs = dict()
        for i,var in enumerate(var_list):
            if isinstance(var, str):
                var_kwargs.update({var:dict()})
            elif isinstance(var, (tuple, list)) and len(var)==2:
                varname,kwargs = var
                if isinstance(varname, str) and isinstance(kwargs, dict):
                    var_kwargs.update({varname:kwargs})
                else:
                    print(f"[WARNING] {variable} 的重命名信息 {(varname, kwargs)} 错误")
                    continue
            else:
                print(f"[WARNING] {variable} 的重命名信息 {var} 错误")
                continue
        
        if len(var_kwargs)==0:
            print(f"[ERROR] {variable} 的重命名信息 {var_list} 为空")
            return None
        
        data = None; lons=None; lats=None
        for varname,kwarg in var_kwargs.items():
            fpth_open = copy.deepcopy(filepath)
            if kwarg is not None and 'level' in kwarg:
                fpth_open = fpth_open.replace(r'/sfc_', r'/pl_')
                fpth_open = fpth_open.replace(r'/A1D', r'/A1D')
                fpth_open = fpth_open.replace(r'/A3M', r'/A1D')
                if kwarg["level"] is None: kwarg.pop('level')
            try:
                grbs = pygrib.open(fpth_open)
            except Exception as e:
                print(f"[WARNING] 打开文件失败 {fpth_open}: {e}")
                continue
            grbs_vars = [grb.shortName for grb in grbs]
            
            if variable in ['any', 'lon', 'lat']:
                varname = grbs_vars[0]
            
            if not varname in grbs_vars:
                print(f"[WARNING]  数据集不包含变量 `{variable}:{varname}`, {fpth_open}")
                continue
            if len(grbs_vars) == 0:
                print(f"[WARNING] `Dataset` 中数据为空: {fpth_open}")
                continue
            
            try:
                grb_sel = grbs.select(shortName=varname, **kwarg)[0]
            except Exception as e:
                print(f"[WARNING] 数据集不包含变量 `{variable}:{varname}`, {fpth_open}: {e}")
                grbs.close()
                continue
            grbs.close()
            
            try:
                data = grb_sel.values
                lats, lons = grb_sel.latlons()
            except Exception as e:
                print(f"[WARNING] 读取数据失败 `{variable}:{varname}`, {fpth_open}: {e}")
                data = None; lons=None; lats=None
                del grbs, grb_sel
                continue
            finally:
                break
        
        if any([item is None for item in [data, lons, lats]]):
            print(f"[WARNING] 数据集不包含变量 `{variable}:{var_list}`, {filepath}")
            return None
        
        if (variable == 'lon') or (attribute == 'lon'):
            data = lons
        if (variable == 'lat') or (attribute == 'lat'):
            data = lats
        
        # 切片
        if select == True and check_extent(self.extent):
            try:
                lon_min, lon_max, lat_min, lat_max = self.extent
                sel_condition = (lons>=lon_min)&(lons<=lon_max)&(lats>=lat_min)&(lats<=lat_max)
                data_sel = np.where(sel_condition, data, np.nan)
                data_sel = data_sel[~np.isnan(data_sel).all(axis=1)]  # 去掉全为 NaN 的行
                data_sel = data_sel[:, ~np.isnan(data_sel).all(axis=0)]  # 去掉全为 NaN 的列
                data = data_sel
                del data_sel, sel_condition, lons, lats
                
            except Exception as e:
                print(f"[ERROR] 处理 `{variable}` 切片失败 {filepath}: {e}")
        
        return data
    
    
    def extract_storm(self, read=True, to_tiff=True, to_txt=False, n_jobs=None):
        
        if self.time_interval <= 3:
            storm_list = self.extract_data('storm', 'first', read=read, to_tiff=to_tiff, to_txt=to_txt, called=True)
            return storm_list
        
        temp_list = self.extract_data('temp', None, read=read, to_tiff=False)
        dtemp_list = self.extract_data('dtemp', None, read=read, to_tiff=False)
        capes_list = self.extract_data('capes', None, read=read, to_tiff=False)
        q500_list = self.extract_data('q500', None, read=read, to_tiff=False)
        q700_list = self.extract_data('q700', None, read=read, to_tiff=False)
        
        storm_list = copy.deepcopy(temp_list)
        
        for i,storm in enumerate(storm_list):
            
            storm.update(data=None, variable='storm', method='predict_storm_TAverage', )
            
            temp = temp_list[i]['data']
            dtemp = dtemp_list[i]['data']
            capes = capes_list[i]['data']
            q500 = q500_list[i]['data']
            q700 = q700_list[i]['data']
            
            # 检查任意数据是否为 None
            if any(item is None for item in [temp, dtemp, capes, q500, q700]):
                storm.update(data=None)
                continue
            
            else:
                temp_mean   = np.nanmean(temp, axis=-1)
                temp_max    = np.nanmax(temp, axis=-1)
                temp_min    = np.nanmin(temp, axis=-1)
                dtemp_mean  = np.nanmean(dtemp, axis=-1)
                dtemp_max   = np.nanmax(dtemp, axis=-1)
                capes_mean  = np.nanmean(capes, axis=-1)
                capes_max   = np.nanmax(capes, axis=-1)
                capes_min   = np.nanmin(capes, axis=-1)
                q500_max    = np.nanmax(q500, axis=-1)
                q700_mean   = np.nanmean(q700, axis=-1)
                q700_max    = np.nanmax(q700, axis=-1)
                
                storm_data = predict_storm_TAverage(
                    temp_max=temp_max, temp_mean=temp_mean, temp_min=temp_min,
                    dtemp_max=dtemp_max, dtemp_mean=dtemp_mean, 
                    cape_max=capes_max, cape_mean=capes_mean, cape_min=capes_min,
                    q500_max=q500_max, q700_max=q700_max, q700_mean=q700_mean, 
                )
                
                storm.update(data=storm_data)
            
            if to_tiff:
                # print(f"[Convert to TIFF -> ({variable}, '{method}')]")
                tiff_path = self.save_to_tiff(storm)
                storm.update(tiff_path=tiff_path)
            if to_txt:
                txt_path = self.save_to_txt(storm)
                storm.update(txt_path=txt_path)
        
        return storm_list
# %%
