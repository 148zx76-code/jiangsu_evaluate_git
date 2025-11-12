# -*- encoding: utf-8 -*-
'''
Created on 2024/11/15 18:47:04

@author: BOJUN WANG
'''
#%%
import datetime
from typing import Union
import numpy as np
import cmaps
import os
import pandas as pd
import matplotlib as mpl
import cartopy.crs as ccrs

from configs import output_prefix, get_outpath

hatches = ['//']
hatch_colors = 'k'
hatch_colors_vapor = '#31CA38'
hatch_linewidth = 1.0

# 色带: 英文 -> 中文
cbar_labels = dict(
    prec    = '降水量/$mm$',
    rain    = '降雨量/$mm$',
    snow    = '降雪量/$mm$',
    sleet   = '降水量(雨夹雪)/$mm$',
    temp    = '气温/$^oC$',
    tavg    = '平均气温/$^oC$',
    tmax    = '最高气温/$^oC$',
    tmin    = '最低气温/$^oC$',
    wins    = '风速/$m/s$',
    rh      = '相对湿度/$\%$',
    ice     = '覆冰厚度/$mm$',
    hgt     = '海拔高度/$m$',
    sp      = '气压/$hPa$',
    gph     = '位势高度/$gpm$',
    # cape    = '对流有效位能/$J/kg$',
    # capes   = '对流有效位能/$J/kg$',
    cape    = '',
    capes   = '',
    storm   = '风险等级', 
    ffcdi   = '森林火险等级',
    ssrd = '辐照度/$W/m^2$',
    acc_ssrd = '辐照量/$kWh$',
    tcc = '云量/%'
)
cbar_labels['pre']  = cbar_labels['prec']
cbar_labels['tp']   = cbar_labels['prec']
cbar_labels['t2m']  = cbar_labels['temp']
cbar_labels['tmp']  = cbar_labels['temp']
cbar_labels['r2m']   = cbar_labels['rh']
cbar_labels['wspd']   = cbar_labels['wins']
cbar_labels['gust']   = cbar_labels['wins']
cbar_labels['gust3']   = cbar_labels['wins']
cbar_labels['gust6']   = cbar_labels['wins']
cbar_labels['ice_rime']   = cbar_labels['ice']
cbar_labels['ice_glaze']   = cbar_labels['ice']
cbar_labels['ice_mixed']   = cbar_labels['ice']
cbar_labels['h850']   = cbar_labels['gph']
cbar_labels['h700']   = cbar_labels['gph']
cbar_labels['h500']   = cbar_labels['gph']
cbar_labels['h200']   = cbar_labels['gph']


# 标题: 英文 -> 中文
title_mapping = dict(
    prec    = '降水量',
    temp    = '气温',
    tavg    = '平均气温',
    tmax    = '最高气温',
    tmin    = '最低气温',
    wins    = '风速',
    gust    = '最大风速',
    rh      = '相对湿度',
    ice     = '覆冰',
    ice_rime    = '雾凇',
    ice_glaze   = '雨凇',
    ice_mixed   = '混合凇',
    hgt     = '海拔高度', 
    sp      = '气压',
    gph     = '位势高度',
    h200    = 'H200',
    h500    = 'H500',
    h700    = 'H700',
    h850    = 'H850',
    cape    = '对流有效位能',
    capes   = '对流有效位能',
    storm   = '雷电风险',
    ffcdi   = '森林火险',
    ssrd="辐照度",
    acc_ssrd="辐照量",
    tcc="云量",
)
title_mapping['pre']   = title_mapping['prec']
title_mapping['tp']    = title_mapping['prec']
title_mapping['rain']  = title_mapping['prec']
title_mapping['snow']  = title_mapping['prec']
title_mapping['sleet'] = title_mapping['prec']
title_mapping['t2m']   = title_mapping['temp']
title_mapping['tmp']   = title_mapping['temp']
title_mapping['r2m']   = title_mapping['rh']
title_mapping['wspd']   = title_mapping['wins']


# # 重命名的文件夹名, 一类变量放在一个文件夹
# folder_mapping = dict(
#     pre     = 'prec',
#     prec    = 'prec',
#     tp      = 'prec',
#     rain    = 'prec',
#     snow    = 'prec',
#     sleet   = 'prec',
#     tmp     = 'temp',
#     t2m     = 'temp',
#     tavg    = 'temp',
#     tmax    = 'temp',
#     tmin    = 'temp',
#     r2m     = 'rh',
#     ws10    = 'wins',
#     gust    = 'wins',
#     ice_rime    = 'ice',    # 雾凇
#     ice_glaze   = 'ice',    # 雨凇
#     ice_mixed   = 'ice',    # 混合凇
#     h200 = 'gph',
#     h500 = 'gph',
#     h700 = 'gph',
#     h850 = 'gph',
# )


# ! 用于 get_colobar 等函数中，colors、levels、ticks 的映射
colorbar_kwargs_mapping = dict(
    pre     = 'prec',
    tp      = 'prec',
    rain    = 'prec',
    tmp     = 'temp',
    t2m     = 'temp',
    tavg    = 'temp',
    tmax    = 'temp',
    tmin    = 'temp',
    r2m     = 'rh',
    gust    = 'wins',
    ice_rime    = 'ice',    # 雾凇
    ice_glaze   = 'ice',    # 雨凇
    ice_mixed   = 'ice',    # 混合凇
    capes       = 'cape',
    wspd        = 'wins',
)


colors_mapping = dict(
    prec     = ['#A6F28E', '#3DB93D', '#61B8FF', '#0000FE', '#FA00FA', '#A80000' ],
    sleet    = ['#A6F28E', '#3DB93D', '#61B8FF', '#0000FE', '#FA00FA' ],
    # sleet     = ['#CCCCCC', '#A1A1A1', '#707070', '#4A4A4A', '#7345E6', '#4D0074' ],
    snow     = ['#CCCCCC', '#A1A1A1', '#707070', '#4A4A4A', '#7345E6', '#4D0074' ],
    temp     = ['#7B0F78', '#033082', '#215CA3', '#2876CB', '#489FEA', '#7CCFFC', '#9FE0F9', '#C3F8FE', '#F2FFFE', '#E1FEDA', 
                '#C9FEBB', '#C1FB8F', '#FCFDA4', '#FEF4C4', '#FDDCAC', '#F8B27A', '#F98A7B', '#F85C22', '#EE5555', '#E60000'],
    # wins     = cmaps.wind_17lev.copy().colors,  # 18 个颜色
    wins = ['#EFF4D2','#E9F49F','#ABCF63','#E3EE0F','#FFEE00',
            '#FFEE83','#F4D280','#EEA647','#E68D3A','#DC7D3A',
            '#EF013A','#E955A4','#9C70A9','#6370F7','#8097FF',
            '#8FB3FF','#B6CAFF'],
    # rh       = cmaps.MPL_YlGn.copy().colors[8::12],  # 10 个颜色
    rh       = ['#FCFED4', '#F1FAB5', '#D9F0A3', '#B6E192', '#8DCF81', '#62BB6E', '#3BA358', '#228343', '#076D39', '#00522E'],  # 10 个颜色
    # ice      = ["#9FCF7B", "#3A9947", "#f7bf7c", "#f09b9b", "#741414", '#BA60A5', '#2755A6', '#5AC6D6'], 
    # ice      = ["#8097FF", "#0063FF", "#00C730", "#63FF00", "#C7FF30", '#FFC700', '#FF7D00', '#FF1200'], 
    # ice      = ["#00C0FF", "#00FFFF", "#01FF01", "#008A01", "#FEFF01", "#CCCE00", "#FF8B04", "#FD0100", "#FF00FE", "#8E0088", "#AC83FD", "#58198C"],
    ice      = ["#1AD1D1", "#1A75D1", "#1AFF47", "#1A751A", "#FF47A3", "#FF0000"], 
    hgt      = cmaps.MPL_terrain.copy().colors[19::6],  # 10 个颜色
    sp       = cmaps.MPL_RdYlBu_r.copy().colors[::8],      # 16 个颜色
    # h500     = cmaps.MPL_RdYlBu_r.copy().colors[::16],      # 8 个颜色
    h500     = cmaps.MPL_RdYlBu_r.copy().colors[::8],      # 8 个颜色
    h850     = cmaps.MPL_RdYlBu_r.copy().colors[::16],      # 8 个颜色
    cape     = cmaps.WhBlGrYeRe.copy().colors[::5],      # 20 个颜色
    storm    = ["#EBEBFF", "#FFEB00", "#FF0000"], 
    winslev  = ["#A5F08E","#3DC0FF","#003DFF","#EEE33F", "#DF8E49", "#C13634"],
    preclev  = ['#0000FE', '#FA00FA', '#A80000'],
    vapor    = ['none'],
    jet      = ['#C3AFE4'],
    # ffcdi    = ['#2FBA2D', '#BBF9E4', '#FEF808', '#FCAB01', '#FF0000'],
    ffcdi    = ["#FFFFFF00", '#BBF9E4', '#FEF808', '#FCAB01', '#FF0000'],
    ssrd = cmaps.MPL_YlOrRd.copy().colors[7:-12:12],
    acc_ssrd = cmaps.MPL_YlOrRd.copy().colors[7::12],
    tcc = ["#FFFFFF00"] + cmaps.MPL_jet.copy().colors[31::12],
)


hgt_1000 = np.array([
    2.5, 5, 10, 20, 40, 80, 120, 160, 200, 250,
    300, 400, 500, 600, 700, 800, 900, 1000])
# hgt_3000 = [5, 10, 30, 50, 100, 150, 225, 300, 400, 500, 600, 
#             700, 850, 1000, 1250, 1500, 1750, 2000, 2500, 3000]
# hgt_4000 = [15, 30, 65, 100, 150, 200, 300, 400, 600, 800, 
#             1000, 1200, 1500, 1800, 2100, 2400, 2700, 3000, 3500, 4000]
hgt_2000 = hgt_1000 * 2
hgt_3000 = hgt_1000 * 3
hgt_4000 = hgt_1000 * 4

levels_mapping = dict(
    hgt   = hgt_3000,
    prec  = [0.1, 10.0, 25.0, 50.0, 100.0, 250.0, 500],
    snow  = [0.1, 2.5, 5.0, 10.0, 20.0, 30.0, 100],
    # sleet  = [0.1, 2.5, 5.0, 10.0, 20.0, 30.0, 100],
    sleet = [0.1, 10.0, 25.0, 50.0, 100.0, 500],
    temp  = [-32, -28, -24, -20, -16, -12, -8, -4, 0, 4, 8, 12, 16, 20, 24, 28, 32, 35, 37],
    # wins  = np.arange(0, 36, 2),   # 17 个等级
    wins  = np.arange(2, 36, 2),   # 16 个等级
    rh    = np.arange(0, 101, 10),   # 11 个等级
    # ice   = [0.001, 2.5, 5, 10, 15, 20, 25, 30], 
    # ice   = [0.001, 0.1, 1.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0, 30.0, 40.0],
    ice = [0.1, 2, 5, 10, 20, 30],
    # ice   = [0.001, .25, .5, 1.0, 1.5, 2.0, 2.5, 3.0], 
    # sp    = np.arange(800, 1100, 20),
    # sp    = np.arange(500, 1100, 40),
    sp    = np.arange(500, 1250, 50),
    h500  = np.arange(5250, 6000, 50),
    # h500  = np.arange(5740, 5840, 15),
    h850  = np.arange(1505, 1555, 7.5),
    cape  = np.arange(200, 3900, 200),  # 19 个标签
    storm = [0, 40, 70, 100],
    winslev  = [10.8, 13.9, 17.2, 20.8, 24.5], 
    preclev  = [50.0, 100.0, 250.0], 
    vapor = [12.0, 100.0],
    jet   = [12.0, 100.0],
    # ffcdi = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5],
    ffcdi = [0.0, 0.5, 2.5, 3.5, 4.5, 5.5],
    ssrd = np.arange(0, 1000, 100),
    acc_ssrd = np.arange(0, 5.5, 0.5),
    tcc = np.arange(10, 100, 10),
)

ticks_mapping = dict(
    prec  = levels_mapping['prec'][1:-1],
    snow  = levels_mapping['snow'][1:-1],
    sleet = levels_mapping['sleet'][1:-1],
    temp  = levels_mapping['temp'][::2],
    wins  = levels_mapping['wins'][:-1:2],
    rh    = levels_mapping['rh'][::2],
    ice   = levels_mapping['ice'][1:],
    hgt = levels_mapping['hgt'][1::2],
    sp = levels_mapping['sp'][1:-1:2],
    h500 = levels_mapping['h500'][:],
    h850 = levels_mapping['h850'][:],
    cape = levels_mapping['cape'][::2],
    storm = [20, 55, 85], 
    winslev  = levels_mapping['winslev'],
    preclev  = levels_mapping['preclev'],
    # ffcdi = [1, 2, 3, 4, 5],
    ffcdi = [0.0, 1.5, 3, 4, 5],
    ssrd = levels_mapping['ssrd'],
    acc_ssrd = levels_mapping['acc_ssrd'],
    tcc = levels_mapping['tcc'],
)

ticklabels_mapping = dict(
    # temp  = [f'{x:g}' for x in ticks_mapping['temp']],
    # wins  = [f'{x:g}' for x in ticks_mapping['wins']],
    storm = ['低风险', '中风险', '高风险'], 
    winslev = [5, 6, 7, 8, 9], 
    preclev = [4, 5, 6],
    # ffcdi = ['低', '较低', '较高', '高', '极高'],
    ffcdi = ['无风险', '低风险', '中风险', '高风险', '极高风险'],
)

# colors
prec_colors_3   = [ '#DAF8D2', '#B8F4AA', '#73D86E', '#3DB93D', '#61B8FF', '#0000FE', '#FA00FA' ]
sleet_colors_3  = [ '#DAF8D2', '#B8F4AA', '#73D86E', '#3DB93D', '#61B8FF', '#0000FE' ]
# levels
prec_levels_3   = [0.1, 2.5, 5.0, 10.0, 25.0, 50.0, 100.0, 500]
snow_levels_3   = [0.1, 1.0, 2.0, 4.0, 8.0, 12.0, 100]
sleet_levels_3  = [0.1, 2.5, 5.0, 10.0, 25.0, 50.0, 100.0]
# ticks
prec_ticks_3   = prec_levels_3[1:-1]
snow_ticks_3   = snow_levels_3[1:-1]
sleet_ticks_3  = sleet_levels_3[1:-1]

# monthly
prec_colors_mon   = [ '#A6F28E', '#3DB93D', '#61B8FF', '#0000FE', '#FA00FA', '#A80000', '#FF0000', '#FFAA00', '#A87000' ]
prec_levels_mon   = [0.1, 10.0, 25.0, 50.0, 100.0, 250.0, 400.0, 600.0, 800.0]
prec_ticks_mon   = prec_levels_mon[1:-1]

preclev_colors_3 = ['#0000FE', '#FA00FA', '#A80000']
preclev_levels_3 = [10.0, 20.0, 50.0]
preclev_ticks_3  = preclev_levels_3
