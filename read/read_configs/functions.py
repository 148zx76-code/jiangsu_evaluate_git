# -*- encoding: utf-8 -*-
'''
Created on 2024/09/13 09:33:37

@author: BOJUN WANG
'''
import pickle
import copy
import os
import datetime
import pandas as pd
import numpy as np
from wrf import interplevel
from typing import Union, Any, List
from scipy.ndimage import zoom
from metpy.units import units
from metpy.calc import relative_humidity_from_dewpoint, relative_humidity_from_specific_humidity
from metpy.calc import specific_humidity_from_dewpoint
from metpy.calc import wind_speed, wind_direction

def load_model(model_path):
    with open(model_path, "rb") as f:
        model = pickle.load(f)
        return model


def predict_storm_TStamp(dtemp, temp, cape, q500, q700, u500, u850, v500, v850):
    
    # 输入数据准备
    vws = cal_vertical_wind_shear(u500, u850, v500, v850)
    arr_list = [dtemp, temp, cape, q500, q700, vws]
    if not check_arrays(arr_list):
        return None
    
    arr_stack = np.stack(arr_list)
    
    # 模型导入
    clf_model_fp = 'read/storm_model_v2/clf_xgb_lightning_model_3.0_1h.pkl'
    clf_scaler_fp = 'read/storm_model_v2/clf_xgb_lightning_scaler_3.0_1h.pkl'
    
    clf_model = load_model(clf_model_fp)
    clf_scaler = load_model(clf_scaler_fp)
    
    # 模型拟合
    x, y, z = arr_stack.shape
    X = arr_stack.reshape(x, -1).T
    clf_out = clf_model.predict_proba(clf_scaler.transform(X))[:,1]
    pred_out = np.asarray(clf_out).reshape(y, z)
    
    pred_out[pred_out>1] = 1
    pred_out = pred_out * 100
    
    return pred_out


def predict_storm_TStamp_wrf(dtemp, temp, cape, qvapor, u, v, pressure):
    
    q500 = cal_VAR_wrf(pressure, qvapor, 500)
    q700 = cal_VAR_wrf(pressure, qvapor, 700)
    u500 = cal_VAR_wrf(pressure, u, 500)
    u850 = cal_VAR_wrf(pressure, u, 850)
    v500 = cal_VAR_wrf(pressure, v, 500)
    v850 = cal_VAR_wrf(pressure, v, 850)
    
    return predict_storm_TStamp(dtemp, temp, cape, q500, q700, u500, u850, v500, v850)


def predict_storm_TAverage(
    cape_max, cape_mean, q700_mean, dtemp_max, q700_max, dtemp_mean, 
    temp_min, cape_min, temp_max, q500_max, temp_mean, 
):
    # print('predict_storm_TAverage ... ')
    
    # 输入数据准备
    arr_list = [
        cape_max, cape_mean, q700_mean, dtemp_max, q700_max, dtemp_mean, 
        temp_min, cape_min, temp_max, q500_max, temp_mean, 
    ]
    
    if not check_arrays(arr_list):
        return None
    
    arr_stack = np.stack(arr_list)
    
    # 模型导入
    clf_model_fp = 'read/storm_model_v2/xgb_model_fold5_evals100_daliy_sub_4.0.pkl'
    clf_scaler_fp = 'read/storm_model_v2/scaler_xgb_daliy_sub_4.0.pkl'
    
    clf_model = load_model(clf_model_fp)
    clf_scaler = load_model(clf_scaler_fp)
    
    # 模型拟合
    x, y, z = arr_stack.shape
    X = arr_stack.reshape(x, -1).T
    
    clf_out = clf_model.predict_proba(clf_scaler.transform(X))[:,1]
    pred_out = np.asarray(clf_out).reshape(y, z)
    
    pred_out[pred_out>1] = 1
    pred_out = pred_out * 100
    
    return pred_out


def cal_vertical_wind_shear(u500, u850, v500, v850):
    
    # print('cal_vertical_wind_shear ... ')
    
    arr_list = [u500, u850, v500, v850]
    
    if not check_arrays(arr_list):
        return None
    
    vws = np.sqrt((arr_list[0]-arr_list[1])**2+(arr_list[2]-arr_list[3])**2)
    
    return vws


def cal_relative_humidity(q2m, t2m, sp):
    
    # print('cal_relative_humidity ... ')
    
    if not check_arrays([q2m, t2m, sp]):
        return None
    
    if np.nanmin(t2m) > 100:
        t2m = t2m - 273.15
    if np.nanmax(sp) < 5000:
        sp = sp * 100
    if np.nanmin(q2m) > 0.1 and np.nanmax(q2m) > 2:
        q2m = q2m / 1000
    
    # # 计算饱和水蒸气压 e_s（单位为 Pa）
    # e_s = 611.2 * np.exp(17.67 * t2m / (t2m + 243.5))
    # # 计算饱和比湿 q_s
    # q_s = (0.622 * e_s) / (sp - e_s)
    # # 计算相对湿度 RH
    # rh = (q2m / q_s) * 100
    
    rh = relative_humidity_from_specific_humidity(sp*units.Pa, t2m*units.degC, q2m*units('kg/kg')).to('percent')
    rh = np.array(rh)
    
    rh[rh>100] = 100.0
    rh[rh<0] = 0.0
    
    return rh


def cal_relative_humidity_DT(dt2m, t2m):
    
    # print('cal_relative_humidity_DT ... ')
    
    if not check_arrays([dt2m, t2m]):
        return None
    
    if np.nanmin(t2m) > 100:
        t2m = t2m - 273.15
    if np.nanmin(dt2m) > 100:
        dt2m = dt2m - 273.15
    
    # 计算相对湿度 RH
    rh = relative_humidity_from_dewpoint(t2m*units.degC, dt2m*units.degC).to('percent')
    rh = np.array(rh)
    
    rh[rh>100] = 100.0
    rh[rh<0] = 0.0
    
    return rh


def cal_specific_humidity_DT(dt2m, sp):
    
    # print('cal_relative_humidity_DT ... ')
    
    if not check_arrays([dt2m, sp]):
        return None
    
    if np.nanmin(dt2m) > 100:
        dt2m = dt2m - 273.15
    if np.nanmax(sp) < 5000:
        sp = sp * 100
    
    # 计算相对湿度 RH
    sh = specific_humidity_from_dewpoint(sp*units.Pa, dt2m*units.degC).to('kg/kg')
    sh = np.array(sh)
    
    return sh


def cal_wind_speed(u, v):
    
    # print('cal_wind_speed ... ')
    
    if not check_arrays([u, v]):
        return None
    
    # ws = np.sqrt(u**2 + v**2)
    ws = wind_speed(u*units('m/s'), v*units('m/s')).to('m/s')
    ws = np.array(ws)
    
    return ws


def cal_wind_direction(u, v):
    
    # print('cal_wind_direction ... ')
    
    if not check_arrays([u, v]):
        return None
    
    wd = wind_direction(u*units('m/s'), v*units('m/s')).to('degree')
    wd = np.array(wd)
    
    return wd


def cal_wind_level(wspd):
    wlev = np.zeros_like(wspd, dtype=int)
    wlev[(wspd >= 0.3)  & (wspd < 1.6)]   = 1
    wlev[(wspd >= 1.6)  & (wspd < 3.4)]   = 2
    wlev[(wspd >= 3.4)  & (wspd < 5.5)]   = 3
    wlev[(wspd >= 5.5)  & (wspd < 8.0)]   = 4
    wlev[(wspd >= 8.0)  & (wspd < 10.8)]  = 5
    wlev[(wspd >= 10.8) & (wspd < 13.9)]  = 6
    wlev[(wspd >= 13.9) & (wspd < 17.2)]  = 7
    wlev[(wspd >= 17.2) & (wspd < 20.8)]  = 8
    wlev[wspd >= 20.8]                    = 9
    return wlev


def cal_weather_code(cloud, prec, return_code=True):
    """
    0-晴; 1-多云; 2-阴; 3-小雨; 4-中雨; 5-大雨; 6-暴雨; 7-大暴雨; 8-特大暴雨
    """
    if not check_arrays([cloud, prec]):
        return None
    
    weather = np.zeros_like(cloud, dtype=int)
    weather[(prec <= 0.1)  & (cloud > 0.3)]   = 1
    weather[(prec <= 0.1)  & (cloud > 0.7)]   = 2
    weather[(prec > 0.1)   & (prec <= 10.0)]  = 3
    weather[(prec > 10.0)  & (prec <= 25.0)]  = 4
    weather[(prec > 25.0)  & (prec <= 50.0)]  = 5
    weather[(prec > 50.0)  & (prec <= 100.0)] = 6
    weather[(prec > 100.0) & (prec <= 250.0)] = 7
    weather[prec > 250.0]  = 8
    
    if not return_code:
        # 数值 → 中文映射表
        code_to_label = {
            0: "晴",
            1: "多云",
            2: "阴",
            3: "小雨",
            4: "中雨",
            5: "大雨",
            6: "暴雨",
            7: "大暴雨",
            8: "特大暴雨"
        }
        # 用向量化映射替换数字
        vectorized_map = np.vectorize(lambda x: code_to_label.get(x, "晴"))
        weather = vectorized_map(weather)
    
    return weather
    
    

def cal_wind_orientation(u, v):
    
    # print('cal_wind_direction ... ')
    
    if not check_arrays([u, v]):
        return None
    
    wd = cal_wind_direction(u, v)
    wori = (wd // 45) % 8
    
    return wori


def cal_sea_level_pressure(sp, temp, q, topo):
    
    if not check_arrays([sp, temp, q, topo]):
        return None
    
    if np.nanmin(temp) > 100:
        temp = temp - 273.15    # degree_C
    if np.nanmax(sp) < 5000:
        sp = sp * 100           # Pa
    if np.nanmin(q) > 0.1 and np.nanmax(q) > 2:
        q = q / 1000
    
    topo[topo<0.0] = 0.0
    
    g = 9.80665  # 重力加速度 (m/s^2)
    R = 287.05   # 干空气气体常数 (J/(kg·K))
    
    # 计算虚温 (T_v)
    T_v = (temp + 273.15) * (1 + 0.61 * q)
    
    # 计算 SLP
    slp = sp * np.exp((g * topo) / (R * T_v))
    
    return slp


def cal_total_precipitation(*arrs):
    
    # print('cal_total_precipitation ... ')
    
    if not check_arrays(list(arrs)):
        return None
    
    tp = copy.deepcopy(arrs[0])
    
    if len(arrs) >= 1:
        for i in range(1, len(arrs)):
            tp = tp + arrs[i]
    
    return tp


def smooth_extreme_values(data, pstart, ptop, rate=1):
    """
    对 data 进行平滑缩放：
        - 当 data <= pstart 时, 保持原值；
        - 当 data > pstart 时, 使用平滑函数进行缩放, 使得：
            f(pstart) = pstart  且  f'(pstart)=1, 
        并且随着 x 增大, f(x) 平滑地趋近于 ptop
    
    参数:
        data: numpy 数组, 原始数据；
        pstart: 数值, 下边界, 即不缩放部分的截止值；
        ptop: 数值, 上限, 缩放函数渐近的目标值；
        rate: 控制曲线收敛速度的参数, B=1/(ptop-pstart)*rate, 默认为 1, 建议 rate < 1, rate越小, 压缩越强
    
    返回:
        scaled_data: numpy 数组, 经过平滑缩放后的数据
    
    数学上, 函数定义为 (对 x >= pstart 部分) :
        f(x) = ptop - (ptop - pstart) * exp( - B * (x - pstart) )
    在 x = pstart 时有:
        f(pstart) = ptop - (ptop - pstart) * exp(0) = ptop - (ptop-pstart) = pstart,
    且 f'(pstart) = (ptop-pstart)*B, 若 B=1/(ptop-pstart), 则 f'(pstart)=1
    
    """
    # 拷贝数据, 避免直接修改
    scaled = np.copy(data)
    # 对于 data 大于 pstart 的部分进行缩放
    mask = data > pstart
    B = 1 / (ptop - pstart) * rate
    scaled[mask] = ptop - (ptop-pstart)*np.exp(-B*(data[mask]-pstart))
    return scaled


def cal_single_ice_cover_thickness(arr):
    '''
    分别计算三类覆冰的厚度
    
    :param: arr, RJONES/RMAKO/RMAKOW, unit:m
    :return: 覆冰厚度, unit:m
    '''
    
    # print('cal_single_ice_cover_thickness ... ')
    
    if not check_arrays([arr]):
        return None
    
    # # 方法 1
    # # 覆冰厚度 = 原数据 - 1m
    # wl_ge1 = np.where(arr>=1)
    # arr[wl_ge1] = arr[wl_ge1] - 1.0
    
    # 方法 2 [√]
    arr[arr==1] = 0.0
    wl_gt1 = np.where(arr>1)
    arr[wl_gt1] = arr[wl_gt1] - 1.0
    
    # # 方法 3
    # arr = np.where(arr>=1, arr-1, arr)
    
	# 质量控制，假设单类覆冰最大厚度为 0.1m (100mm)
    # arr[arr>0.1] = 0.1
    arr[arr>=0.1] = np.nan
	
    return arr


def cal_ice_cover_thickness(rjones, rmako, rmakow):
    '''
    基于三类覆冰数据, 计算覆冰总厚度
    
    :param: rjones, RJONES/unit:m
    :param: rmako, RMAKO, unit:m
    :param: rmakow, RMAKOW, unit:m
    :return: 覆冰总厚度, unit:m
    '''
    
    # print('cal_ice_cover_thickness ... ')
    
    if not check_arrays([rjones, rmako, rmakow]):
        return None
    
    ice_jones = cal_single_ice_cover_thickness(rjones)
    ice_mako  = cal_single_ice_cover_thickness(rmako)
    ice_makow = cal_single_ice_cover_thickness(rmakow)
    
    ice_tot = np.nansum([ice_jones, ice_mako, ice_makow], axis=0)
    
    #! 极端值平滑处理
    pstart = min(np.nanpercentile(ice_tot, 95), 7.5)
    ptop   = min(np.nanpercentile(ice_tot, 99), 25)
    if np.nanmax(ice_tot) > 10:
        ice_tot = smooth_extreme_values(ice_tot, pstart, ptop)
    
    return ice_tot


def cal_ptype_PType(ptype):
    
    # print('cal_ptype_PType ... ')
    
    if not check_arrays([ptype]):
        return None
    
    # 降雪
    ptype[np.isin(ptype, [3,5,8,12])] = 3
    # 雨夹雪
    ptype[np.isin(ptype, [6,7])] = 2
    # 雨
    ptype[np.isin(ptype, [1])] = 1
    # 无降水
    ptype[np.where(ptype<1)] = np.nan
    
    return ptype


def cal_ptype_T(temp):
    
    # print('cal_ptype_T ... ')
    
    if not check_arrays([temp]):
        return None
    
    if np.nanmin(temp) > 100:
        temp = temp - 273.15
    
    ptype = np.ones_like(temp)
    
    wl_le0 = np.where(temp<=0.0)
    wl_0t4 = np.where((temp>0.0)&(temp<=4.0))
    
    ptype[wl_le0] = 3
    ptype[wl_0t4] = 2
    
    return ptype


def cal_ptype(tp, temp):
    '''
    计算降水类型, 雪-3, 雨夹雪-2, 雨-1
    
    :param: tp, 降水量
    :param: temp, 气温
    :return: snowfall
    '''
    
    # print('cal_ptype ... ')
    
    if not check_arrays([tp, temp]):
        return None
    
    if np.nanmin(temp) > 100:
        temp = temp - 273.15
    
    ptype = np.ones_like(temp) * np.nan
    
    wl_snow = np.where((tp>0)&(temp<0.0))
    wl_sleet = np.where((tp>0)&(temp>=0.0)&(temp<3.0))
    wl_rain = np.where((tp>0)&(temp>=3.0))
    
    ptype[wl_snow]  = 3
    ptype[wl_sleet] = 2
    ptype[wl_rain] = 1
    
    return ptype


def cal_tprec(tp, temp):
    '''
    计算降水时段的气温
    
    :param: tp, 降水量
    :param: temp, 气温
    :return: snowfall
    '''
    
    # print('cal_tprec ... ')
    
    if not check_arrays([tp, temp]):
        return None
    
    if np.nanmin(temp) > 100:
        temp = temp - 273.15
    
    tprec = copy.deepcopy(temp)
    
    wl_p0 = np.where(~(tp>0.0))
    tprec[wl_p0] = np.nan
    
    return tprec


def cal_rainfall(tp, temp):
    '''
    计算降雨量, 气温条件 > 3度
    
    :param: tp, 降水量
    :param: temp, 气温
    :return: rainfall
    '''
    
    # print('cal_rainfall ... ')
    
    if not check_arrays([tp, temp]):
        return None
    
    if np.nanmin(temp) > 100:
        temp = temp - 273.15
    
    rf = np.zeros_like(tp)
    
    wl_le0 = np.where(temp>=3.0)
    rf[wl_le0] = tp[wl_le0]
    
    return rf


def cal_snowfall(tp, temp):
    '''
    计算降雪量 (包括雪、雨夹雪), 条件: temp<4
    
    :param: tp, 降水量
    :param: temp, 气温
    :return: snowfall
    '''
    
    # print('cal_snowfall ... ')
    
    if not check_arrays([tp, temp]):
        return None
    
    if np.nanmin(temp) > 100:
        temp = temp - 273.15
    
    sf = np.zeros_like(tp)
    
    wl_le0 = np.where(temp<3.0)
    sf[wl_le0] = tp[wl_le0]
    
    return sf


def cal_snow(tp, temp):
    '''
    计算降雪量 (只包括雪), 条件: temp<0
    
    :param: tp, 降水量
    :param: temp, 气温
    :return: snow
    '''
    
    # print('cal_snow ... ')
    
    if not check_arrays([tp, temp]):
        return None
    
    if np.nanmin(temp) > 100:
        temp = temp - 273.15
    
    snow = np.zeros_like(tp)
    
    wl_le0 = np.where(temp<0.0)
    # wl_le0 = np.where(temp<=-2.5)
    snow[wl_le0] = tp[wl_le0]
    
    return snow


def cal_sleet(tp, temp):
    '''
    计算雨夹雪量, 条件: 0<temp<4
    
    :param: tp, 降水量
    :param: temp, 气温
    :return: snow
    '''
    
    # print('cal_sleet ... ')
    
    if not check_arrays([tp, temp]):
        return None
    
    if np.nanmin(temp) > 100:
        temp = temp - 273.15
    
    sleet = np.zeros_like(tp)
    
    wl_le0 = np.where((temp>=0.0)&(temp<3.0))
    sleet[wl_le0] = tp[wl_le0]
    
    return sleet

# def interp_to_level(z, pressure, target_pressure:int):
#     """
#     临近插值将位势高度 z 按气压插值到 target_pressure
    
#     :param z: 位势高度 (3D 数组: lat, lon, level)
#     :param pressure: 气压 (3D 数组: lat, lon, level)
#     :param target_pressure: 目标气压 (标量)
#     :return: 插值后的位势高度 (2D 数组: lat, lon)
#     """
#     # 确保输入的形状为 (level, lat, lon)
#     z = z.transpose(2, 0, 1)
#     pressure = pressure.transpose(2, 0, 1)
    
#     # 找到最接近目标气压的层索引
#     closest_levels = np.abs(pressure - target_pressure).argmin(axis=0)  # shape: (lat, lon)

#     # 提取对应层的位势高度
#     lat, lon = closest_levels.shape
#     z_interp = np.zeros((lat, lon))

#     for i in range(lat):
#         for j in range(lon):
#             z_interp[i, j] = z[closest_levels[i, j], i, j]

#     return z_interp



def interp_to_level(data, pressure, target_pressure: int):
    """
    将位势高度 z 按气压插值到 target_pressure

    :param z: 位势高度 (3D 数组: lat, lon, level)
    :param pressure: 气压 (3D 数组: lat, lon, level)
    :param target_pressure: 目标气压 (标量)
    :return: 插值后的位势高度 (2D 数组: lat, lon)
    """
    # 确保输入的形状为 (level, lat, lon)
    data = data.transpose(2, 0, 1)  # shape: (level, lat, lon)
    pressure = pressure.transpose(2, 0, 1)  # shape: (level, lat, lon)

    data_interp = interplevel(data, pressure, target_pressure).values.squeeze()

    return data_interp


def cal_VAR_wrf(pressure, variable, target_pressure):
    '''
    T 等
    '''
    if not check_arrays([pressure]):
        return None
    
    if not check_arrays([variable]):
        return None
    
    py, px, pz = pressure.shape
    vy, vx, vz = variable.shape
    
    # print(px, px, pz)
    
    if vy-py == 1:
        variable = np.nansum([variable[1:, :, :], variable[:-1, :, :]], axis=0) * 0.5
    
    if vx-px == 1:
        variable = np.nansum([variable[:, 1:, :], variable[:, :-1, :]], axis=0) * 0.5
    
    if vz-pz == 1:
        variable = np.nansum([variable[:, :, 1:], variable[:, :, :-1]], axis=0) * 0.5
    
    if pressure.shape != variable.shape:
        
        print(f"[ERROR] 所读变量 {variable.shape} 与气压变量 {pressure.shape} 的 shape 不匹配")
        
        return None
    
    target = interp_to_level(variable, pressure, target_pressure)

    return target


def cal_GPH_wrf(pressure, ph, phb, target_pressure):
    
    if not check_arrays([ph, phb]):
        return None
    
    gph = np.nansum([ph, phb], axis=0) / 9.81
    target_GPH = cal_VAR_wrf(pressure, gph, target_pressure)

    return target_GPH


def cal_H200_wrf(pressure, ph, phb):
    return cal_GPH_wrf(pressure, ph, phb, 200)

def cal_H500_wrf(pressure, ph, phb):
    return cal_GPH_wrf(pressure, ph, phb, 500)

def cal_H700_wrf(pressure, ph, phb):
    return cal_GPH_wrf(pressure, ph, phb, 700)

def cal_H850_wrf(pressure, ph, phb):
    return cal_GPH_wrf(pressure, ph, phb, 850)

def cal_H925_wrf(pressure, ph, phb):
    return cal_GPH_wrf(pressure, ph, phb, 925)

def cal_VAR500_wrf(pressure, variable):
    return cal_VAR_wrf(pressure, variable, 500)

def cal_VAR700_wrf(pressure, variable):
    return cal_VAR_wrf(pressure, variable, 700)

def cal_VAR850_wrf(pressure, variable):
    return cal_VAR_wrf(pressure, variable, 850)

def cal_VAR925_wrf(pressure, variable):
    return cal_VAR_wrf(pressure, variable, 925)


def check_list(arr):
    if arr is None:
        return False
    if not isinstance(arr, list):
        return False
    if len(arr) == 0:
        return False
	
    return True


def check_arrays(arr_list: List[np.ndarray]):
    
    if check_list(arr_list) == False:
        return False
    
    # 初始化第一个数组的形状
    shape = (None, None)
    
    for i, arr in enumerate(arr_list):
        if arr is None:
            return False
        if not isinstance(arr, np.ndarray):
            return False
        
        if i == 0:
            shape = arr.shape
        
        # 如果形状不一致，输出警告并进行调整
        if i > 0 and shape != arr.shape:
            print(f"[WARNING] Shapes of arrays[{i}] Mismatch!!!")
            try:
                row_scale = shape[0] / arr.shape[0]
                col_scale = shape[1] / arr.shape[1]
                arr_list[i] = zoom(arr, (row_scale, col_scale))
            except Exception as e:
                print(f'[ERROR] Fail to Resample: {e}')
                return False
    
    return True

def convert_unit(data, unit_raw):
    
    if unit_raw == 'Pa':
        unit_new = 'hPa'
        data_new = data / 100
    elif unit_raw == 'K':
        unit_new = 'degree_C'
        data_new = data - 273.15
    elif unit_raw == 'm':
        unit_new = 'mm'
        data_new = data * 1000
    elif unit_raw == 'kg m-2':
        unit_new = 'mm'
        data_new = data
    elif unit_raw == 'kg m-2 s-1':
        unit_new = 'mm h-1'
        data_new = data * 3600
    elif unit_raw == 'kg kg-1':
        unit_new = 'g kg-1'
        data_new = data * 1000
    else:
        return data, unit_raw
        
    return data_new, unit_new


def icing_forecast_correction_single(snow_ice, hoarfrost, rain_ice, lower_limit=0, upper_limit=1000):
    """
    对雪凇、雾凇和雨凇进行数值检测。
    :param snow_ice: 雪凇 np.ndarray
    :param hoarfrost: 雾凇 np.ndarray
    :param rain_ice: 雨凇 np.ndarray
    :param lower_limit: 值下限，默认为0
    :param upper_limit: 值上限，默认为1000
    :return: 检测后的三个变量
    """
    snow_ice = np.clip(snow_ice, lower_limit, upper_limit)
    hoarfrost = np.clip(hoarfrost, lower_limit, upper_limit)
    rain_ice = np.clip(rain_ice, lower_limit, upper_limit)
    return snow_ice, hoarfrost, rain_ice


def icing_forecast_correction(snow_ice, hoarfrost, rain_ice, temp, humidity, wind_speed,
                               temp_threshold=0, humidity_threshold=30, wind_threshold=30,
                               lower_limit=0, upper_limit=1000):
    """
    计算并订正覆冰预报，进行数值检测、气象条件质控等。
    :param snow_ice: 雪凇 np.ndarray
    :param hoarfrost: 雾凇 np.ndarray
    :param rain_ice: 雨凇 np.ndarray
    :param temp: 气温 np.ndarray
    :param humidity: 湿度 np.ndarray
    :param wind_speed: 风速 np.ndarray
    :param temp_threshold: 气温阈值，默认0°C
    :param humidity_threshold: 湿度阈值，默认30%
    :param wind_threshold: 风速阈值，默认30 m/s
    :param lower_limit: 数值下限，默认0
    :param upper_limit: 数值上限，默认1000
    :return: 订正后的覆冰 np.ndarray
    """
    # 1. 数值检测：确保各项输入数据在合理范围内
    snow_ice, hoarfrost, rain_ice = icing_forecast_correction_single(snow_ice, hoarfrost, rain_ice, lower_limit, upper_limit)

    # 2. 计算总覆冰
    total_icing = snow_ice + hoarfrost + rain_ice

    # 3. 数据质控：根据气温、湿度、风速进行修正

    # 3.1 气温检查：温度大于0时，雪凇、雾凇和雨凇不可能形成
    total_icing[temp > temp_threshold] = 0  # 覆冰为0

    # 3.2 湿度检查：湿度低于阈值时，不形成覆冰
    total_icing[humidity < humidity_threshold] = 0

    # 3.3 风速检查：风速过高时，不形成覆冰
    total_icing[wind_speed > wind_threshold] = 0

    # 4. 覆冰范围限制
    total_icing = np.clip(total_icing, lower_limit, upper_limit)

    return total_icing

