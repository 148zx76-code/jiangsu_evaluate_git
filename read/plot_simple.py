# -*- encoding: utf-8 -*-
'''
Created on 2025/01/15 16:52:53

@author: BOJUN WANG
'''
import pandas as pd
import geopandas as gpd
import cartopy.crs as ccrs
import matplotlib.pyplot as plt
from cnmaps.drawing import _make_clip_path

def get_geodata(shp_path):
    try:
        if shp_path is None:
            return None
        
        elif isinstance(shp_path, str):
            # 读取文件路径
            gdf = gpd.read_file(shp_path)
            return gdf
        
        elif isinstance(shp_path, gpd.GeoDataFrame):
            # 如果已经是 GeoDataFrame，直接返回
            return shp_path
        
        elif isinstance(shp_path, pd.DataFrame):
            # 如果是 DataFrame，尝试转换为 GeoDataFrame
            if 'geometry' in shp_path.columns:
                gdf = gpd.GeoDataFrame(shp_path, geometry='geometry')
                return gdf
            else:
                raise ValueError("DataFrame 缺少 'geometry' 列")
        
        else:
            raise TypeError(f"不支持的输入类型: {type(shp_path)}")
        
    except Exception as e:
        print(f"ERROR -", f"读取 shp_path 出错: {e}")
        return None


def clip_collections(ax, border):
    
    border = get_geodata(border)
    
    if border is None:
        return None
    
    try:
        border_merged = border.unary_union
        # 确保 border_merged 是一个有效的几何对象
        if border_merged.is_valid:
            clip_path = _make_clip_path(border_merged, ax)
            for collection in ax.collections:
                collection.set_clip_path(clip_path)
        else:
            raise ValueError("border_merged 不是一个有效的几何对象")
    except Exception as e:
        print(f"[ERROR] clip_collections 发生错误: {e}")
        return None


def plot_contourf_simple(lon, lat, data, outfile, extent=None, border=None):
    
    if extent is None:
        extent = [np.nanmin(lon), np.nanmax(lon), np.nanmin(lat), np.nanmax(lat)]
    
    fig = plt.figure(111, dpi=600)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], projection=ccrs.Mercator())   # 墨卡托投影
    ax.axis('off')
    ax.set_extent(extent, ccrs.PlateCarree())
    ax.contourf(lon, lat, data, transform=ccrs.PlateCarree(), zorder=1)
    clip_collections(ax, border)
    fig.tight_layout()
    plt.savefig(outfile, transparent=True, bbox_inches='tight', pad_inches=0.0, format='png', dpi=600)
    plt.close(fig)
    return outfile


# def plot_imshow_simple(lon, lat, data, outfile, extent=None, border=None):
    
#     if extent is None:
#         extent = [np.nanmin(lon), np.nanmax(lon), np.nanmin(lat), np.nanmax(lat)]
    
#     fig = plt.figure(111, dpi=600)
#     ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], projection=ccrs.Mercator())   # 墨卡托投影
#     ax.axis('off')
#     ax.set_extent(extent, ccrs.PlateCarree())
#     ax.contourf(lon, lat, data, transform=ccrs.PlateCarree(), zorder=1)
#     clip_collections(ax, border)
#     fig.tight_layout()
#     plt.savefig(outfile, transparent=True, bbox_inches='tight', pad_inches=0.0, format='png', dpi=600)
#     plt.close(fig)
#     return outfile