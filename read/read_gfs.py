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
from numpy import ndarray, dtype

from .read_config import file_info, data_info
from .read_functions import tprint, check_extent
from .core import Reader_Fcst

class Reader_GFS(Reader_Fcst):
    def __init__(self, time_start:Union[datetime.datetime, pd.Timestamp], length:int, interval:int, dsname='GFS_3', **kwargs):
        '''
        :param time_start: 开始时间, 世界时
        :param length: 长度, hours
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

        filepaths = []

        fbyear_str = fb_time.strftime("%Y")
        ybyear_str = time.strftime("%Y")
        fbtime_folder = fb_time.strftime("%Y%m%d%H")
        fbtime_str = fb_time.strftime("%m%d%H")
        ybtime_str = time.strftime("%m%d%H")
        fbhour_str = fb_time.strftime("%H")
        fbdate_str = fb_time.strftime("%Y%m%d")
        ybdate_str = time.strftime("%Y%m%d")
        yb_step = time - fb_time
        yb_step_hour = str(int((yb_step.days * 24) + (yb_step.seconds // 3600))).zfill(3)

        file_format = self.file_format
        filename_glob = file_format.format(
            fb_time=fbtime_str,
            yb_time=ybtime_str,
            fb_hour=fbhour_str,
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

        if self.dsname in ["GFS", "GFS_3H"]:
            filename_globs = [
                filename_glob,
                filename_glob + ".grib2",
            ]
            file_roots = [
                self.file_root,
                "/nas/Datasets/NCEP/GFS-0P25",]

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



#%%
