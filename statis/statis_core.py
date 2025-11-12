# -*- encoding: utf-8 -*-
'''
Created on 2024/09/11 13:53:51

@author: BOJUN WANG
'''
#%%
import pandas as pd
import numpy as np
import geopandas as gpd
from osgeo import gdal, ogr
from rasterstats import zonal_stats
from rasterio.mask import mask
import shapely
from shapely.geometry import Point, MultiPoint, Polygon, LineString, MultiLineString
from typing import Union

from .statis_base import *
from .src import Convert_Coor, Convert_Coor_with_SHP


def world_to_pixel(geotrans, lon, lat):
    '''将经纬度转换为栅格的像素坐标'''
    px = int((lon - geotrans[0]) / geotrans[1])
    py = int((lat - geotrans[3]) / geotrans[5])
    return px, py


def get_valid_point(geometry: Union[Point, MultiPoint, LineString, MultiLineString, Polygon]):
    """从几何对象中获取有效的点"""
    if geometry.is_empty:
        return Point()
    
    # 处理Point类型
    if geometry.geom_type == "Point":
        return geometry
    
    # 处理其他几何类型
    try:
        rep_point = geometry.representative_point()
        if not rep_point.is_empty:
            return rep_point
        centroid = geometry.centroid
        if not centroid.is_empty:
            return centroid
    except:
        pass
    
    try:
        bounds = geometry.bounds
        if bounds:
            return Point((bounds[0] + bounds[2])/2, (bounds[1] + bounds[3])/2)
    except:
        pass
    
    return Point()


def point_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str):
    '''
    统计对象: 对应点的值
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 常规统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    
    try:
        # 读取栅格数据
        dataset = gdal.Open(tar_tif)
        band = dataset.GetRasterBand(1)
        
        # 获取投影信息
        geotrans = dataset.GetGeoTransform()
        # projection = dataset.GetProjection()
        
        # 读取矢量数据
        gdf = gpd.read_file(tar_shp)
        
        # 结果列表
        statis_list = []
        
        for _, row in gdf.iterrows():
            
            row: gpd.GeoSeries
            # point = Point(row['geometry'].x, row['geometry'].y)
            point = get_valid_point(row.geometry)
            if point.is_empty:
                print(f"WARNING - 获取 Point 失败: \n", row)
                continue
            
            # 获取点在栅格中的行列号
            px, py = world_to_pixel(geotrans, point.x, point.y)
            
            # 读取该点的栅格值
            try:
                # value = band.ReadAsArray(px, py, 1, 1)[0][0]
                value = np.nanmean(band.ReadAsArray(px, py, 1, 1))
            except Exception as e:
                print(f"[ERROR] 无法读取栅格值：{e}")
                value = None
            
            # 如果有值，收集信息
            item_stats = dict()
            for col in key_cols:
                item_stats[col] = row.get(col, None)
            
            item_stats[f'{varname}_value'] = value
            statis_list.append(item_stats)
        
        return statis_list
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py general_statis`: ", e)
        return None


def point_proportion_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str, prop_func):
    '''
    统计对象: 对应点的值
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 常规统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    
    try:
        # 读取栅格数据
        dataset = gdal.Open(tar_tif)
        band = dataset.GetRasterBand(1)
        
        # 获取投影信息
        geotrans = dataset.GetGeoTransform()
        # projection = dataset.GetProjection()
        
        # 读取矢量数据
        gdf = gpd.read_file(tar_shp)
        
        # 结果列表
        statis_list = []
        
        for _, row in gdf.iterrows():
            point = Point(row['geometry'].x, row['geometry'].y)
            # 获取点在栅格中的行列号
            px, py = world_to_pixel(geotrans, point.x, point.y)
            
            # 读取该点的栅格值
            try:
                # value = band.ReadAsArray(px, py, 1, 1)[0][0]
                value = np.nanmean(band.ReadAsArray(px, py, 1, 1))
            except Exception as e:
                print(f"[ERROR] 无法读取栅格值：{e}")
                value = None
            
            # 如果有值，收集信息
            item_stats = dict()
            for col in key_cols:
                item_stats[col] = row.get(col, None)
            
            item_stats[f'{varname}_value'] = value
            
            levels_count = prop_func(np.array([value]))
            for i in range(len(levels_count)):
                item_stats[f'{varname}_level_{i}'] = levels_count[i]
            
            statis_list.append(item_stats)
        
        return statis_list
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py general_statis`: ", e)
        return None


def general_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str):
    '''
    统计对象: 平均值、最大值和最小值
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 常规统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        dataset: gdal.Dataset = gdal.Open(tar_tif)
        geotrans = dataset.GetGeoTransform()
        res_x = abs(geotrans[1])
        res_y = abs(geotrans[5])
        pixel_area = res_x * res_y / (1000 * 1000)
        result_statis = zonal_stats(tar_shp, tar_tif, stats='ALL', geojson_out=True, all_touched=True)
        result_statis = zonal_stats(tar_shp, tar_tif, geojson_out=True, all_touched=True)
        
        statis_list = []
        for st in result_statis:
            item_stats = dict()
            propert = st['properties']
            sum_count = propert['count']
            if sum_count==0: sum_count+=1
            
            # 收集全部信息
            for col in key_cols:
                item_stats[col] = propert.get(col, None)
            
            item_stats[f'{varname}_mean'] = propert.get('mean', np.nan)
            item_stats[f'{varname}_max'] = propert.get('max', np.nan)
            item_stats[f'{varname}_min'] = propert.get('min', np.nan)
            item_stats['area'] = sum_count * pixel_area
            statis_list.append(item_stats)
        return statis_list
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py general_statis`: ", e)
        return None
    
    finally: del dataset


def proportion_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str, prop_func):
    '''
    统计对象: 平均值、最大值和各量级占比
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 占比统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        dataset: gdal.Dataset = gdal.Open(tar_tif)
        geotrans = dataset.GetGeoTransform()
        res_x = abs(geotrans[1])
        res_y = abs(geotrans[5])
        pixel_area = res_x * res_y / (1000 * 1000)
        result_statis = zonal_stats(tar_shp, tar_tif, add_stats={'levels_count': prop_func}, geojson_out=True, all_touched=True)
        
        statis_list = []
        for st in result_statis:
            item_stats = dict()
            propert = st['properties']
            levels_count = propert['levels_count']
            sum_count = propert['count']
            if sum_count==0: sum_count+=1
            
            # 收集全部信息
            for col in key_cols:
                try:
                    item_stats[col] = propert[col]
                except Exception as e:
                    item_stats[col] = None
                    print(f"[ERROR]: {e}")
            
            item_stats[f'{varname}_mean'] = propert['mean']
            item_stats[f'{varname}_max'] = propert['max']
            item_stats[f'{varname}_min'] = propert['min']
            for i in range(len(levels_count)):
                item_stats[f'{varname}_level_{i}'] = levels_count[i] / sum_count  # leveli 占比
            item_stats['area'] = sum_count * pixel_area
            statis_list.append(item_stats)
        return statis_list
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py prop_statis`: ", e)
        return None
    
    finally: del dataset


def extreme_events_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str='epe', extr_func=stat_func_epe):
    '''
    统计对象: 极端事件发生频率的最大值、"区域值"
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 极端事件统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        # dataset: gdal.Dataset = gdal.Open(tar_tif)
        # geotrans = dataset.GetGeoTransform()
        # res_x = abs(geotrans[1])
        # res_y = abs(geotrans[5])
        # pixel_area = res_x * res_y / (1000 * 1000)
        result_statis = zonal_stats(tar_shp, tar_tif, add_stats={'extr_freq': extr_func}, geojson_out=True, all_touched=True)
        statis_list = []
        for st in result_statis:
            item_stats = dict()
            propert = st['properties']
            # sum_count = propert['count']
            # if sum_count==0: sum_count+=1
            # 收集全部信息
            for col in key_cols:
                try:
                    item_stats[col] = propert[col]
                except Exception as e:
                    item_stats[col] = None
                    print(f"[ERROR]: {e}")
            item_stats[f'{varname}_max'] = propert['max']               # 极端事件频率的最大值
            item_stats[f'{varname}_freq'] = propert['extr_freq']         # 极端事件频率的代表值
            # item_stats['area'] = sum_count * pixel_area
            statis_list.append(item_stats)
        return statis_list
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py extr_statis`: ", e)
        return None
    
    # finally: del dataset


def wind_orientation_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str='wori', wori_func=stat_func_wori):
    '''
    统计对象: 盛行的风向
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 盛行风向统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        # dataset: gdal.Dataset = gdal.Open(tar_tif)
        # geotrans = dataset.GetGeoTransform()
        # res_x = abs(geotrans[1])
        # res_y = abs(geotrans[5])
        # pixel_area = res_x * res_y / (1000 * 1000)
        result_statis = zonal_stats(tar_shp, tar_tif, add_stats={'most_mode': wori_func}, geojson_out=True, all_touched=True)
        statis_list = []
        for st in result_statis:
            item_stats = dict()
            propert = st['properties']
            # sum_count = propert['count']
            # if sum_count==0: sum_count+=1
            # 收集全部信息
            for col in key_cols:
                try:
                    item_stats[col] = propert[col]
                except Exception as e:
                    item_stats[col] = None
                    print(f"[ERROR]: {e}")
            item_stats[f'{varname}_most'] = propert['most_mode']
            # item_stats['area'] = sum_count * pixel_area
            statis_list.append(item_stats)
        return statis_list
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py wind_orientation_statis`: ", e)
        return None
    
    # finally: del dataset


def cape_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str='cape', cape_func=stat_func_cape):
    '''
    统计对象: 平均值、最大值、"强/弱" 的占比
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 强弱对流占比统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        dataset: gdal.Dataset = gdal.Open(tar_tif)
        geotrans = dataset.GetGeoTransform()
        res_x = abs(geotrans[1])
        res_y = abs(geotrans[5])
        pixel_area = res_x * res_y / (1000 * 1000)
        result_statis = zonal_stats(tar_shp, tar_tif, add_stats={'levels_count': cape_func}, geojson_out=True, all_touched=True)
        
        statis_list = []
        for st in result_statis:
            item_stats = dict()
            propert = st['properties']
            levels_count = propert['levels_count']
            sum_count = propert['count']
            if sum_count==0: sum_count+=1
            
            # 收集全部信息
            for col in key_cols:
                try:
                    item_stats[col] = propert[col]
                except Exception as e:
                    item_stats[col] = None
                    print(f"[ERROR]: {e}")
            item_stats[f'{varname}_mean'] = propert['mean']
            item_stats[f'{varname}_max'] = propert['max']
            item_stats[f'{varname}_low'] = levels_count[0] / sum_count  # 弱 占比
            item_stats[f'{varname}_high'] = levels_count[1] / sum_count  # 强 占比
            item_stats['area'] = sum_count * pixel_area
            statis_list.append(item_stats)
        return statis_list
    
    except Exception as e:
        print("Error occured in `statis_core.py cape_statis`: ", e)
        return None
    
    finally: del dataset


def storm_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str='storm', storm_func=stat_func_storm):
    '''
    统计对象: 平均值、最大值、"强/中/弱" 的占比
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 风暴占比统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        dataset: gdal.Dataset = gdal.Open(tar_tif)
        geotrans = dataset.GetGeoTransform()
        res_x = abs(geotrans[1])
        res_y = abs(geotrans[5])
        pixel_area = res_x * res_y / (1000 * 1000)
        result_statis = zonal_stats(tar_shp, tar_tif, add_stats={'levels_count': storm_func}, geojson_out=True, all_touched=True)
        
        statis_list = []
        for st in result_statis:
            item_stats = dict()
            propert = st['properties']
            levels_count = propert['levels_count']
            sum_count = propert['count']
            if sum_count==0: sum_count+=1
            
            # 收集全部信息
            for col in key_cols:
                try:
                    item_stats[col] = propert[col]
                except Exception as e:
                    item_stats[col] = None
                    print(f"[ERROR]: {e}")
            item_stats[f'{varname}_mean'] = propert['mean']
            item_stats[f'{varname}_max'] = propert['max']
            item_stats[f'{varname}_low'] = levels_count[0] / sum_count      # 弱 占比
            item_stats[f'{varname}_mid'] = levels_count[1] / sum_count      # 中 占比
            item_stats[f'{varname}_high'] = levels_count[2] / sum_count     # 强 占比
            item_stats['area'] = sum_count * pixel_area
            statis_list.append(item_stats)
        return statis_list
    
    except Exception as e:
        print("Error occured in `statis_core.py storm_statis`: ", e)
        return None
    
    finally: del dataset


def ice_cover_statis(tiffsrc, shpsrc, key_cols:list[str], varname:str='ice', level_bins=[0.1, 10, 20], ice_func=stat_func_ice):
    '''
    统计对象: 平均值、最大值、最大值对应的风险等级、各量级占比
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 覆冰统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        dataset: gdal.Dataset = gdal.Open(tar_tif)
        geotrans = dataset.GetGeoTransform()
        res_x = abs(geotrans[1])
        res_y = abs(geotrans[5])
        pixel_area = res_x * res_y / (1000 * 1000)
        result_statis = zonal_stats(tar_shp, tar_tif, add_stats={'levels_count': ice_func}, geojson_out=True, all_touched=True)
        
        statis_list = []
        for st in result_statis:
            item_stats = dict()
            propert = st['properties']
            levels_count = propert['levels_count']
            sum_count = propert['count']
            if sum_count==0: sum_count+=1
            
            # 收集全部信息
            for col in key_cols:
                try:
                    item_stats[col] = propert[col]
                except Exception as e:
                    item_stats[col] = None
                    print(f"[ERROR]: {e}")
            
            item_stats[f'{varname}_mean'] = propert['mean']
            item_stats[f'{varname}_max']  = propert['max']
            item_stats[f'{varname}_min']  = propert['min']
            
            # item_stats[f'{varname}_max_level']  = np.digitize(propert['max'], level_bins)        # 1:0.1~10; 2:10~20; 3:>20
            if not check_value(propert['max']):
                item_stats[f'{varname}_max_level'] = 0
            else:
                item_stats[f'{varname}_max_level']  = np.digitize(propert['max'], level_bins)
            
            for i in range(len(levels_count)):
                item_stats[f'{varname}_level_{i}'] = levels_count[i] / sum_count  # leveli 占比
            item_stats['area'] = sum_count * pixel_area
            statis_list.append(item_stats)
        return statis_list
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py ice_cover_statis`: ", e)
        return None
    
    finally: del dataset


def ice_risk_statis(tiffsrc, shpsrc, key_cols:list[str], ice_col:str, varname:str='ice', level_bins=[0.01, 0.3, 0.5, 0.7, 1.0], ice_func=stat_func_ice):
    '''
    统计对象: 平均值、最大值、最大值对应的风险等级、各量级占比
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 覆冰统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        # dataset: gdal.Dataset = gdal.Open(tar_tif)
        # geotrans = dataset.GetGeoTransform()
        # res_x = abs(geotrans[1])
        # res_y = abs(geotrans[5])
        # pixel_area = res_x * res_y / (1000 * 1000)
        result_statis = zonal_stats(tar_shp, tar_tif, add_stats={'levels_count': ice_func}, geojson_out=True, all_touched=True)
        
        statis_list = []
        for st in result_statis:
            item_stats = dict()
            propert = st['properties']
            levels_count = propert['levels_count']
            sum_count = propert['count']
            if sum_count==0: sum_count+=1
            
            # 收集全部信息
            for col in key_cols:
                item_stats[col] = propert.get(col, None)
            
            value_design = propert.get(ice_col, None)
            value_mean = propert['mean']
            value_min = propert['min']
            value_max = propert['max']
            
            # 比值计算
            if not check_value(value_design):
                prop_mean = None
                prop_min = None
                prop_max = None
            else:
                prop_mean = value_mean / value_design
                prop_min = value_min / value_design
                prop_max = value_max / value_design
            
            # 风险等级计算
            if not check_value(prop_max):
                risk_max = None
            else:
                risk_max = np.digitize(prop_max, level_bins)  # 1:0.01~0.3; 2:0.3~0.5; 3:0.5~0.7; 4:>0.7
            
            # 统计结果保存
            item_stats[f'{varname}_mean'] = value_mean
            item_stats[f'{varname}_max'] = value_max
            item_stats[f'{varname}_min'] = value_min
            item_stats[f'{varname}_prop_mean'] = prop_mean
            item_stats[f'{varname}_prop_min'] = prop_min
            item_stats[f'{varname}_prop_max'] = prop_max
            item_stats[f'{varname}_risk'] = risk_max
            
            # for i in range(len(levels_count)):
            #     item_stats[f'{varname}_level_{i}'] = levels_count[i] / sum_count  # leveli 占比
            # item_stats['area'] = sum_count * pixel_area
            
            statis_list.append(item_stats)
        return statis_list

    except Exception as e:
        print("[ERROR] Error occurred in `statis_core.py ice_risk_statis`: ", e)
        return None
    
    # finally: del dataset


def ice_risk_point_statis(tiffsrc, shpsrc, key_cols:list[str], ice_col:str, varname:str='ice', level_bins=[0.01, 0.3, 0.5, 0.7, 1.0], ice_func=stat_func_ice):
    '''
    统计对象: 平均值、最大值、最大值对应的风险等级、各量级占比
    '''
    
    if tiffsrc is None:
        # print(f'[WARNING] 覆冰统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_shp = f'/vsimem/{varname}_shp.shp'
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shpsrc, tar_shp)
    try:
        # 读取栅格数据
        dataset = gdal.Open(tar_tif)
        band = dataset.GetRasterBand(1)
        
        # 获取投影信息
        geotrans = dataset.GetGeoTransform()
        # projection = dataset.GetProjection()
        
        # 读取矢量数据
        gdf = gpd.read_file(tar_shp)
        
        # 结果列表
        statis_list = []
        
        for _, row in gdf.iterrows():
            point = Point(row['geometry'].x, row['geometry'].y)
            # 获取点在栅格中的行列号
            px, py = world_to_pixel(geotrans, point.x, point.y)
            
            # 读取该点的栅格值
            try:
                # value = band.ReadAsArray(px, py, 1, 1)[0][0]
                value = np.nanmean(band.ReadAsArray(px, py, 1, 1))
            except Exception as e:
                print(f"[ERROR] 无法读取栅格值：{e}")
                value = None
            
            ice_design = row.get(ice_col, None)
            if (value is None) or (ice_design is None):
                prop_value = None
                risk_value = None
            else:
                prop_value = value / ice_design
                
                if not check_value(prop_value):
                    prop_value = None
                    risk_value = None
                
                else:
                    risk_value = np.digitize(prop_value, level_bins)  # 1:0.01~0.3; 2:0.3~0.5; 3:0.5~0.7; 4:>0.7
            
            item_stats = dict()
            for col in key_cols:
                item_stats[col] = row.get(col, None)
            
            item_stats[f'{varname}_value'] = value
            item_stats[f'{varname}_prop_value'] = prop_value
            item_stats[f'{varname}_risk'] = risk_value
            statis_list.append(item_stats)
        
        return statis_list
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py ice_risk_point_statis`: ", e)
        return None
    
    
def city_statis(tiffsrc, shp_city, shp_dist, city_col1='NAME', city_col2='CITY_NAME', dist_col='NAME', varname:str=''):
    
    if tiffsrc is None:
        # print(f'[WARNING] 覆冰统计中, {varname} 数据不存在')
        return None
    
    tar_tif = f'/vsimem/{varname}_tiff.tif'
    tar_city = f'/vsimem/{varname}_city.shp'
    tar_dist = f'/vsimem/{varname}_dist.shp'
    
    Convert_Coor(tiffsrc, tar_tif)
    Convert_Coor_with_SHP(shp_city, tar_city)
    Convert_Coor_with_SHP(shp_dist, tar_dist)
    
    try:
        city_result = zonal_stats(tar_city, tar_tif, geojson_out=True, all_touched=True) #统计地级市
        dist_result = zonal_stats(tar_dist, tar_tif, geojson_out=True, all_touched=True) #统计区县
        
        city_statis=[]
        for city_st in city_result:
            city_prop = city_st['properties']
            city_item = dict()
            city_item[city_col1]  = city_prop[city_col1]
            city_item[f'{varname}_mean']  = city_prop['mean']
            
            dist_st_list=[]
            for dist_st in dist_result:
                dist_prop = dist_st['properties']
                dist_item = dict()
                dist_item[city_col2] = dist_prop[city_col2]
                dist_item[dist_col]  = dist_prop[dist_col]
                dist_item['mean']    = dist_prop['mean']
                dist_st_list.append(dist_item)
            
            # filter item
            dist_st_filter = [dist_item for dist_item in dist_st_list if dist_item[city_col2] == city_item[city_col1]]
            if dist_st_filter:  # 确保 dist_st_filter 非空
                # 先过滤掉 mean 为 None 的项
                dist_st_filter = [dist_item for dist_item in dist_st_filter if dist_item['mean'] is not None]
                
                if dist_st_filter:  # 确保过滤后的 dist_st_filter 非空
                    dist_item_max = max(dist_st_filter, key=lambda x: x['mean'])
                    dist_item_min = min(dist_st_filter, key=lambda x: x['mean'])
                    city_item[f'{varname}_max_region'] = dist_item_max[dist_col]
                    city_item[f'{varname}_max'] = dist_item_max['mean']
                    city_item[f'{varname}_min_region'] = dist_item_min[dist_col]
                    city_item[f'{varname}_min'] = dist_item_min['mean']
                else:
                    city_item[f'{varname}_max_region'] = None
                    city_item[f'{varname}_max'] = None
                    city_item[f'{varname}_min_region'] = None
                    city_item[f'{varname}_min'] = None
            else:
                city_item[f'{varname}_max_region'] = None
                city_item[f'{varname}_max'] = None
                city_item[f'{varname}_min_region'] = None
                city_item[f'{varname}_min'] = None
            
            city_statis.append(city_item)
        
        return city_statis
    
    except Exception as e:
        print("[ERROR] Error occured in `statis_core.py city_statis`: ", e)
        return None
    