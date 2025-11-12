# -*- encoding: utf-8 -*-
'''
Created on 2024/09/13 12:19:41

@author: BOJUN WANG
'''
#%%
import numpy as np
import matplotlib.colors as mcolors
from plot import CustomBoundaryNorm
import urllib.parse

# 数据库信息
info_zjcity = {
    'host': '8.130.174.50',  # 主机
    'port': '3306',          # 端口
    'schema': 'zhejiang_city_power_warn_forecast',  # 数据库名称
    'user': 'root',          # 用户名
    'pw': urllib.parse.quote_plus("Tsingtaogiser+1s")  # URL编码后的密码
}

region = '浙江省'
region_EN = 'zhejiang'
extent_data = [115.5, 125, 24.5, 34]
extent_plot = [117.5, 123, 26.5, 32]
res = 0.05

# shapes
region_path     = 'shapes/zhejiang/statis/province.shp'
statis_level_5   = 'shapes/zhejiang/statis/district.shp'

device_poly = [
    "shapes/zhejiang/device/zj_变电站.shp",
    "shapes/zhejiang/device/zj_电厂.shp"]

device_line = [
    "shapes/zhejiang/device/zj_输电线路.shp",]

device_point = [
    "shapes/zhejiang/device/zj_风电场站.shp",]

reader_kw = dict(extent=extent_data, res=res, region=region_EN, zone='utc2bj')
plotter_kw = dict(extent=extent_plot, dpi=400, smooth=2, region=region, region_path=region_path, clip_border=False, interval=3)

# %%
## 绘图相关参数
# 风险值
risk_colors = ["#3366FF", "#FFFF01", "#FE9900", "#D72E29"]
risk_cmap = mcolors.ListedColormap(risk_colors)
# 50-70:蓝, 70-90:黄, 90-100:橙, 100+:红
risk_levels_prec = [50, 70, 90, 100, np.inf]
risk_norm_prec = CustomBoundaryNorm(risk_levels_prec, len(risk_colors), extend="neither")
risk_levels_sorh = [110, 120, 130, 140, np.inf]
risk_norm_sorh = CustomBoundaryNorm(risk_levels_sorh, len(risk_colors), extend="neither")

#TODO: @sue to complete
# 1-2:蓝, 2-3:黄, 3-4:橙, 4-5:红
risk_levels_wspd = [10.8, 17.2, 24.5, 32.7, np.inf]  # 台风风险对应风速值
risk_norm_wspd = CustomBoundaryNorm(risk_levels_wspd, len(risk_colors), extend="neither")
risk_levels_damg = [0.2, 0.4, 0.5, 0.6, 0.8]  # 损害风险对应值
risk_norm_damg = CustomBoundaryNorm(risk_levels_damg, len(risk_colors), extend="neither")
