# -*- encoding: utf-8 -*-
'''
Created on 2024/09/13 12:19:41

@author: BOJUN WANG
'''
#%%
import numpy as np

region = '江苏省'
region_EN = 'jiangsu'
extent_data = [110.2, 114.6, 34.5, 40.8]
extent_plot = [110.2, 114.6, 34.5, 40.8]
res = 0.05

# shapes
region_path     = 'shapes/shanxi/province.shp'
statis_level_1   = 'shapes/shanxi/province.shp'

reader_kw = dict(extent=extent_data, res=res, region=region_EN, zone='utc2bj')
plotter_kw = dict(extent=extent_plot, dpi=400, smooth=1.5, region=region, region_path=region_path, clip_border=False, interval=3)

# %%
## 绘图相关参数
