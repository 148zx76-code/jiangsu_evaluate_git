# -*- encoding: utf-8 -*-
'''
Created on 2024/09/11 15:37:27

@author: BOJUN WANG
'''
#%%
import warnings
import copy
import pandas as pd
import geopandas as gpd
from .statis_core import *
from .statis_base import *


def statis_none(region_shpfile, region_keys, **kwargs):
    # 读取 shapefile
    gdf = gpd.read_file(region_shpfile)
    
    # 筛选已有的列并获取缺失的列
    existing_cols = list(set(region_keys) & set(gdf.columns))
    missing_cols = list(set(region_keys) - set(gdf.columns))
    
    # 只保留已有的列
    gdf = gdf[existing_cols]
    
    # 补充缺失的列
    if missing_cols:
        gdf[missing_cols] = None
    
    # 动态添加 kwargs 提供的列和值
    for key, val in kwargs.items():
        gdf[key] = val

    return gdf


def statis_obs_basic(
    time_start, time_stop, region_shpfile, region_keys,
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmax_tif=None, tmin_tif=None, rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None, 
    **kwargs
):
    '''
    :param time_start: 开始时间
    :param time_stop: 结束时间
    :param region_shpfile: shapefile 路径
    :param region_keys: 需要的矢量列名
    :param prec_tif: 降水量
    :param rain_tif: 降雨量
    :param snow_tif: 降雪量
    :param sleet_tif: 雨夹雪量
    :param sp_tif: 地表气压
    :param tavg_tif: 平均气温
    :param tmax_tif: 最高气温
    :param tmin_tif: 最低气温
    :param rh_tif: 相对湿度
    :param wins_tif: 平均风速
    '''
    
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    stat_res.append(general_statis(prec_tif, region_shpfile, key_cols=region_keys, varname='prec'))
    stat_res.append(general_statis(rain_tif, region_shpfile, key_cols=region_keys, varname='rain'))
    stat_res.append(general_statis(snow_tif, region_shpfile, key_cols=region_keys, varname='snow'))
    stat_res.append(general_statis(sleet_tif, region_shpfile, key_cols=region_keys, varname='sleet'))
    stat_res.append(general_statis(sp_tif, region_shpfile, key_cols=region_keys, varname='sp'))
    stat_res.append(general_statis(tavg_tif, region_shpfile, key_cols=region_keys, varname='tavg'))
    stat_res.append(general_statis(tmax_tif, region_shpfile, key_cols=region_keys, varname='tmax'))
    stat_res.append(general_statis(tmin_tif, region_shpfile, key_cols=region_keys, varname='tmin'))
    stat_res.append(general_statis(rh_tif, region_shpfile, key_cols=region_keys, varname='rh'))
    stat_res.append(general_statis(rmin_tif, region_shpfile, key_cols=region_keys, varname='rmin'))
    stat_res.append(general_statis(rmax_tif, region_shpfile, key_cols=region_keys, varname='rmax'))
    stat_res.append(general_statis(wins_tif, region_shpfile, key_cols=region_keys, varname='wins'))
    
    stat_res = [x for x in stat_res if x is not None]
    
    if len(stat_res)==0:
        return None
    
    stat_res = [pd.DataFrame(res) for res in stat_res]
    
    stat_df = stat_res[0]
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_fcst_basic(
    time_fb, time_start, time_stop, region_shpfile, region_keys,
    **kwargs
):
    '''
    :param time_fb: 发报时间
    :param time_start: 预报开始时间
    :param time_stop: 预报结束时间
    :param region_shpfile: shapefile 路径
    :param region_keys: 需要的矢量列名
    :param prec_tif: 降水量
    :param rain_tif: 降雨量
    :param snow_tif: 降雪量
    :param sleet_tif: 雨夹雪量
    :param sp_tif: 地表气压
    :param tavg_tif: 平均气温
    :param tmax_tif: 最高气温
    :param tmin_tif: 最低气温
    :param rh_tif: 相对湿度
    :param wins_tif: 平均风速
    :param gust_tif: 阵风风速
    :param cape_tif: 对流有效位能
    :param storm_tif: 雷暴
    :param ice_tif: 覆冰
    '''
    
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")

    tif_kwargs = {key:kwargs[key] for key in kwargs if key.endswith("_tif")}
    for key in tif_kwargs:
        kwargs.pop(key, None)

    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    for key in tif_kwargs:
        varname = key[:-4]
        if varname == "wori":
            stat_res.append(wind_orientation_statis(tif_kwargs[key], region_shpfile, key_cols=region_keys, varname=varname))
            continue
        stat_res.append(general_statis(tif_kwargs[key], region_shpfile, key_cols=region_keys, varname=varname))

    stat_res = [x for x in stat_res if x is not None]
    stat_res = [pd.DataFrame(res) for res in stat_res]
    
    if len(stat_res)==0:
        stat_df = pd.DataFrame(columns=region_keys)
    else:
        stat_df = copy.deepcopy(stat_res[0])
    
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    for key in tif_kwargs:
        varname = key[:-4]
        if any([col.startswith(varname) for col in stat_df.columns]):
            continue
        if varname == "wori":
            stat_df[f"{varname}_most"] = np.nan
        else:
            stat_df[f"{varname}_mean"] = np.nan
            stat_df[f"{varname}_max"] = np.nan
            stat_df[f"{varname}_min"] = np.nan
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_line_fcst_basic(
    time_fb, time_start, time_stop, region_shpfile, region_keys, 
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmax_tif=None, tmin_tif=None, 
    rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None, 
    gust_tif=None, cape_tif=None, storm_tif=None, ice_tif=None, 
    ffcdi_tif=None,
    **kwargs
):
    '''
    :param time_fb: 发报时间
    :param time_start: 预报开始时间
    :param time_stop: 预报结束时间
    :param region_shpfile: shapefile 路径
    :param region_keys: 需要的矢量列名
    :param prec_tif: 降水量
    :param rain_tif: 降雨量
    :param snow_tif: 降雪量
    :param sleet_tif: 雨夹雪量
    :param sp_tif: 地表气压
    :param tavg_tif: 平均气温
    :param tmax_tif: 最高气温
    :param tmin_tif: 最低气温
    :param rh_tif: 相对湿度
    :param wins_tif: 平均风速
    :param gust_tif: 阵风风速
    :param cape_tif: 对流有效位能
    :param storm_tif: 雷暴
    :param ice_tif: 覆冰
    '''
    
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    tif_kwargs = {key:kwargs[key] for key in kwargs if key.endswith("_tif")}
    for key in tif_kwargs:
        kwargs.pop(key, None)
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    for key in tif_kwargs:
        varname = key[:-4]
        if varname == "wori":
            stat_res.append(wind_orientation_statis(tif_kwargs[key], region_shpfile, key_cols=region_keys, varname=varname))
            continue
        stat_res.append(general_statis(tif_kwargs[key], region_shpfile, key_cols=region_keys, varname=varname))
    
    stat_res = [x for x in stat_res if x is not None]
    stat_res = [pd.DataFrame(res) for res in stat_res]
    if len(stat_res)==0:
        stat_df = pd.DataFrame(columns=region_keys)
    else:
        stat_df = copy.deepcopy(stat_res[0])
    
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    for key in tif_kwargs:
        varname = key[:-4]
        if any([col.startswith(varname) for col in stat_df.columns]):
            continue
        if varname == "wori":
            stat_df[f"{varname}_most"] = np.nan
        else:
            stat_df[f"{varname}_mean"] = np.nan
            stat_df[f"{varname}_max"] = np.nan
            stat_df[f"{varname}_min"] = np.nan
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_fcst_ice(
    time_fb, time_start, time_stop, region_shpfile, region_keys, region_ice, 
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmax_tif=None, tmin_tif=None, rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None, 
    gust_tif=None, cape_tif=None, storm_tif=None, ice_tif=None, 
    **kwargs
):
    '''
    :param time_fb: 发报时间
    :param time_start: 预报开始时间
    :param time_stop: 预报结束时间
    :param region_shpfile: shapefile 路径
    :param region_keys: 需要的矢量列名
    :param prec_tif: 降水量
    :param rain_tif: 降雨量
    :param snow_tif: 降雪量
    :param sleet_tif: 雨夹雪量
    :param sp_tif: 地表气压
    :param tavg_tif: 平均气温
    :param tmax_tif: 最高气温
    :param tmin_tif: 最低气温
    :param rh_tif: 相对湿度
    :param wins_tif: 平均风速
    :param gust_tif: 阵风风速
    :param cape_tif: 对流有效位能
    :param storm_tif: 雷暴
    :param ice_tif: 覆冰
    '''
    
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    stat_res.append(general_statis(prec_tif, region_shpfile, key_cols=region_keys, varname='prec'))
    stat_res.append(general_statis(rain_tif, region_shpfile, key_cols=region_keys, varname='rain'))
    stat_res.append(general_statis(snow_tif, region_shpfile, key_cols=region_keys, varname='snow'))
    stat_res.append(general_statis(sleet_tif, region_shpfile, key_cols=region_keys, varname='sleet'))
    stat_res.append(general_statis(sp_tif, region_shpfile, key_cols=region_keys, varname='sp'))
    stat_res.append(general_statis(tavg_tif, region_shpfile, key_cols=region_keys, varname='tavg'))
    stat_res.append(general_statis(tmax_tif, region_shpfile, key_cols=region_keys, varname='tmax'))
    stat_res.append(general_statis(tmin_tif, region_shpfile, key_cols=region_keys, varname='tmin'))
    stat_res.append(general_statis(rh_tif, region_shpfile, key_cols=region_keys, varname='rh'))
    stat_res.append(general_statis(rmin_tif, region_shpfile, key_cols=region_keys, varname='rmin'))
    stat_res.append(general_statis(rmax_tif, region_shpfile, key_cols=region_keys, varname='rmax'))
    stat_res.append(general_statis(wins_tif, region_shpfile, key_cols=region_keys, varname='wins'))
    stat_res.append(general_statis(gust_tif, region_shpfile, key_cols=region_keys, varname='gust'))
    stat_res.append(general_statis(cape_tif, region_shpfile, key_cols=region_keys, varname='cape'))
    stat_res.append(general_statis(storm_tif, region_shpfile, key_cols=region_keys, varname='storm'))
    stat_res.append(ice_risk_statis(ice_tif, region_shpfile, key_cols=region_keys, ice_col=region_ice, varname='ice'))
    
    stat_res = [x for x in stat_res if x is not None]
    
    if len(stat_res)==0:
        return None
    
    stat_res = [pd.DataFrame(res) for res in stat_res]
    
    stat_df = stat_res[0]
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_point_fcst_ice(
    time_fb, time_start, time_stop, region_shpfile, region_keys, region_ice, 
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmax_tif=None, tmin_tif=None, rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None, 
    gust_tif=None, cape_tif=None, storm_tif=None, ice_tif=None, 
    **kwargs
):
    '''
    :param time_fb: 发报时间
    :param time_start: 预报开始时间
    :param time_stop: 预报结束时间
    :param region_shpfile: shapefile 路径
    :param region_keys: 需要的矢量列名
    :param prec_tif: 降水量
    :param rain_tif: 降雨量
    :param snow_tif: 降雪量
    :param sleet_tif: 雨夹雪量
    :param sp_tif: 地表气压
    :param tavg_tif: 平均气温
    :param tmax_tif: 最高气温
    :param tmin_tif: 最低气温
    :param rh_tif: 相对湿度
    :param wins_tif: 平均风速
    :param gust_tif: 阵风风速
    :param cape_tif: 对流有效位能
    :param storm_tif: 雷暴
    :param ice_tif: 覆冰
    '''
    
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    stat_res.append(point_statis(prec_tif, region_shpfile, key_cols=region_keys, varname='prec'))
    stat_res.append(point_statis(rain_tif, region_shpfile, key_cols=region_keys, varname='rain'))
    stat_res.append(point_statis(snow_tif, region_shpfile, key_cols=region_keys, varname='snow'))
    stat_res.append(point_statis(sleet_tif, region_shpfile, key_cols=region_keys, varname='sleet'))
    stat_res.append(point_statis(sp_tif, region_shpfile, key_cols=region_keys, varname='sp'))
    stat_res.append(point_statis(tavg_tif, region_shpfile, key_cols=region_keys, varname='tavg'))
    stat_res.append(point_statis(tmax_tif, region_shpfile, key_cols=region_keys, varname='tmax'))
    stat_res.append(point_statis(tmin_tif, region_shpfile, key_cols=region_keys, varname='tmin'))
    stat_res.append(point_statis(rh_tif, region_shpfile, key_cols=region_keys, varname='rh'))
    stat_res.append(point_statis(rmin_tif, region_shpfile, key_cols=region_keys, varname='rmin'))
    stat_res.append(point_statis(rmax_tif, region_shpfile, key_cols=region_keys, varname='rmax'))
    stat_res.append(point_statis(wins_tif, region_shpfile, key_cols=region_keys, varname='wins'))
    stat_res.append(point_statis(gust_tif, region_shpfile, key_cols=region_keys, varname='gust'))
    stat_res.append(point_statis(cape_tif, region_shpfile, key_cols=region_keys, varname='cape'))
    stat_res.append(point_statis(storm_tif, region_shpfile, key_cols=region_keys, varname='storm'))
    stat_res.append(ice_risk_point_statis(ice_tif, region_shpfile, key_cols=region_keys, ice_col=region_ice, varname='ice'))
    
    stat_res = [x for x in stat_res if x is not None]
    
    if len(stat_res)==0:
        return None
    
    stat_res = [pd.DataFrame(res) for res in stat_res]
    
    stat_df = stat_res[0]
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_obs_pro(
    time_start, time_stop, time_step, region_shpfile, region_keys,
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmin_tif=None, tmax_tif=None, rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None,
    gust_tif=None, cape_tif=None, storm_tif=None, ice_tif=None, 
    **kwargs
):
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    if time_step == 3:
        prec_func = stat_func_prec_3
        rain_func = stat_func_prec_3
        snow_func = stat_func_snow_3
        sleet_func = stat_func_sleet_3
    elif time_step == 24:
        prec_func = stat_func_prec_24
        rain_func = stat_func_prec_24
        snow_func = stat_func_snow_24
        sleet_func = stat_func_sleet_24
    else:
        prec_func = stat_func_prec_24
        rain_func = stat_func_prec_24
        snow_func = stat_func_snow_24
        sleet_func = stat_func_sleet_24
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    stat_res.append(proportion_statis(prec_tif, region_shpfile, key_cols=region_keys, varname='prec', prop_func=prec_func))
    stat_res.append(proportion_statis(rain_tif, region_shpfile, key_cols=region_keys, varname='rain', prop_func=rain_func))
    stat_res.append(proportion_statis(snow_tif, region_shpfile, key_cols=region_keys, varname='snow', prop_func=snow_func))
    stat_res.append(proportion_statis(sleet_tif, region_shpfile, key_cols=region_keys, varname='sleet', prop_func=sleet_func))
    stat_res.append(general_statis(sp_tif, region_shpfile, key_cols=region_keys, varname='sp'))
    stat_res.append(general_statis(tavg_tif, region_shpfile, key_cols=region_keys, varname='tavg'))
    stat_res.append(general_statis(tmax_tif, region_shpfile, key_cols=region_keys, varname='tmax'))
    stat_res.append(general_statis(tmin_tif, region_shpfile, key_cols=region_keys, varname='tmin'))
    stat_res.append(general_statis(rh_tif, region_shpfile, key_cols=region_keys, varname='rh'))
    stat_res.append(general_statis(rmin_tif, region_shpfile, key_cols=region_keys, varname='rmin'))
    stat_res.append(general_statis(rmax_tif, region_shpfile, key_cols=region_keys, varname='rmax'))
    stat_res.append(proportion_statis(wins_tif, region_shpfile, key_cols=region_keys, varname='wins', prop_func=stat_func_wins))
    stat_res.append(proportion_statis(gust_tif, region_shpfile, key_cols=region_keys, varname='gust', prop_func=stat_func_wins))
    stat_res.append(cape_statis(cape_tif, region_shpfile, key_cols=region_keys))
    stat_res.append(storm_statis(storm_tif, region_shpfile, key_cols=region_keys))
    stat_res.append(ice_cover_statis(ice_tif, region_shpfile, key_cols=region_keys))
    
    stat_res = [x for x in stat_res if x is not None]
    
    if len(stat_res) == 0:
        return None
    
    stat_res = [pd.DataFrame(res) for res in stat_res]
    stat_df = copy.deepcopy(stat_res[0])
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    stat_df['time_step'] = time_step
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_fcst_pro(
    time_fb, time_start, time_stop, time_step, region_shpfile, region_keys,
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmin_tif=None, tmax_tif=None, rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None,
    gust_tif=None, cape_tif=None, storm_tif=None, ice_tif=None, 
    ffcdi_tif=None,
    **kwargs
):
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    if time_step == 3:
        prec_func = stat_func_prec_3
        rain_func = stat_func_prec_3
        snow_func = stat_func_snow_3
        sleet_func = stat_func_sleet_3
    elif time_step == 24:
        prec_func = stat_func_prec_24
        rain_func = stat_func_prec_24
        snow_func = stat_func_snow_24
        sleet_func = stat_func_sleet_24
    else:
        prec_func = stat_func_prec_24
        rain_func = stat_func_prec_24
        snow_func = stat_func_snow_24
        sleet_func = stat_func_sleet_24
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    stat_res.append(proportion_statis(prec_tif, region_shpfile, key_cols=region_keys, varname='prec', prop_func=prec_func))
    stat_res.append(proportion_statis(rain_tif, region_shpfile, key_cols=region_keys, varname='rain', prop_func=rain_func))
    stat_res.append(proportion_statis(snow_tif, region_shpfile, key_cols=region_keys, varname='snow', prop_func=snow_func))
    stat_res.append(proportion_statis(sleet_tif, region_shpfile, key_cols=region_keys, varname='sleet', prop_func=sleet_func))
    stat_res.append(general_statis(sp_tif, region_shpfile, key_cols=region_keys, varname='sp'))
    stat_res.append(general_statis(tavg_tif, region_shpfile, key_cols=region_keys, varname='tavg'))
    stat_res.append(general_statis(tmax_tif, region_shpfile, key_cols=region_keys, varname='tmax'))
    stat_res.append(general_statis(tmin_tif, region_shpfile, key_cols=region_keys, varname='tmin'))
    stat_res.append(general_statis(rh_tif, region_shpfile, key_cols=region_keys, varname='rh'))
    stat_res.append(general_statis(rmin_tif, region_shpfile, key_cols=region_keys, varname='rmin'))
    stat_res.append(general_statis(rmax_tif, region_shpfile, key_cols=region_keys, varname='rmax'))
    stat_res.append(proportion_statis(wins_tif, region_shpfile, key_cols=region_keys, varname='wins', prop_func=stat_func_wins))
    stat_res.append(proportion_statis(gust_tif, region_shpfile, key_cols=region_keys, varname='gust', prop_func=stat_func_wins))
    stat_res.append(cape_statis(cape_tif, region_shpfile, key_cols=region_keys))
    stat_res.append(storm_statis(storm_tif, region_shpfile, key_cols=region_keys))
    stat_res.append(ice_cover_statis(ice_tif, region_shpfile, key_cols=region_keys))
    stat_res.append(general_statis(ffcdi_tif, region_shpfile, key_cols=region_keys, varname='ffcdi'))
    
    stat_res = [x for x in stat_res if x is not None]
    
    if len(stat_res) == 0:
        return None
    
    stat_res = [pd.DataFrame(res) for res in stat_res]
    stat_df = copy.deepcopy(stat_res[0])
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    stat_df['time_step'] = time_step
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_point_fcst_pro(
    time_fb, time_start, time_stop, time_step, region_shpfile, region_keys,
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmin_tif=None, tmax_tif=None, rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None,
    gust_tif=None, cape_tif=None, storm_tif=None, ice_tif=None, 
    **kwargs
):
    '''
    :param time_fb: 发报时间
    :param time_start: 预报开始时间
    :param time_stop: 预报结束时间
    :param region_shpfile: shapefile 路径
    :param region_keys: 需要的矢量列名
    :param prec_tif: 降水量
    :param rain_tif: 降雨量
    :param snow_tif: 降雪量
    :param sleet_tif: 雨夹雪量
    :param sp_tif: 地表气压
    :param tavg_tif: 平均气温
    :param tmax_tif: 最高气温
    :param tmin_tif: 最低气温
    :param rh_tif: 相对湿度
    :param wins_tif: 平均风速
    :param gust_tif: 阵风风速
    :param cape_tif: 对流有效位能
    :param storm_tif: 雷暴
    :param ice_tif: 覆冰
    '''
    
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    if time_step == 3:
        prec_func = stat_func_prec_3
        rain_func = stat_func_prec_3
        snow_func = stat_func_snow_3
        sleet_func = stat_func_sleet_3
    elif time_step == 24:
        prec_func = stat_func_prec_24
        rain_func = stat_func_prec_24
        snow_func = stat_func_snow_24
        sleet_func = stat_func_sleet_24
    else:
        prec_func = stat_func_prec_24
        rain_func = stat_func_prec_24
        snow_func = stat_func_snow_24
        sleet_func = stat_func_sleet_24
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    stat_res.append(point_proportion_statis(prec_tif, region_shpfile, key_cols=region_keys, varname='prec', prop_func=prec_func))
    stat_res.append(point_proportion_statis(rain_tif, region_shpfile, key_cols=region_keys, varname='rain', prop_func=rain_func))
    stat_res.append(point_proportion_statis(snow_tif, region_shpfile, key_cols=region_keys, varname='snow', prop_func=snow_func))
    stat_res.append(point_proportion_statis(sleet_tif, region_shpfile, key_cols=region_keys, varname='sleet', prop_func=sleet_func))
    stat_res.append(point_statis(sp_tif, region_shpfile, key_cols=region_keys, varname='sp'))
    stat_res.append(point_statis(tavg_tif, region_shpfile, key_cols=region_keys, varname='tavg'))
    stat_res.append(point_statis(tmax_tif, region_shpfile, key_cols=region_keys, varname='tmax'))
    stat_res.append(point_statis(tmin_tif, region_shpfile, key_cols=region_keys, varname='tmin'))
    stat_res.append(point_statis(rh_tif, region_shpfile, key_cols=region_keys, varname='rh'))
    stat_res.append(point_statis(rmin_tif, region_shpfile, key_cols=region_keys, varname='rmin'))
    stat_res.append(point_statis(rmax_tif, region_shpfile, key_cols=region_keys, varname='rmax'))
    stat_res.append(point_proportion_statis(wins_tif, region_shpfile, key_cols=region_keys, varname='wins', prop_func=stat_func_wins))
    stat_res.append(point_proportion_statis(gust_tif, region_shpfile, key_cols=region_keys, varname='gust', prop_func=stat_func_wins))
    stat_res.append(point_statis(cape_tif, region_shpfile, key_cols=region_keys, varname='cape'))
    stat_res.append(point_statis(storm_tif, region_shpfile, key_cols=region_keys, varname='storm'))
    stat_res.append(point_statis(ice_tif, region_shpfile, key_cols=region_keys, varname='ice'))
    
    stat_res = [x for x in stat_res if x is not None]
    
    if len(stat_res) == 0:
        return None
    
    stat_res = [pd.DataFrame(res) for res in stat_res]
    stat_df = copy.deepcopy(stat_res[0])
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_point_fcst_basic(
    time_fb, time_start, time_stop, region_shpfile, region_keys, 
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmin_tif=None, tmax_tif=None, rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None,
    gust_tif=None, cape_tif=None, storm_tif=None, ice_tif=None, 
    **kwargs
):
    '''
    :param time_fb: 发报时间
    :param time_start: 预报开始时间
    :param time_stop: 预报结束时间
    :param region_shpfile: shapefile 路径
    :param region_keys: 需要的矢量列名
    :param prec_tif: 降水量
    :param rain_tif: 降雨量
    :param snow_tif: 降雪量
    :param sleet_tif: 雨夹雪量
    :param sp_tif: 地表气压
    :param tavg_tif: 平均气温
    :param tmax_tif: 最高气温
    :param tmin_tif: 最低气温
    :param rh_tif: 相对湿度
    :param wins_tif: 平均风速
    :param gust_tif: 阵风风速
    :param cape_tif: 对流有效位能
    :param storm_tif: 雷暴
    :param ice_tif: 覆冰
    '''
    
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    tif_kwargs = {key:kwargs[key] for key in kwargs if key.endswith("_tif")}
    for key in tif_kwargs:
        kwargs.pop(key, None)
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    for key in tif_kwargs:
        varname = key[:-4]
        stat_res.append(point_statis(tif_kwargs[key], region_shpfile, key_cols=region_keys, varname=varname))
    
    stat_res = [x for x in stat_res if x is not None]
    stat_res = [pd.DataFrame(res) for res in stat_res]
    if len(stat_res)==0:
        stat_df = pd.DataFrame(columns=region_keys)
    else:
        stat_df = copy.deepcopy(stat_res[0])
    
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    for key in tif_kwargs:
        varname = key[:-4]
        if any([col.startswith(varname) for col in stat_df.columns]):
            continue
        stat_df[f"{varname}"] = np.nan
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val

    # print(stat_df.columns)

    return stat_df


def statis_fubing(
    time_fb, time_start, time_stop, time_step, region_shpfile, region_keys,
    hgt_tif=None, tavg_tif=None, tmin_tif=None, tmax_tif=None, rh_tif=None, rmin_tif=None, rmax_tif=None, wins_tif=None, 
    ice_tif=None, ice_rime_tif=None, ice_glaze_tif=None, ice_mixed_tif=None, **kwargs
):
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{region_shpfile}")
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    stat_res.append(general_statis(hgt_tif, region_shpfile, key_cols=region_keys, varname='hgt'))
    stat_res.append(general_statis(wins_tif, region_shpfile, key_cols=region_keys, varname='wins'))
    stat_res.append(general_statis(tavg_tif, region_shpfile, key_cols=region_keys, varname='tavg'))
    stat_res.append(general_statis(tmax_tif, region_shpfile, key_cols=region_keys, varname='tmax'))
    stat_res.append(general_statis(tmin_tif, region_shpfile, key_cols=region_keys, varname='tmin'))
    stat_res.append(general_statis(rh_tif, region_shpfile, key_cols=region_keys, varname='rh'))
    stat_res.append(general_statis(rmin_tif, region_shpfile, key_cols=region_keys, varname='rmin'))
    stat_res.append(general_statis(rmax_tif, region_shpfile, key_cols=region_keys, varname='rmax'))
    stat_res.append(general_statis(ice_tif, region_shpfile, key_cols=region_keys, varname='ice'))
    stat_res.append(general_statis(ice_rime_tif, region_shpfile, key_cols=region_keys, varname='ice_rime'))
    stat_res.append(general_statis(ice_glaze_tif, region_shpfile, key_cols=region_keys, varname='ice_glaze'))
    stat_res.append(general_statis(ice_mixed_tif, region_shpfile, key_cols=region_keys, varname='ice_mixed'))
    
    stat_res = [x for x in stat_res if x is not None]
    
    if len(stat_res) == 0:
        return None
    
    stat_res = [pd.DataFrame(res) for res in stat_res]
    stat_df = copy.deepcopy(stat_res[0])
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in region_keys) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=region_keys)
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    stat_df['time_step'] = time_step
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df


def statis_fcst_city(
    time_fb, time_start, time_stop, time_step, city_shpfile, dist_shpfile, city_col1, city_col2, dist_col,
    prec_tif=None, rain_tif=None, snow_tif=None, sleet_tif=None, 
    sp_tif=None, tavg_tif=None, tmin_tif=None, tmax_tif=None, rh_tif=None, wins_tif=None,
    gust_tif=None, cape_tif=None, storm_tif=None, ice_tif=None, 
    thunder_tif=None, preclev_tif=None, winslev_tif=None, 
    **kwargs
):
    warnings.filterwarnings('ignore')
    print(f"开始统计 {time_start:%m月%d日%H时}-{time_stop:%m月%d日%H时} 矢量:{city_shpfile},{dist_shpfile}")
    
    stat_res = []
    # [{"region":.., "var_mean":.., "var_max":.., "area":.., }, ...]
    stat_res.append(city_statis(prec_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='prec'))
    stat_res.append(city_statis(rain_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='rain'))
    stat_res.append(city_statis(snow_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='snow'))
    stat_res.append(city_statis(sleet_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='sleet'))
    stat_res.append(city_statis(sp_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='sp'))
    stat_res.append(city_statis(tavg_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='tavg'))
    stat_res.append(city_statis(tmin_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='tmin'))
    stat_res.append(city_statis(tmax_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='tmax'))
    stat_res.append(city_statis(rh_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='rh'))
    stat_res.append(city_statis(wins_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='wins'))
    stat_res.append(city_statis(gust_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='gust'))
    stat_res.append(city_statis(cape_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='cape'))
    stat_res.append(city_statis(storm_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='storm'))
    stat_res.append(city_statis(ice_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='ice'))
    stat_res.append(city_statis(thunder_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='thunder'))
    stat_res.append(city_statis(preclev_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='preclev'))
    stat_res.append(city_statis(winslev_tif, city_shpfile, dist_shpfile, city_col1=city_col1, city_col2=city_col2, dist_col=dist_col, varname='winslev'))
    
    stat_res = [x for x in stat_res if x is not None]
    
    if len(stat_res)==0:
        return None
    
    stat_res = [pd.DataFrame(res) for res in stat_res]
    
    stat_df = stat_res[0]
    for i in range(len(stat_res)):
        if i==0:
            continue
        else:
            stat_df_add = stat_res[i]
            stat_df_add_cols = [col for col in stat_df_add if (col in [city_col1]) or (col not in stat_df.columns)]
            stat_df = pd.merge(stat_df, stat_df_add.loc[:, stat_df_add_cols], how='inner', on=[city_col1])
    
    stat_df['time_fb'] = time_fb
    stat_df['time_start'] = time_start
    stat_df['time_stop'] = time_stop
    
    for key, val in zip(kwargs.keys(), kwargs.values()):
        # print(f"Add: \tstat_df['{key}'] = '{val}'")
        stat_df[key] = val
    
    return stat_df
