# -*- encoding: utf-8 -*-
'''
Created on 2025/08/05 16:27:42

@author: BOJUN WANG
'''
#%%
import geopandas as gpd
import pandas as pd
import numpy as np
from glob import glob
import uuid
import os

#%%
input_dir  = r'D:\\00-codes\\met_product\\met_product_zjcity\\shapes\\zhejiang\\device_raw'
output_dir = r'D:\\00-codes\\met_product\\met_product_zjcity\\shapes\\zhejiang\\device'
files = glob(input_dir + '\\*.shp')
gdfs = [gpd.read_file(file) for file in files]

device_type = {
    "变电站": 1,
    "电厂": 2,
    "电缆": 3,
    "开关站": 4,
    "门型杆塔": 5,
    "配电杆塔": 6,
    "配电线路": 7,
    "输电杆塔": 8,
    "输电线路": 9,
    "风电场站": 10,
    "光伏场站": 11,
}

#%%
for i, gdf in enumerate(gdfs):
    if "OBJECTID" in gdf.columns:
        gdf.drop(columns=["OBJECTID"], inplace=True)
    gdf.rename(columns={"name": "DevName"}, inplace=True)
    gdf["DevID"] = [uuid.uuid4().hex for i in range(len(gdf))]
    
    filename = os.path.basename(files[i])
    for key,val in device_type.items():
        if key in filename:
            gdf["DevType"] = val
            break
    
    if "DevType" in gdf.columns:
        pass
    else:
        print(filename)
        continue
    
    gdf["geometry"] = gdf.geometry.apply(
        lambda geom: geom.geoms[0] if geom.geom_type == "MultiPoint" else geom)
    
    cols = gdf.columns.tolist()
    cols_stable = ["DevID", "DevType", "DevName", "geometry"]
    cols_order = cols_stable[:-1] + [col for col in cols if col not in cols_stable] +["geometry"]
    
    gdf[cols_order].to_file(os.path.join(output_dir, filename), encoding='utf-8')

#%%
