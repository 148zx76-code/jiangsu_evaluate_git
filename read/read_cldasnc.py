# -*- encoding: utf-8 -*-
'''
Created on 2024/09/12 09:21:58

@author: BOJUN WANG
'''
#%%
import os
import datetime
import numpy as np
import pandas as pd
import xarray as xr
from glob import glob
from typing import Union

from .read_config import file_info, data_info
from .read_functions import tprint, check_extent
from .core import Reader_OBS_sep

class Reader_CLDASNC(Reader_OBS_sep):
    def __init__(self, time_start:Union[datetime.datetime, pd.Timestamp], length:int, interval:int, dsname='CLDASNC', **kwargs):
        '''
        :param time_start: 开始时间, 世界时
        :param length: 长度, hours
        :param interval: 间隔, hours
        :param dsname: 数据集
        '''
        super().__init__(time_start, length, interval, dsname, **kwargs)
        
        # 文件信息
        self.file_root      = file_info[self.dsname]['file_root']
        self.file_format    = file_info[self.dsname]['file_format']
        self.file_re        = file_info[self.dsname]['file_re']
        self.file_interval  = file_info[self.dsname]['file_interval']
        self.file_timefmt   = file_info[self.dsname]['file_timefmt']
        self.file_var       = file_info[self.dsname]['file_var']
        self.obs_interval   = file_info[self.dsname]['obs_interval']
        
        # 数据信息
        self.renames        = data_info[self.dsname]['renames']
        self.units          = data_info[self.dsname]['units']
        self.other_vars     = data_info[self.dsname]['other_vars']
        
        # 输入信息检查
        self.time_check     = self.check_time()
        
        # 获取信息
        self.extract_base_infos()
        self.extract_field_info()


    def get_filepath(self, varname:str, time: Union[pd.Timestamp, datetime.datetime]):
        '''
        根据文件关键字获取对应文件
        '''
        
        if varname in ['topo', 'TOPO']:
            return '/data/Datasets/CLDAS/TOPO.nc'
        
        file_root = self.file_root
        file_format = self.file_format
        
        time_str = pd.to_datetime(time).strftime(self.file_timefmt)
        file_date = pd.to_datetime(time).strftime(r"%Y%m%d")
        
        # var_mapping = {
        #     'ws10': 'WIN', 'prec': 'PRE', 
        #     't2m': 'TMP', 'r2m': 'SHU', 
        #     'sp': 'PRS', 'issrd': 'SSRA', 
        #     'lon': '*',  'lat': '*',
        # }
        var_mapping = self.file_var
        varname = var_mapping.get(varname, varname)
        
        if not varname in var_mapping.values():
            return None
        
        file_glob = file_format.format(var=varname, time=time_str)
        filepath_glob = os.path.join(file_root, file_date, file_glob)
        filepath_glob2 = os.path.join(file_root, file_glob)
        # print(filepath_glob)
        filepaths = glob(filepath_glob) + glob(filepath_glob2)
        
        """
        if len(filepaths) == 0:
            file_glob_bak = f"/data/Datasets/CLDAS/{time_str[:4]}/{time_str[:8]}/{varname}_{time_str}.nc"
            filepaths = glob(file_glob_bak)
        """

        if len(filepaths) == 0:
            print(f"[WARNING] ({varname}, {tprint(time)}) 匹配到 0 个文件, 请核实")
            print(filepath_glob)
            return None
        
        if (len(filepaths) > 1) and varname not in ['*', 'any', 'lon', 'lat']:
            # print(f"[WARNING] ({varname}, {tprint(time)}) 匹配到多个文件, 默认返回匹配的第一个文件")
            # print(filepaths)
            pass
        
        return filepaths[0]


    def get_data(self, filepath:str, variable:str, select=True, attribute='value') -> Union[np.ndarray, None]:
        
        if not filepath:
            return None
        
        def get_attribute(variable, attribute):
            lon_lat = {'lon', 'lat'}
            matched = set([variable, attribute]) & lon_lat
            if len(matched) == 2:
                return None
            elif len(matched) == 1:
                return matched.pop()
            else:
                return 'value'
        
        attribute = get_attribute(variable, attribute)

        if attribute is None:
            print(f"[ERROR] `get_data` 中, 输入的 `variable` 与 `attribute` 相悖")
            return None
        elif attribute == 'lon':
            variable = 'lon'
        elif attribute == 'lat':
            variable = 'lat'
        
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
        
        if variable == 'any':
            var_name = ds_vars[0]
            # print(f"[Notice] 输入的变量为 `any`, 默认读取 `Dataset` 中的第一个变量: `{variable}`")
        
        try:
            data = ds[var_name]
            lons = ds[self.renames['lon']]
            lats = ds[self.renames['lat']]
        except Exception as e:
            print(f"[ERROR] 读取数据失败 `{variable}:{var_name}`, {filepath}: {e}")
            ds.close()
            del ds
            return None
        
        ds.close()
        del ds
        
        # 切片
        if select == True and check_extent(self.extent):
            lon_min, lon_max, lat_min, lat_max = self.extent
            sel_condition = {
                self.renames['lon']: slice(lon_min, lon_max), 
                self.renames['lat']: slice(lat_min, lat_max)}
        else:
            select = False
            sel_condition = {}
        
        # 单独经纬度处理
        if attribute in ['lon', 'lat']:
            try: 
                # 排序
                data = data.sortby(var_name)
                # 切片
                if select:
                    data = data.sel({var_name:sel_condition[var_name]})
                return data.values.squeeze()
            except Exception as e:
                print(f"[ERROR] 处理 `{attribute}` 排序 (切片) 失败 {filepath}: {e}")
                return data.values.squeeze()
        
        # 其他变量 -> lat行 x lon列，从小到大
        try:
            dims_ordered = [self.renames['lat'], self.renames['lon']]
            dims_ordered = dims_ordered + sorted(list(set(data.dims) - set(dims_ordered)))
            data = data.transpose(*dims_ordered)
            data = data.sortby(self.renames['lon']).sortby(self.renames['lat'])
            if select:
                data = data.sel(sel_condition)
            pass
        except Exception as e:
            print(f"[ERROR] 处理 `{variable}` 排序 (切片) 失败 {filepath}: {e}")
        
        return data.values.squeeze()


#%%
