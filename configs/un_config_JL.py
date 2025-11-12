# -*- encoding: utf-8 -*-
'''
Created on 2024/09/13 12:19:41

@author: BOJUN WANG
'''
#%%
import numpy as np

region = '吉林省'
region_EN = 'jilin'
extent_data = [121.6, 131.4, 40.8, 46.4]
extent_plot = [121.6, 131.4, 40.8, 46.4]
res = 0.05

# shapes
region_path     = 'shapes/jiangsu/statis/province.shp'
statis_level_1   = 'shapes/jiangsu/statis/province.shp'
statis_level_3   = 'shapes/jiangsu/statis/city.shp'

reader_kw = dict(extent=extent_data, res=res, region=region_EN, zone='utc2bj')
plotter_kw = dict(extent=extent_plot, dpi=400, smooth=1.5, region=region, region_path=region_path, clip_border=False, interval=3)

# %%
## 绘图相关参数
