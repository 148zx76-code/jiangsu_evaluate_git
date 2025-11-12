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
from netCDF4 import Dataset
from wrf import getvar, ALL_TIMES, latlon_coords, get_cartopy
from glob import glob
from typing import Union, Any

from .read_config import file_info, data_info
from .read_functions import tprint, check_extent, Resample, predict_storm_TAverage
from .core import Reader_Fcst


class Reader_WRF(Reader_Fcst):
    def __init__(self, time_start:Union[datetime.datetime, pd.Timestamp], length:int, interval:int, dsname='WRF_HLJ', **kwargs):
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
        root / (fb_time_str) / wrfout_d02_yyyy-mm-dd_hh:00:00
        '''
        
        file_root = self.file_root
        file_format = self.file_format
        
        fb_time_hour = fb_time.hour
        
        fb_time_str = fb_time.strftime(self.file_fbtfmt)
        yb_time_str = time.strftime(self.file_ybtfmt)
        
        file_glob = file_format.format(yb_time=yb_time_str)
        
        if self.dsname == 'WRF_HLJ'or (self.dsname == 'WRF_d01_HLJ'):
            if fb_time_hour == 12:
                fb_folder = 'wrfoutput-ldas-2km-2nests'
            elif fb_time_hour == 0:
                fb_folder = 'wrfoutput-ldas-2km-2nests-00h'
            filepath_glob2 = os.path.join(file_root, fb_folder, fb_time_str, file_glob)
            filepaths = glob(filepath_glob2)
            
            init_time_str = fb_time.strftime(self.file_ybtfmt)      # 开始时间
            file_init_glob =  file_format.format(yb_time=init_time_str)
            filepath_init_glob = os.path.join(file_root, fb_folder, file_init_glob)
            filepaths_init = glob(filepath_init_glob)
            if len(filepaths_init) != 0:
                filepath_glob1 = os.path.join(file_root, fb_folder, file_glob)
                filepaths = filepaths + glob(filepath_glob1)
            
            if len(filepaths) == 0:
                fb_path_bak = r'/data/Datasets/WRF-RLDAS/Heilongjiang/'+fb_time_str[-2:]+'h'
                filepath_glob_bak = os.path.join(fb_path_bak, fb_time_str, file_glob)
                filepaths = glob(filepath_glob_bak)
            if len(filepaths) == 0:
                fb_path_bak = r'/nas/Datasets/WRF-RLDAS/heilongjiang/forecast-start12h/'
                filepath_glob_bak = os.path.join(fb_path_bak, fb_time_str, file_glob)
                filepaths = glob(filepath_glob_bak)
            
        elif (self.dsname == 'WRF_YN') or (self.dsname == 'WRF_d01_YN'):
            fb_folder = 'wrfoutput-ldas-3km-2nests/12h'
            filepath_glob2 = os.path.join(file_root, fb_folder, fb_time_str, file_glob)
            filepath_glob3 = os.path.join(file_root, fb_folder, fb_time_str[:4], fb_time_str, file_glob)
            filepaths = glob(filepath_glob2) + glob(filepath_glob3) 
            
            init_time_str = fb_time.strftime(self.file_ybtfmt)      # 开始时间
            file_init_glob =  file_format.format(yb_time=init_time_str)
            filepath_init_glob = os.path.join(file_root, fb_folder, file_init_glob)
            filepaths_init = glob(filepath_init_glob)
            if len(filepaths_init) != 0:
                filepath_glob1 = os.path.join(file_root, fb_folder, file_glob)
                filepaths = filepaths + glob(filepath_glob1)
        
        elif self.dsname == 'WRF_CFS_HLJ':
            filepath_glob = os.path.join(file_root, file_glob)
            filepaths = glob(filepath_glob)

        elif self.dsname == 'WRF_JS':
            fb_folder = str(fb_time_hour).zfill(2) + "h"
            filepath_glob2 = os.path.join(file_root, fb_folder, fb_time_str, file_glob)
            filepaths = glob(filepath_glob2)

            init_time_str = fb_time.strftime(self.file_ybtfmt)
            file_init_glob =  file_format.format(yb_time=init_time_str)
            filepath_init_glob = os.path.join(file_root, fb_folder, file_init_glob)
            filepaths_init = glob(filepath_init_glob)
            if len(filepaths_init) != 0:
                filepath_glob1 = os.path.join(file_root, fb_folder, file_glob)
                filepaths = filepaths + glob(filepath_glob1)
        
        if len(filepaths) == 0:
            # print(f"[WARNING] (发报时间: {tprint(fb_time)}, 预报时间: {tprint(time)}) 匹配到 0 个文件, 请核实")
            # print(filepath_glob)
            return None
        
        if len(filepaths) > 1:
            print(f"[WARNING] (发报时间: {tprint(fb_time)}, 预报时间: {tprint(time)}) 匹配到多个文件, 默认返回匹配的第一个文件")
            print(filepaths)
            return filepaths[0]
        
        return filepaths[0]


    def get_data(self, filepath:str, variable:str, select=True, level:int=0, attribute='value'):
        
        var_name = self.renames.get(variable, variable)
        
        # print(var_name)
        
        if not isinstance(var_name, str):
            if isinstance(var_name, (tuple, list)) and len(var_name)==2:
                var_name, kwargs = var_name
                if isinstance(var_name, str) and isinstance(kwargs, dict):
                    level = kwargs.get('level', level)
                else:
                    print(f"[ERROR] {variable} 的重命名信息 {(var_name, kwargs)} 错误")
                    return None
            else:
                print(f"[ERROR] {variable} 的重命名信息 {var_name} 错误")
                return None
        
        try:
            ds = Dataset(filepath)
        except Exception as e:
            print(f"[ERROR] 打开文件失败 {filepath}: {e}")
            return None
        
        try:
            da = getvar(ds, var_name, timeidx=ALL_TIMES)
            data = da.values.squeeze()
            if data.ndim == 3:
                if isinstance(level, int):
                    # print(f"[Notice] 所读 {variable} 的 shape 为 {data.shape}, 将截取 data[{level},...]")
                    data = data[level]
                else:
                    data = data.transpose(1, 2, 0)
                    # print(f"[WARNING] 所读 {variable} 的维度共 3 维, shape 为 {data.shape}")
            elif data.ndim > 3:
                return None
        except Exception as e:
            print(f"[ERROR] 读取数据失败 `{variable}:{var_name}`, {filepath}: {e}")
            ds.close()
            del ds
            return None
        
        try:
            lats, lons = latlon_coords(da)
            lats = lats.values.squeeze()
            lons = lons.values.squeeze()
        except Exception as e:
            print(f"[ERROR] 读取经纬度失败 `{variable}:{var_name}`, {filepath}: {e}")
            lats = None
            lons = None
        
        ds.close()
        del ds, da
        
        if (variable == 'lon') or (attribute == 'lon'):
            data = lons
        if (variable == 'lat') or (attribute == 'lat'):
            data = lats
        
        # remap = Resample(lons, lats, data)
        # data = remap.resample_data(method='nearest')
        # lats = remap.lat_grid
        # lons = remap.lon_grid
        
        # # 切片
        # if select == True and check_extent(self.extent):
        #     try:
        #         lon_min, lon_max, lat_min, lat_max = self.extent
        
        #         # 筛选出在范围内的数据
        #         sel_condition = (lons >= lon_min) & (lons <= lon_max) & (lats >= lat_min) & (lats <= lat_max)
        #         data[~sel_condition] = np.nan  # 将范围外的数据设为 NaN

        #         # 如果数据是二维的，去除全为 NaN 的行和列
        #         if data.ndim == 2:
        #             data = data[~np.isnan(data).all(axis=1)]  # 去掉全为 NaN 的行
        #             data = data[:, ~np.isnan(data).all(axis=0)]  # 去掉全为 NaN 的列

        #         # 如果数据是三维的，按轴去除全为 NaN 的数据
        #         elif data.ndim == 3:
        #             mask_rows = ~np.isnan(data).all(axis=(1, 2))  # 按第一维度筛选行
        #             data = data[mask_rows]  # 保留有效的层
        #             mask_cols = ~np.isnan(data).all(axis=(0, 2))  # 按第二维度筛选列
        #             data = data[:, mask_cols]  # 保留有效的纬度
        
        #     except Exception as e:
        #         print(f"[ERROR] 处理 `{variable}` 切片失败 {filepath}: {e}")
        
        return data
    
    
    def extract_storm(self, read=True, to_tiff=True, to_txt=False, n_jobs=None):
        
        if self.time_interval <= 3:
            storm_list = self.extract_data('storm', 'first', read=read, to_tiff=to_tiff, to_txt=to_txt, called=True)
            return storm_list
        
        temp_list = self.extract_data('temp', None, read=read, to_tiff=False)
        dtemp_list = self.extract_data('dtemp', None, read=read, to_tiff=False)
        capes_list = self.extract_data('cape', None, read=read, to_tiff=False)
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
