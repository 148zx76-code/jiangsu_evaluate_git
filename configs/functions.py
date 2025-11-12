# -*- encoding: utf-8 -*-
'''
Created on 2024/09/13 09:33:37

@author: BOJUN WANG
'''
import copy
import os
import datetime
import pandas as pd
import numpy as np
from typing import Union, Any

from .un_config import output_prefix, folder_mapping

tprint = lambda time: time.strftime("%Y-%m-%dT%H")

def convert_time(time, zone=None, fmt=None):
    '''
    :param time: time to convert
    :param zone: ['utc2bj', 'bj2utc']
    '''
    if not fmt is None:
        time = pd.to_datetime(str(time), format=fmt)
    else:
        time = pd.to_datetime(time)
    
    if zone == 'utc2bj':
        time = time + pd.Timedelta(hours=8)
    if zone == 'bj2utc':
        time = time - pd.Timedelta(hours=8)

    return time


def get_report_type(length, interval):
    if (interval == 1) & (length <= 24):
        report_type = 'hourly'
    elif (interval == 3) & (length <= 24):
        report_type = 'imminent'
    elif (interval == 24) & (length <= 24):
        report_type = 'imminent'
    elif (interval == 24) & (length <= 72):
        report_type = 'short-term'
    elif (interval == 24) & (length > 72):
        report_type = 'medium-term'
    else:
        print("[WARNING] 没有匹配到合适的 `report_type`, 将赋值为 `other` ")
        return 'other'
    return report_type


# def get_period(interval):
    
#     if interval >=1 and interval <= 6:
#         return 2
#     elif interval == 24:
#         return 3
#     elif interval >= 168 and interval <= 360:
#         return 4
#     elif interval > 480 and interval < 960:
#         return 5
#     elif interval > 2000 and interval < 2400:
#         return 6
#     elif interval > 7200:
#         return 7
#     else:
#         print("[WARNING] 没有匹配到合适的 `period`, 将赋值为 `-1` ")
#         return -1


def get_period_name(period, length, interval):
    if period == 1:
        return "minute", interval/60, length/60
    elif period == 2:
        return "hour", interval, length
    elif period == 3:
        return "day", interval*24, length*24
    elif period == 4:
        return "month", interval*24*30, length*24*30
    elif period == 5:
        return "year", interval*24*365, length*24*365
    else:
        raise ValueError(f"输入的 `period` 应为 1-5 ")


def get_forecast_type(length, interval):
    if (interval == 3) & (length <= 24):
        forecast_type = 'imminent'
    elif (interval == 24) & (length <= 24):
        forecast_type = 'imminent'
    elif (interval == 24) & (length <= 72):
        forecast_type = 'short-term'
    elif (interval == 24) & (length > 72):
        forecast_type = 'medium-term'
    elif interval == 1:
        forecast_type = 'hourly'
    elif interval == 24:
        forecast_type = 'daily'
    else:
        print("[WARNING] 没有匹配到合适的 `forecast_type`, 将赋值为 `other` ")
        return 'other'
    
    return forecast_type


def get_formatted_times(time: Union[pd.Timestamp, datetime.datetime]):
    return dict(
        yyyy = time.strftime('%Y'), 
        mm = time.strftime('%m'), 
        dd = time.strftime('%d'), 
        hh = time.strftime('%H'), 
        ymdh = time.strftime('%Y%m%d%H'), 
        ymd = time.strftime('%Y%m%d'), 
        ym = time.strftime('%Y%m'), 
    )


def get_time_type(time_type:str):
    time_type = time_type.lower()
    if time_type in ['hour', 'h']:
        return 'h'
    elif time_type in ['day', 'd']:
        return 'd'
    elif time_type in ['month', 'm']:
        return 'MS'
    elif time_type in ['quarter', 'q']:
        return 'QS'
    elif time_type in ['year', 'y']:
        return 'YS'
    else:
        print("没有匹配到合适的 `statis_type` ")
        return 'd'


def get_outpath(var:str=None, time_start=None, time_stop=None, filetype:str='png', *args, **kwargs):
    
    outroot = kwargs.pop('outroot', output_prefix)
    region_folder = kwargs.pop('region_folder', None)
    dsname_folder = kwargs.pop('dsname_folder', None)
    time_folder = kwargs.pop('time_folder', None)
    region = kwargs.pop('region', region_folder)
    zone = kwargs.pop('zone', None)
    folder_mapping_local = kwargs.pop('folder_mapping', folder_mapping)
    
    def get_var_folder_from_var():
        var_std = copy.deepcopy(var)
        if var_std.endswith('_min') or var_std.endswith('_max'):
            var_std = var_std.rsplit('_', 1)[0]
        return folder_mapping_local.get(var_std, var_std)
    
    var_folder = kwargs.pop('var_folder', get_var_folder_from_var())
    
    if isinstance(time_folder, (pd.Timestamp, datetime.datetime)):
        if zone is not None: time_folder = convert_time(time_folder, zone)
        time_folder = time_folder.strftime('%Y%m%d%H')
    if isinstance(time_start, (pd.Timestamp, datetime.datetime)):
        if zone is not None: time_start = convert_time(time_start, zone)
        time_start = time_start.strftime('%m%d%H')
    if isinstance(time_stop, (pd.Timestamp, datetime.datetime)):
        if zone is not None: time_stop = convert_time(time_stop, zone)
        time_stop = time_stop.strftime('%m%d%H')
    
    if isinstance(region, list):
        region = '-'.join(region)
    
    outdir_list = filter(None, [outroot, region_folder, dsname_folder, time_folder, var_folder])
    outdir = os.path.join(*outdir_list)
    os.makedirs(outdir, exist_ok=True)
    
    filename_list = filter(None, [time_start, time_stop, region, var] + list(args) + list(kwargs.values()))
    filename = '_'.join(filename_list) + r'.' + filetype
    
    outpath = os.path.join(outdir, filename)
    
    return outpath


def print_ndarray_info(array: np.ndarray):
    print("———————— Ndarray Infos ————————")
    print(f"Shape: {array.shape}")
    print(f"Min: {np.nanmin(array)}")
    print(f"Max: {np.nanmax(array)}")
    print(f"Mean: {np.nanmean(array)}")
    print(f"Std: {np.nanstd(array)}")
    
    return None


def print_exec_info(time_start, length:int, interval:int, ttype='小时', **kwargs):
    time_start_str = pd.to_datetime(time_start).strftime('%Y-%m-%d %H:%M:%S')
    
    print(
        80 * '—',
        '\n' + f"[{time_start_str}] - 跨度:{length:03d}{ttype} 间隔:{interval:02d}{ttype}",
        f"{' '.join(['{}:{}'.format(k, kwargs[k]) for k in kwargs])}",
        '\n' + 80 * '—'
    )
    
    return None


# 杆塔合并
def merge_towers(towers):
    '''
    将 towers 进行合并, towers 须为整数型数组
    df_group = df.groupby([...])[col_tower].apply(list)
    df_group[col_tower] = df_group[col_tower].apply(merge_towers)
    
    :param towers: list|pd.Series|np.ndarray
    :return: str
    '''
    
    # 数据检查：确保所有值是整数，如果不是整数尝试转换为整数，如果失败则去掉
    towers_new = []
    N_nan = 0
    towers_nan = []
    for tower in towers:
        try:
            import re
            match = re.search(r'\d+', tower)
            tower_num = match.group(0) if match else tower
            # 尝试将元素转换为整数
            tower_num = int(float(tower_num))
            towers_new.append(tower_num)
        except Exception:
            N_nan = N_nan + 1
            towers_nan.append(tower)
            continue
    
    # 数据检查：确保没有重复的值
    towers_new = list(set(towers_new))
    # 排序
    towers_new = sorted(towers_new)
    
    N_dup = len(towers) - len(towers_new) - N_nan
    
    if len(towers) != len(towers_new):
        print(f"[WARNING] 输入的杆塔 ID 中包含重复值 ({N_dup}/{len(towers)}) 无效值: {towers_nan} ({N_nan}/{len(towers)})")
    
    towers_merged = []
    start = None
    for i in range(len(towers_new)):
        if start is None:
            start = towers_new[i]
        elif towers_new[i] != towers_new[i-1] + 1:
            if start == towers_new[i-1]:
                towers_merged.append(f"{start}")
            else:
                towers_merged.append(f"{start}-{towers_new[i-1]}")
            start = towers_new[i]
    if start is not None:
        if start == towers_new[-1]:
            towers_merged.append(f"{start}")
        else:
            towers_merged.append(f"{start}-{towers_new[-1]}")
    return ','.join(towers_merged)

#%%
def flatten_excel(
    dataframe:pd.core.frame.DataFrame, 
    index:list,
    columns:str,
    values:str,
):
    # # 去除重复索引值
    # dataframe = dataframe.copy().drop_duplicates(subset=index+[columns], keep='first')
    
    return dataframe.pivot_table(
        index = index,
        columns = columns,
        values = values,
        aggfunc = 'first'
    ).reset_index()

