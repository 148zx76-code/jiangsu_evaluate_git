# -*- encoding: utf-8 -*-
'''
Created on 2024/09/12 09:21:58

@author: BOJUN WANG
'''
#%%
import re
import os
import datetime
import numpy as np
import pandas as pd
import xarray as xr
from glob import glob
from typing import Union

from .read_config import file_info, data_info
from .read_functions import tprint, check_extent
from .core import Reader_Fcst


class Reader_GJD(Reader_Fcst):
    def __init__(self, time_start:Union[datetime.datetime, pd.Timestamp], length:int, interval:int, dsname='GJD', **kwargs):
        '''
        :param time_start: 开始时间
        :param time_end: 结束时间
        :param interval: 间隔, hours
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
        
        file_root = self.file_root
        file_format = self.file_format
        
        fb_time_str = fb_time.strftime(self.file_fbtfmt)
        yb_time_str = time.strftime(self.file_ybtfmt)
        
        file_glob = file_format.format(fb_time=fb_time_str, yb_time=yb_time_str)
        filepath_glob = os.path.join(file_root, file_glob)
        filepaths = glob(filepath_glob)
        
        if len(filepaths) == 0:
            # print(f"[WARNING] (发报时间: {tprint(fb_time)}, 预报时间: {tprint(time)}) 匹配到 0 个文件, 请核实")
            # print(filepath_glob)
            return None
        
        if len(filepaths) > 1:
            print(f"[WARNING] (发报时间: {tprint(fb_time)}, 预报时间: {tprint(time)}) 匹配到多个文件, 默认返回匹配的第一个文件")
            print(filepaths)
            return filepaths[0]
        
        return filepaths[0]


    def get_data(self, filepath:str, variable:str, select=True, attribute='value'):
        
        var_name = self.renames.get(variable, variable)
        
        try:
            ds = xr.open_dataset(filepath)
        except Exception as e:
            print(f"[ERROR] 打开文件失败 {filepath}: {e}")
            return None
        
        ds_vars = list(ds.data_vars)
        
        if len(ds_vars) == 0:
            print(f"[ERROR] `Dataset` 中数据为空: {filepath}")
            return None
        
        if variable in ['any']:
            var_name = ds_vars[0]
            # print(f"[Notice] 输入的变量为 `{variable}`, 默认读取 `Dataset` 中的第一个变量: `{var_name}`")
        
        try:
            da_sel = ds[var_name]
        except Exception as e:
            print(f"[ERROR] 数据集不包含变量 `{variable}:{var_name}`, {filepath}: {e}")
            ds.close()
            return None

        try:
            data = da_sel.values.squeeze()
            lats = ds[self.renames['lon']].values.squeeze()
            lons = ds[self.renames['lat']].values.squeeze()
        except Exception as e:
            print(f"[ERROR] 读取数据失败 `{variable}:{var_name}`, {filepath}: {e}")
            ds.close()
            del ds, da_sel
            return None
        
        ds.close()
        del ds, da_sel
        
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
        