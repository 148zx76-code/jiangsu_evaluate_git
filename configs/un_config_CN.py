# -*- encoding: utf-8 -*-
'''
Created on 2024/09/13 12:19:41

@author: BOJUN WANG
'''
#%%
region = '全国'
region_EN = 'nation'
region_code = '00'
extent = [70.0, 137.5, 0.0, 55.0]
res = 0.05

# shapes
region_path     = 'shapes/nation/region/nation_2017.shp'
statis_level_1   = 'shapes_new/province.shp'
statis_level_3   = 'shapes_new/city.shp'
statis_level_5   = 'shapes_new/district.shp'

reader_kw = dict(extent=extent, res=res, region=region_EN, zone='utc2bj')
plotter_kw = dict(extent=extent, region=region, region_path=region_path)

# %%
