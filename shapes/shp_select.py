# -*- encoding: utf-8 -*-
'''
Created on 2025/08/04 15:39:10

@author: BOJUN WANG
'''
#%%
import geopandas as gpd
import pandas as pd
import os

fileroot = r"/home/groupwang/software/wangbj/met_product_zjcity/shapes"

PROV_NAME = '江苏省'
prov_en = 'jiangsu'
os.makedirs(f'{prov_en}/statis', exist_ok=True)

for filename in ["province.shp", "city.shp", "district.shp"]:
    inpath = os.path.join(fileroot, f'nation/statis/{filename}')
    outpath = os.path.join(fileroot,f'{prov_en}/statis/{filename}')
    
    if os.path.exists(outpath):
        print(f"目标已存在: {outpath}")
        continue
    
    gdf_all = gpd.read_file(inpath)
    gdf_sel = gdf_all[gdf_all['PROV_NAME'] == PROV_NAME]
    gdf_sel.reset_index(inplace=True, drop=True)
    gdf_sel.to_file(outpath, encoding='utf-8')
    del gdf_all, gdf_sel
    continue

# %%
