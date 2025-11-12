# -*- encoding: utf-8 -*-
'''
Created on 2024/09/13 12:19:41

@author: BOJUN WANG
'''
import os

from pytz import timezone

tz_cst = timezone("Asia/Shanghai")
tz_utc = timezone("UTC")

output_prefix = '/share/data'

# ID 类映射
period_mapping = {'1min':1, '1h':2, '1d': 3, '1MS': 4, '1QS': 5, '1YS': 6}
report_type_mapping = {'imminent':1, 'short-term': 2, 'medium-term': 3, 'long-term': 4, 'other': -1}

# 重命名的文件夹名, 一类变量放在一个文件夹
folder_mapping = dict(
    pre     = 'prec',
    prec    = 'prec',
    tp      = 'prec',
    rain    = 'prec',
    snow    = 'prec',
    sleet   = 'prec',
    tmp     = 'temp',
    t2m     = 'temp',
    tavg    = 'temp',
    tmax    = 'temp',
    tmin    = 'temp',
    r2m     = 'rh',
    ws10    = 'wins',
    gust    = 'wins',
    gust3   = 'wins',
    gust6   = 'wins',
    uwind   = 'wins',
    vwind   = 'wins',
    u10     = 'wins',
    v10     = 'wins',
    wind    = 'wins',
    wlev    = 'wins',
    wspd    = 'wins',
    wdir    = 'wins',
    ice_rime    = 'ice',    # 雾凇
    ice_glaze   = 'ice',    # 雨凇
    ice_mixed   = 'ice',    # 混合凇
    h200 = 'gph',
    h500 = 'gph',
    h700 = 'gph',
    h850 = 'gph',
)

