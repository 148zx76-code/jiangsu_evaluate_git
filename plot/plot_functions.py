# -*- encoding: utf-8 -*-
'''
Created on 2024/11/06 17:32:04

@author: BOJUN WANG
'''
#%%
import os
import cnmaps
from cnmaps.drawing import _make_clip_path
import datetime
import os
import rasterio
import itertools
from typing import List, Tuple
import numpy as np
import pandas as pd
import xarray as xr
import geopandas as gpd
import matplotlib as mpl
from matplotlib import cm
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.path as mpath
import matplotlib.patches as mpatches
import matplotlib.transforms as mtransforms
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from cartopy.mpl.patch import geos_to_path
from cartopy.mpl.ticker import LongitudeFormatter, LatitudeFormatter
from shapely.ops import unary_union
from shapely.geometry import Polygon, MultiPolygon
from typing import Union, Iterable
from scipy.ndimage import gaussian_filter

from .plot_config import *

#%%
def get_kwargs_contourf(varname, interval:int=24):
    
    varname = colorbar_kwargs_mapping.get(varname, varname)
    
    kwargs = dict(transform=ccrs.PlateCarree())
    
    levels  = levels_mapping.get(varname, None)
    colors  = colors_mapping.get(varname, None)
    
    if interval <= 3:
        if varname in ['prec', 'rain', 'tp']:
            levels = prec_levels_3
            colors = prec_colors_3
        elif varname == 'snow':
            levels = snow_levels_3
        elif varname == 'sleet':
            levels = sleet_levels_3
            colors = sleet_colors_3
        elif varname == 'preclev':
            levels = preclev_levels_3
            colors = preclev_colors_3
    
    elif interval >= 480:
        if varname in ['prec', 'rain', 'tp']:
            levels = prec_levels_mon
            colors = prec_colors_mon
    
    if varname == 'sleet':
        kwargs.update(hatches=hatches, hatch_colors=hatch_colors)
    
    if varname == 'vapor':
        kwargs.update(hatches=hatches, hatch_colors=hatch_colors_vapor)
    
    # if varname == 'ffcdi':
    #     kwargs.update(alpha=0.5)
    
    # 检查 levels 与 colors
    if (levels is None) or (colors is None):
        return kwargs

    if abs(len(levels) - len(colors)) > 1:
        return kwargs
    
    if len(levels) == len(colors):
        kwargs.update(levels=levels, colors=colors, extend='max')
    elif len(levels) < len(colors):
        kwargs.update(levels=levels, colors=colors, extend='both')
    elif len(levels) > len(colors):
        kwargs.update(levels=levels, colors=colors, extend='neither')
    
    return kwargs


def get_kwargs_imshow(varname, interval:int=24):
    
    kwargs = get_kwargs_contourf(varname, interval)
    
    # colors -> cmap
    colors = kwargs.pop('colors', None)
    levels = kwargs.pop('levels', None)
    extend = kwargs.pop('extend', 'neither')
    
    if colors is not None:
        kwargs.update(cmap=mcolors.ListedColormap(colors))
        
        if levels is not None:
            kwargs.update(norm=CustomBoundaryNorm(
                boundaries=levels, 
                ncolors = len(colors), 
                extend = extend, 
                clip = False
            ))
    
    return kwargs


class CustomBoundaryNorm(mcolors.BoundaryNorm):
    def __init__(self, boundaries, ncolors, clip=False, extend='neither'):
        super().__init__(boundaries, ncolors, clip=clip)
        self.extend = extend

    def __call__(self, value, clip=None):
        value = np.asarray(value)
        normalized = super().__call__(value, clip=clip)
        
        if self.extend == 'neither':
            mask = (value < self.boundaries[0]) | (value > self.boundaries[-1])
        elif self.extend == 'max':
            mask = value < self.boundaries[0]
        elif self.extend == 'min':
            mask = value > self.boundaries[-1]
        else:
            mask = np.zeros_like(value, dtype=bool)
        
        normalized = np.ma.array(normalized, mask=mask)
        return normalized


class CustomNormalize(mcolors.Normalize):
    def __init__(self, vmin=None, vmax=None, clip=False, extend='neither'):
        super().__init__(vmin, vmax, clip)
        self.extend = extend
    
    def __call__(self, value, clip=None):
        
        value = np.asarray(value)
        if self.vmin is None or self.vmax is None:
            self.autoscale_None(value)
        normalized = super().__call__(value, clip=clip)
        
        if self.extend == 'neither':
            mask = (value < self.vmin) | (value > self.vmax)
        elif self.extend == 'max':
            mask = value < self.vmin
        elif self.extend == 'min':
            mask = value > self.vmax
        else:
            mask = np.zeros_like(value, dtype=bool)     # 默认没有范围外值
        
        normalized = np.ma.array(normalized, mask=mask)
        return normalized


def get_kwargs_colorbar(varname, interval:int=24):
    
    kwargs = dict(extendrect=True, extendfrac='auto')
    kwargs.update(label=cbar_labels.get(varname, varname))
    
    varname = colorbar_kwargs_mapping.get(varname, varname)
    
    ticks = ticks_mapping.get(varname, None)
    ticklabels = ticklabels_mapping.get(varname, None)
    
    if interval <= 3:
        if varname in ['prec', 'rain', 'tp']:
            ticks = prec_ticks_3
        elif varname == 'snow':
            ticks = snow_ticks_3
        elif varname == 'sleet':
            ticks = sleet_ticks_3
        elif varname == 'preclev':
            ticks = preclev_ticks_3
    
    elif interval >= 480:
        if varname in ['prec', 'rain', 'tp']:
            ticks = prec_ticks_mon
    
    if ticks is None:
        return kwargs
    
    if ticklabels is None:
        ticklabels=[f'{x:g}' for x in ticks]
    
    elif all(isinstance(x, (int, float)) for x in ticklabels):
        pass
    
    else:
        kwargs.update(kw_fonts={'rotation':90})
    
    kwargs.update(ticks=ticks, ticklabels=ticklabels)
    
    return kwargs


# %%
def get_title(region:str=None, var:str=None, time=None, *args, **kwargs):
    var_str = title_mapping.get(var, var)
    
    if isinstance(time, (pd.Timestamp, datetime.datetime)):
        time = time.strftime('%m月%d日')
    
    if isinstance(region, list):
        region = '+'.join(region)
    
    # 构建标题列表并过滤 None
    title_list = filter(None, [time, region, var_str] + list(args) + list(kwargs.values()))
    # 合并标题
    title = ''.join(title_list)
    return title


def set_axis(ax, axis="y", spine="right", color='k', position=1.0):
    ax.spines[spine].set_color(color)
    ax.spines[spine].set_position(("axes", position))
    ax.tick_params(axis="y", colors=color)
    return

def expand_dict(input_dict):
    # 分离标量和列表类型的项
    scalar_items = {k: v for k, v in input_dict.items() if not isinstance(v, (List, Tuple))}
    list_items = {k: v for k, v in input_dict.items() if isinstance(v, (List, Tuple))}
    
    # 如果没有列表项，直接返回包含原字典的列表
    if not list_items:
        return [input_dict.copy()]
    
    # 获取列表项的键和对应的值列表
    list_keys = list(list_items.keys())
    list_values = list(list_items.values())
    
    # 生成所有可能的组合
    product_combinations = itertools.product(*list_values)
    
    # 构建结果列表
    result = []
    for combo in product_combinations:
        # 将组合与标量部分合并
        combo_dict = dict(zip(list_keys, combo))
        combined_dict = {**scalar_items, **combo_dict}
        result.append(combined_dict)
    
    return result

def get_cnmaps(**cnmaps_kw):
    # 读取数据
    kwargs_cnmaps = dict(
        province = None,
        city = None,
        district = None,
        level = None,
        country = "中华人民共和国",
        source = "高德", 
    )
    kwargs_cnmaps.update(cnmaps_kw)
    kwargs_list = expand_dict(kwargs_cnmaps)
    
    gdf_list = [gpd.GeoDataFrame(cnmaps.get_adm_maps(**d), geometry='geometry') for d in kwargs_list]
    gdf = pd.concat(gdf_list, axis=0, ignore_index=True)
    
    return gdf


def get_shape(shp_path):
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
        print(f"[ERROR] 处理 `shp_path` 出错: {e}")
        return None


def get_lines(shp_path):
    
    # 如果 shp_path 为 None，直接返回 None
    if shp_path is None:
        return None
    
    try:
        
        if isinstance(shp_path, (str, gpd.GeoDataFrame, pd.DataFrame)):
            return get_shape(shp_path)
        
        elif isinstance(shp_path, Iterable):
            # 如果是可迭代对象，递归调用 get_lines
            gdfs = [get_shape(path_i) for path_i in shp_path]
            gdfs = [gdf for gdf in gdfs if gdf is not None]
            
            if len(gdfs) == 0:
                return None
            
            return gdfs
        
        else:
            raise TypeError(f"不支持的输入类型: {type(shp_path)}")
        
    except Exception as e:
        print(f"[ERROR] 处理 `line_shp` 出错: {e}")
        return None


def clip_geometry(border:gpd.GeoDataFrame, geom:gpd.GeoSeries):
    
    if border is None:
        return geom
    
    try:
        geom_copy = geom.copy()
        
        # 获取边界的合并几何
        border_merged = border.unary_union
        # 确保 border_merged 是一个有效的几何对象
        if border_merged.is_valid:
            return geom_copy.intersection(border_merged)
        else:
            raise ValueError("border_merged 不是一个有效的几何对象")
    
    except Exception as e:
        print(f"[ERROR] clip_geometry 发生错误: {e}")
        return geom


def add_text_gdf_names(ax, gdf, name_col="NAME"):
    
    if not isinstance(gdf, (pd.core.frame.DataFrame, gpd.geodataframe.GeoDataFrame)):
        print(f"[ERROR] 输入的矢量变量应为 DataFrame 或 GeoDataFrame:", type(gdf))
        return None
    
    if not name_col in gdf.columns:
        print(f"[ERROR] 输入的 name_col={name_col} 不在 gdf 的列中:", gdf.columns)
        return None
    
    region_labels = set()
    for idx, row in gdf.iterrows():
        
        label = row.get(name_col, None)
        
        if label and label not in region_labels:
            geom = row.geometry
            
            if geom:
                x, y = geom.representative_point().x, geom.representative_point().y
                ax.text(x, y, label, ha='left', fontsize='smaller', transform=ccrs.PlateCarree(), zorder=7)
                region_labels.add(label)
            else:
                pass


def add_cnmaps(ax, cnmaps_kw:dict={}, name=False, border:gpd.GeoDataFrame=None, clip=True, **kwargs):
    
    kwargs_cfeature = dict(crs=ccrs.PlateCarree(), fc='none', ec='k', lw=1.0)
    kwargs_cfeature.update(kwargs)
    
    try:
        gdf = get_cnmaps(**cnmaps_kw)
        gdf['geometry'] = clip_geometry(border, gdf.geometry) if clip else gdf['geometry']
    except Exception as e:
        print(f"[ERROR] 获取 {cnmaps_kw} 的行政区划矢量失败: {e}")
        return None
    
    # 绘图添加
    region_feature = cfeature.ShapelyFeature(gdf.geometry, **kwargs_cfeature)
    add = ax.add_feature(region_feature, zorder=5)
    
    if name == True:
        region_labels = set()
        for idx, row in gdf.iterrows():
            
            level = row.get('级别', None)
            label = None
            
            if level == '区县':
                label = row.get('区/县', None)
                if label and label.endswith('区'):
                    label = None
            elif level == '市':
                label = row.get('市', None)
            elif level == '省':
                label = row.get('省/直辖市', None)
            elif level == '国':
                label = row.get('国家', None)
            else:
                pass
            
            if label and label not in region_labels:
                geom = row.geometry
                
                if geom:
                    x, y = geom.representative_point().x, geom.representative_point().y
                    ax.text(x, y, label, ha='left', fontsize='smaller', transform=ccrs.PlateCarree(), zorder=7)
                    region_labels.add(label)
                else:
                    pass
    
    return add


def add_lines(ax, gdf_plot:gpd.GeoDataFrame, line_colors='b', line_widths=0.5, line_labels:list=[], gdf_border:gpd.GeoDataFrame=None, clip=False):
    
    kwargs_cfeature = dict(crs=ccrs.PlateCarree(), fc='none', ec='b', lw=0.5)
    
    if isinstance(line_colors, str):
        kwargs_cfeature.update(ec=line_colors)
        line_colors = [line_colors]
    
    elif not (len(line_colors)>0 and isinstance(line_colors, Iterable)):
        print("[ERROR] 输入的 line_colors 应为 str 或 list 类型: line_colors={line_colors}")
        line_colors = ['b']
    
    if isinstance(line_widths, (int, float)):
        kwargs_cfeature.update(lw=line_widths)
        line_widths = [line_widths]
    
    elif not (len(line_widths)>0 and isinstance(line_widths, Iterable)):
        print("[ERROR] 输入的 line_widths 应为 数字 或 list 类型: line_widths={line_widths}")
        line_widths = [0.5]
    
    if not isinstance(line_labels, Iterable):
        print("[ERROR] 输入的 line_labels 应为 list 类型: line_labels={line_labels}")
        line_labels = []
    
    if gdf_plot is None:
        return None
    
    # 如果 gdf_plot 是 GeoDataFrame 类型
    elif isinstance(gdf_plot, gpd.GeoDataFrame):
        
        gdf_plot["geometry"] = clip_geometry(gdf_border, gdf_plot.geometry) if clip else gdf_plot.geometry
        
        gdf_line = gdf_plot.loc[gdf_plot.geometry.type != 'Point']
        gdf_point = gdf_plot.loc[gdf_plot.geometry.type == 'Point']
        
        line_feature = cfeature.ShapelyFeature(gdf_line.geometry, **kwargs_cfeature)
        ax.add_feature(line_feature, zorder=5)
        
        if len(gdf_point) > 0:
            ax.scatter(
                gdf_point.geometry.x, 
                gdf_point.geometry.y, 
                color=kwargs_cfeature.get("ec"), 
                marker='^',
                s=kwargs_cfeature.get("lw")**2*50, 
                zorder=5, transform=ccrs.PlateCarree())
        
        return None
    
    # 如果 gdf_plot 是可迭代对象
    elif isinstance(gdf_plot, Iterable):
        # 检查是否所有元素都是 GeoDataFrame 类型
        if not all(isinstance(item, gpd.GeoDataFrame) for item in gdf_plot):
            return None
        
        adds_line = []
        adds_point = []
        zorder = 5 + len(line_colors)
        
        # 遍历每一个 GeoDataFrame
        for i, item in enumerate(gdf_plot):
            
            item["geometry"] = clip_geometry(gdf_border, item.geometry) if clip else item.geometry
            item_line = item.loc[item.geometry.type != 'Point']
            item_point = item.loc[item.geometry.type == 'Point']
            
            if i < len(line_colors):
                kwargs_cfeature.update(ec=line_colors[:i+1][-1], lw=line_widths[:i+1][-1])
                zorder -= 1
            
            if line_labels:
                line_label = line_labels[:i+1][-1]
            else:
                line_label = None
            
            # 创建河流特征并添加到图形中
            line_feature = cfeature.ShapelyFeature(item_line.geometry, **kwargs_cfeature)
            # adds.append(ax.add_feature(line_feature, zorder=zorder))
            ax.add_feature(line_feature, zorder=zorder)
            
            if len(item_point) > 0:
                sc = ax.scatter(
                    item_point.geometry.x, 
                    item_point.geometry.y, 
                    color=kwargs_cfeature.get("ec"), 
                    marker='^',
                    s=kwargs_cfeature.get("lw")**2*50, 
                    zorder=zorder, transform=ccrs.PlateCarree())
                
                adds_point.append((sc, line_label))
                
                if len(item_line) > 0:
                    # (handle, label)
                    adds_line.append((
                        plt.Line2D([0],[0],color=kwargs_cfeature.get("ec"),lw=kwargs_cfeature.get("lw")), 
                        line_label
                    ))
            
            else:
                # (handle, label)
                adds_line.append((
                    plt.Line2D([0],[0],color=kwargs_cfeature.get("ec"),lw=kwargs_cfeature.get("lw")), 
                    line_label
                ))
        
        # 添加图例
        if line_labels:
            # legends = [(line_colors[:i+1][-1], line_widths[:i+1][-1], line_labels[:i+1][-1]) for i in range(len(adds))]
            # # 使用 dict.fromkeys 保持顺序并去重
            # legends = list(dict.fromkeys(legends))  
            
            # ax.legend(
            #     handles=[plt.Line2D([0], [0], color=color, lw=lw) for color, lw, _ in legends],
            #     labels=[label for _, _, label in legends], 
            #     loc='lower right', ncol=1, fontsize=10, frameon=False
            # )
            
            # return legends
            
            return adds_line+adds_point
        
        return None
    
    # 如果类型不匹配，返回 None
    else:
        return None


def read_tiff(tif_path):
    
	if not os.path.exists(tif_path):
		print(f"ERROR - 读取 TIFF 出错, TIFF 文件不存在: {tif_path}")
		return None, None, None
	try:
		with rasterio.open(tif_path) as src:
			data = src.read(1)
			height, width = data.shape
			transform = src.transform
			lons, lats = np.meshgrid(
				np.arange(width),
				np.arange(height)
			)
			lons, lats = rasterio.transform.xy(transform, lats, lons, offset='center')
			lons = np.array(lons)
			lats = np.array(lats)
	except Exception as e:
		print(f"ERROR - 读取 TIFF 出错: {e}, 请检查: {tif_path}")
		return None, None, None

	return lons, lats, data


def add_lands_cover(ax, land_type='forest'):
    
    if not land_type:
        return None
    
    lc_path = 'plot/static_vars/lands_cover.tif'
    lon, lat, data = read_tiff(lc_path)
    
    if data is None:
        return None
    
    data = data.astype(np.float64)
    
    class_dict = {
        10 : ("耕地", "#F1C40F"),
        20 : ("林地", "#76EE68"),
        30 : ("草原", "#82E0AA"),
        40 : ("灌木", "#229954"),
        50 : ("湿地", "#3498DB"),
        60 : ("水体", "#2980B9"),
        70 : ("苔原", "#A9CCE3"),
        80 : ("人造", "#E74C3C"),
        90 : ("荒漠", "#EDBB99"),
        100 : ("雪盖", "#FDFEFE"),
    }
    
    if land_type == 'forest':
        data = np.where(data==20, 20, np.nan)
        labels = ["林地"]
    
    else:
        labels = [v[0] for v in class_dict.values()]
        return None
    
    levels = sorted(class_dict.keys())
    colors = [v[1] for v in class_dict.values()]
    
    boundaries = [
        (levels[i] + levels[i+1])/2 
        for i in range(len(levels)-1)
    ] if len(levels)>1 else []
    
    cmap = mcolors.ListedColormap(colors)
    norm = mcolors.BoundaryNorm([-np.inf] + boundaries + [np.inf], cmap.N)
    
    pm = ax.pcolormesh(lon, lat, data, zorder=0, cmap=cmap, norm=norm, shading='auto')
    
    legend_elements = [
        mpatches.Patch(facecolor=color, edgecolor='k', label=label)
        for level, (label, color) in class_dict.items() if label in labels
    ]
    
    if legend_elements:        
        ax.legend(
            handles=legend_elements,
            title="地表类型分布",
            loc='lower left',
            framealpha=0.9
        )
    
    return pm


def add_init_time(ax, init_time, kw_fonts={}):
    """
    在图上添加发布时间的文本
    """
    if init_time is None:
        return None
    
    x = 0.99
    y = 0.01
    
    if isinstance(init_time, (pd.Timestamp, datetime.datetime)):
        init_time = init_time.strftime('%m月%d日%H时发布')
    
    ax.text(x, y, init_time, transform=ax.transAxes, ha='right', va='bottom', **kw_fonts)
    
    
def clip_contourfs(ax, cf, border:gpd.GeoDataFrame):
    
    if border is None:
        return None
    
    try:
        border_merged = border.unary_union
        # 确保 border_merged 是一个有效的几何对象
        if border_merged.is_valid:
            
            # ##Plan A
            # clip_path = mpath.Path.make_compound_path(*geos_to_path(border_merged))
            # for collection in ax.collections:
            #     collection.set_clip_path(clip_path, transform=ax.transData)
            
            # ##Plan B
            # clip_path = mpath.Path.make_compound_path(*geos_to_path(border_merged))
            # clip_patches= mpatches.PathPatch(clip_path, transform=ax.transData)
            
            ##Plan C
            # clip_path = mpath.Path.make_compound_path(*geos_to_path(border_merged))
            # clip_transforms = mtransforms.TransformedPath(clip_path, ax.transData)
            
            ##Plan D
            cnmaps.clip_contours_by_map(cf, border_merged, ax=ax)
        else:
            raise ValueError("border_merged 不是一个有效的几何对象")
    except Exception as e:
        print(f"[ERROR] clip_contourfs 发生错误: {e}")
        return None
    
    
def clip_collections(ax, border:gpd.GeoDataFrame):
    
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
    
    
def add_colorbar_from_contourf(fig, ax, cf, varname, x0=None, y0=None, width=None, height=None, kw_fonts={}, interval=24):
    
    if x0 is None:
        x0 = ax.get_position().x1 + 0.01
    if y0 is None:
        y0 = ax.get_position().y0
    if width is None:
        width = 0.02
    if height is None:
        height = ax.get_position().height
    
    kwargs_cbar = get_kwargs_colorbar(varname, interval)
    cbar_ticklabels = kwargs_cbar.pop('ticklabels', None)
    cbar_label = kwargs_cbar.pop('label', None)
    
    cax = fig.add_axes([x0, y0, width, height])
    cb = plt.colorbar(cf, cax, orientation='vertical', **kwargs_cbar)
    
    if cbar_ticklabels is not None:
        cb.set_ticks(ticks=kwargs_cbar.get('ticks'), labels=cbar_ticklabels, **kw_fonts)
        # cb.set_ticklabels(cbar_ticklabels, **kw_fonts)
    
    if cbar_label is not None:
        cb.set_label(cbar_label, loc='center', **kw_fonts)
    
    return cb
    
    
def add_colorbar(fig, ax, varname, cf=None, x0=None, y0=None, width=None, height=None, kw_fonts={}, interval=24):
    
    if x0 is None:
        x0 = ax.get_position().x1 + 0.01
    if y0 is None:
        y0 = ax.get_position().y0
    if width is None:
        width = 0.02
    if height is None:
        height = ax.get_position().height
    
    kwargs_contourf = set()
    
    if cf is None:
        kwargs_contourf = get_kwargs_contourf(varname, interval)
        colors = kwargs_contourf.pop('colors', ['#FFFFFF'])
        levels = kwargs_contourf.pop('levels', [0, 1])
        extend = kwargs_contourf.pop('extend', 'neither')
        cmap = mcolors.ListedColormap(colors)
        norm = mcolors.BoundaryNorm(boundaries=levels, ncolors=len(colors), extend=extend, clip=False)
        cf = cm.ScalarMappable(norm=norm, cmap=cmap)
        cf.set_array([])
    
    kwargs_cbar = get_kwargs_colorbar(varname, interval)
    kw_fonts.update(kwargs_cbar.pop('kw_fonts', {}))
    cbar_ticklabels = kwargs_cbar.pop('ticklabels', None)
    cbar_label = kwargs_cbar.pop('label', None)
    
    cax = fig.add_axes([x0, y0, width, height])
    cb = plt.colorbar(cf, cax, orientation='vertical', **kwargs_cbar)
    
    if cbar_ticklabels is not None:
        cb.set_ticks(ticks=kwargs_cbar.get('ticks'), labels=cbar_ticklabels, **kw_fonts)
        # cb.set_ticklabels(cbar_ticklabels, **kw_fonts)
    
    if cbar_label is not None:
        cb.set_label(cbar_label, loc='center', **kw_fonts)
    
    # 设置 tick labels 垂直对齐方式，以确保居中
    for label in cb.ax.get_yticklabels():
        label.set_verticalalignment('center')
    
    if 'hatches' in kwargs_contourf:
        hatch = kwargs_contourf.get('hatches', ['//'])[0]
        hatch_linewidth = kwargs_contourf.get('hatch_linewidth', 1.0)
        hatch_colors = kwargs_contourf.get('hatch_colors', 'k')
        cb.ax.add_patch(mpatches.Rectangle((0, 0), 1, 1, fill=False, lw=0, transform=cb.ax.transAxes))
        for rect in cb.ax.patches:
            rect.set_hatch(hatch)
            rect.set_linewidth(hatch_linewidth)
            rect.set_edgecolor(hatch_colors)
    
    cb.ax.set_xticks([], minor=True)
    cb.ax.set_yticks([], minor=True)
    
    return cb
    
    
def check_data(lon, lat, arr, varname='default'):
    """
    检查并处理经度 (lon)、纬度 (lat) 和数据 (arr) 数组的一致性。
    - 如果 arr 为 None 或形状不匹配，返回 None, None, None。
    - 允许输入的 lon 和 lat 为 1D 数组或 2D 网格。
    """
    if isinstance(arr, dict):
        arr = arr.pop('data', None)
    
    if arr is None:
        return None
    
    if not (isinstance(arr, np.ndarray) and arr.ndim == 2):
        print(f"[ERROR] 数据 {varname} 的维度不正确: {arr.ndim}维")
        return None
    
    # 处理 lon 和 lat 为 1D 数组的情况
    if lon.ndim == 1 and lat.ndim == 1:
        if arr.shape == (len(lat), len(lon)):
            return arr
        elif arr.shape == (len(lon), len(lat)):
            return arr.transpose((1, 0))
        else:
            print(f"[ERROR] 数据 {varname} 的形状与经纬度不匹配: lon={lon.shape}, lat={lat.shape}, arr={arr.shape}")
            return None
    
    elif lon.ndim == 2 and lat.ndim == 2:
        if lon.shape == arr.shape and lat.shape == arr.shape:
            return arr
        else:
            arr_T = arr.transpose((1, 0))
            if lon.shape == arr_T.shape and lat.shape == arr_T.shape:
                return arr_T
        
        print(f"[ERROR] 数据 {varname} 的形状与经纬度不匹配: lon={lon.shape}, lat={lat.shape}, arr={arr.shape}")
        return None
    
    else:
        print(f"[ERROR] 经纬度数据的维度不符合要求: lon={lon.ndim}, lat={lat.ndim}")
        return None
    
    
def smooth_data(arr, sigma=None):
    """
    检查并处理经度 (lon)、纬度 (lat) 和数据 (arr) 数组的一致性。
    - 如果 arr 为 None 或形状不匹配，返回 None, None, None。
    - 允许输入的 lon 和 lat 为 1D 数组或 2D 网格。
    """
    if isinstance(arr, dict):
        arr = arr.pop('data', None)
    
    if isinstance(arr, xr.DataArray):
        arr = arr.values
    
    if arr is None:
        return None
    
    if sigma is None:
        return arr
    
    if not (isinstance(arr, np.ndarray) and arr.ndim == 2):
        print(f"[ERROR] 数据的维度不正确: {arr.ndim}维")
        return None
    
    arr = gaussian_filter(arr, sigma=sigma)
    
    return arr
