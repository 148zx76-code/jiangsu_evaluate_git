# -*- encoding: utf-8 -*-
'''
Created on 2025/06/26 14:57:30

@author: BOJUN WANG
'''
#%%
import warnings
warnings.filterwarnings('ignore')

import argparse
import os
import copy
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Iterable
from joblib import Parallel, delayed
from configs import tz_cst, tz_utc
from model import GetSession, StatRegionObservationTable, StatRegionForecastTable
from model import session_merge_from_df, session_delete_from_df, session_clear_all
from read import Reader_GFS as Reader
from read import cal_wind_level, cal_weather_code
from plot import Plotter, get_title
from configs import convert_time, print_exec_info, get_period_name, get_outpath
from statis import statis_fcst_basic, statis_line_fcst_basic, statis_point_fcst_basic

from configs.un_config_JS import region_EN, reader_kw, plotter_kw
from configs.un_config_JS import statis_level_1

#%%
data_from = 'GFS'
dsname  = 'GFS'
outroot = f'outpics'

def calculate_issrd(interval):

    def _calc(ssrd):
        if ssrd is None: return ssrd
        return ssrd / (interval * 60 * 60)

    return _calc


def exec_main(exec_time:pd.Timestamp, length:int=25, interval:int=24):
    """预报执行主程序

    Args:
        start (pd.Timestamp): 开始时间, 北京时
        length (int): 执行长度, 单位: 小时
    """

    outfolder = exec_time.strftime('%Y%m%d%H')
    outdir = os.path.join(outroot, dsname, outfolder)
    os.makedirs(outdir, exist_ok=True)

    # 数据读取
    print("\n------ 数据读取 ------")
    start_cst = exec_time.astimezone(tz_cst) - pd.Timedelta(hours=interval)
    start_utc = exec_time.astimezone(tz_utc) - pd.Timedelta(hours=interval)    # 时间处理

    reader = Reader(start_utc, length, interval, dsname=dsname, outroot=outdir, **reader_kw)
    time_ranges = reader.time_ranges

    ssrd_list = reader.extract_data("ssrd", method="last", to_tiff=True)
    wspd_list = reader.extract_data("wins", method="last", to_tiff=True)
    start_time_str=start_cst.strftime("%Y%m%d%H")

    # 统计
    print("\n------ 区划统计 ------")
    def exec_statis(data_i):
        start_i, stop_i = time_ranges[data_i]
        start_i = convert_time(start_i, "utc2bj")
        stop_i = convert_time(stop_i, "utc2bj")
        statis_args = dict(
            time_fb=exec_time.replace(tzinfo=None),
            time_start=start_i,
            time_stop=stop_i,
            time_step=interval,
            region_keys=['PAC', 'NAME'],
            wspd_tif=wspd_list[data_i]['tiff_path'],
            ssrd_tif=ssrd_list[data_i]['tiff_path'],
        )

        stat_list = []
        stat_list.append(statis_fcst_basic(region_shpfile=statis_level_1, **statis_args))

        return stat_list

    statis_list = [exec_statis(i) for i,_ in enumerate(time_ranges)]
    statis_list = [item for sublist in statis_list for item in sublist]

    df_combined = pd.concat(statis_list, axis=0, ignore_index=True)
    df_combined = df_combined.round(2)

    df_outpath  = os.path.join(outdir, f'{outfolder}.csv')
    df_combined.to_csv(df_outpath, index=False)
    print(df_outpath)

    return 0

def get_exec_time(interval):
    # 获取当前时间
    time_now_cst = datetime.now(tz_cst) + pd.Timedelta(hours=interval)
    time_exec_cst = time_now_cst.replace(hour=0, minute=0, second=0, microsecond=0)
    time_exec_cst = time_exec_cst - pd.Timedelta(days=1)
    
    return time_exec_cst


#%%
if __name__=='__main__':

    print("[START TIME]:", datetime.now(tz_cst).strftime('%Y-%m-%d %H:%M:%S'))

    # 默认参数
    length = 25
    interval = 1
    time = get_exec_time(interval)

    parser = argparse.ArgumentParser(description=dsname)
    parser.add_argument(
        '--time', '-t', type=lambda s:pd.to_datetime(s, format='%Y%m%d%H'), 
        default=time, help='yyyymmddHH, 执行时间(CST), default=now', )
    parser.add_argument('--length', '-l', type=int, default=length, help=f'int, 时间跨度, default={length}', )
    parser.add_argument('--interval', '-i', type=float, default=interval, help=f'float, 时间跨度, default={interval}', )

    args = parser.parse_args()

    exec_time = args.time
    exec_length = args.length
    exec_interval = args.interval

    exec_status = exec_main(exec_time, exec_length, exec_interval)

    print("[FINISHED TIME]:", datetime.now(tz_cst).strftime('%Y-%m-%d %H:%M:%S'))
    exit(exec_status)

# %%
