# -*- encoding: utf-8 -*-
'''
Created on 2025/06/26 22:59:49

@author: BOJUN WANG
'''
#%%
import pandas as pd
import geopandas as gpd
from shapely.ops import unary_union

#%%
def merge_main(gdf):
    merged = []
    for (pac, name), group in gdf.groupby(["PAC", "NAME"]):
        geom_merged = unary_union(group.geometry)
        merged.append({
            "PAC": pac,
            "NAME": name,
            "SHAPE_Leng": group.SHAPE_Leng.sum(),
            "SHAPE_Area": group.SHAPE_Area.sum(),
            "geometry": geom_merged
        })
    return gpd.GeoDataFrame(merged, crs=gdf.crs)

#%%
path_p = "./shapes/nation/statis/province_2017.shp"
path_c = "./shapes/nation/statis/city_2017.shp"
path_d = "./shapes/nation/statis/district_2017.shp"
dfp = gpd.read_file(path_p)
dfc = gpd.read_file(path_c)
dfd = gpd.read_file(path_d)

#%%
dfpm = merge_main(dfp)
dfcm = merge_main(dfc)
dfdm = merge_main(dfd)

# %%
dfpm.to_file(path_p, encoding="utf-8")
dfcm.to_file(path_c, encoding="utf-8")
dfdm.to_file(path_d, encoding="utf-8")

#%%
