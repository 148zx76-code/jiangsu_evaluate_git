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
import xarray as xr
from glob import glob
from typing import Union, Any

from .read_config import file_info, data_info
from .read_functions import tprint, check_extent, predict_storm_TAverage, predict_storm_TStamp
from .core import Reader_Fcst

class Reader_ECNC(Reader_Fcst):
    def __init__(self, time_start:Union[datetime.datetime, pd.Timestamp], length:int, interval:int, dsname='D1D', **kwargs):
        '''
        :param time_start: 开始时间, 世界时
        :param length: 长度, hours
        :param interval: 间隔, hours
        :param dsname: 数据集
        '''
        super().__init__(time_start, length, interval, dsname, **kwargs)

        self.dsname = self.dsname if self.time_length <= 48 or self.dsname.endswith('_6H') else self.dsname+'_6H'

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

        if self.dsname.startswith("D1D"):
            filename_globs = [
                f"hhups_{fbtime_str}00{ybtime_str}00.nc",
                f"W_NAFP_C_ECMF_*_P_D1D{fbtime_str}00{ybtime_str}*-ACHN.nc",
            ]
            file_roots = [
                "/data/Datasets/yl_qx/ECMWF/D1D/nc",]

            for file_root in file_roots:
                for filename_glob in filename_globs:
                    filepaths.extend(glob(os.path.join(file_root, filename_glob)))
                    filepaths.extend(glob(os.path.join(file_root, fbtime_folder, filename_glob)))
                    filepaths.extend(glob(os.path.join(file_root, fbyear_str, fbtime_folder, filename_glob)))
                    if len(filepaths) > 0:
                        return filepaths[0]

        print(os.path.join(file_root, fbtime_folder, filename_glob))
        return None


    def get_data(self, filepath:str, variable:str, select=True, attribute='value'):

        # 区分 3 小时数据, 还是 6小时数据 的变量
        if variable in ['gust', 'tmax', 'tmin']:
            variable = variable+'6' if self.dsname.endswith('_6H') else variable+'3'

        var_name = self.renames.get(variable, variable)

        select_kw = {}

        if not isinstance(var_name, str):
            if isinstance(var_name, (tuple, list)) and len(var_name)==2:
                var_name, kwargs = var_name
                if isinstance(var_name, str) and isinstance(kwargs, dict):
                    select_kw.update(kwargs)
                else:
                    print(f"[ERROR] {variable} 的重命名信息 {(var_name, kwargs)} 错误")
                    return None
            else:
                print(f"[ERROR] {variable} 的重命名信息 {var_name} 错误")
                return None

        if 'level' in select_kw:
            level = select_kw.pop("level")
            if level is not None: 
                select_kw.update(isobaricInhPa=level)

        try:
            #grbs = pygrib.open(filepath)
            grbs = xr.open_dataset(filepath)
        except Exception as e:
            print(f"[ERROR] 打开文件失败 {filepath}: {e}")
            return None

        #grbs_vars = [grb.name for grb in grbs]
        grbs_vars = [v for v in grbs.data_vars]

        if len(grbs_vars) == 0:
            print(f"[ERROR] `Dataset` 中数据为空: {filepath}")
            return None

        if variable in ['any', 'lon', 'lat']:
            var_name = grbs_vars[-1]
            # print(f"[Notice] 输入的变量为 `{variable}`, 默认读取 `Dataset` 中的第一个变量: `{var_name}`")

        try:
            #grb_sel = grbs.select(name=var_name, **select_kw)[0]
            grb_sel = grbs[var_name].sel(**select_kw)
        except Exception as e:
            print(f"[ERROR] 数据集不包含变量 `{variable}:{var_name}`, {filepath}: {e}")
            grbs.close()
            return None

        try:
            data = grb_sel.values.squeeze()
            #lats, lons = grb_sel.latlons()
            lat = grb_sel.latitude.values
            lon = grb_sel.longitude.values
            lons, lats = np.meshgrid(lon, lat)
        except Exception as e:
            print(f"[ERROR] 读取数据失败 `{variable}:{var_name}`, {filepath}: {e}")
            grbs.close()
            del grbs, grb_sel
            return None

        grbs.close()
        del grbs, grb_sel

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
