# -*- encoding: utf-8 -*-
'''
Created on 2024/11/06 16:04:11

@author: BOJUN WANG
'''
#%%
import warnings
import datetime
import os
import cnmaps
from cnmaps.drawing import _make_clip_path
import copy
import numpy as np
import pandas as pd
import geopandas as gpd
from typing import Union, Iterable
from matplotlib import cm
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.dates as mdates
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
from scipy.ndimage import gaussian_filter
import sklearn.metrics as metrics

from .plot_params import *
from .plot_functions import get_kwargs_contourf, get_kwargs_colorbar, get_kwargs_imshow
from .plot_functions import get_title, get_cnmaps, get_shape, get_lines, check_data, smooth_data
from .plot_functions import add_cnmaps, add_init_time, add_colorbar, add_colorbar_from_contourf, add_lines
from .plot_functions import clip_collections, clip_contourfs, clip_geometry
from .plot_config import hatches, hatch_colors, hatch_colors_vapor, hatch_linewidth, get_outpath
from .plot_functions import add_text_gdf_names, add_lands_cover

#%%
# 根据时间间隔、经纬度范围、投影方式等，生成基础图类
class Plotter(object):
    def __init__(
        self, 
        region, region_level=1, region_path=None, 
        line_path=None, river_path=None, 
        interval=24, 
        **kwargs
    ):
        self.interval = interval
        self.region = region
        self.region_level = region_level
        
        region_level_ZH: str = {0:"国家", 1:"省/直辖市", 2:"市", 3:"区/县"}.get(region_level, None)
        if region_path is None:
            region_name_column = region_level_ZH
        else:
            region_name_column = "NAME"
        
        self.kwargs_cnmaps: dict = {}
        self.border: gpd.GeoDataFrame
        self.line: gpd.GeoDataFrame
        self.river: Union[gpd.GeoDataFrame, list[gpd.GeoDataFrame]]
        
        self.extent: list
        self.dpi: int = kwargs.pop('dpi', 600)
        self.proj: ccrs.Projection = kwargs.get('proj', ccrs.PlateCarree())
        self.ticker: bool = kwargs.pop('ticker', True)
        self.quiver_skip: int = kwargs.pop('quiver_skip', 3)
        self.smooth: int = kwargs.pop('smooth', None)
        # self.smooth_contour: int = kwargs.pop('smooth_contour', 15)
        self.smooth_contour: int = kwargs.pop('smooth_contour', self.smooth)
        self.smooth_vapor: int = kwargs.pop('smooth_vapor', self.smooth_contour)
        self.smooth_jet: int = kwargs.pop('smooth_jet', self.smooth_contour)
        self.hatches: str = kwargs.pop('hatches', hatches)
        self.hatch_colors: str = kwargs.pop('hatch_colors', hatch_colors)
        self.hatch_colors_vapor: str = kwargs.pop('hatch_colors_vapor', hatch_colors_vapor)
        self.hatch_linewidth: str = kwargs.pop('hatch_linewidth', hatch_linewidth)
        self.init_time = kwargs.pop('init_time', None)
        self.draw_border = kwargs.pop('draw_border', True)
        self.draw_border_name = kwargs.pop('draw_border_name', False)
        self.border_name_column = kwargs.pop('border_name_column', region_name_column)
        self.draw_subborder = kwargs.pop('draw_subborder', True)
        self.draw_subborder_name = kwargs.pop('draw_subborder_name', True)
        self.clip_border = kwargs.pop('clip_border', True)
        self.draw_line = kwargs.pop('draw_line', False)
        self.line_colors = kwargs.pop('line_colors', ['#253494', '#0000F6', '#D53E4F', '#F46D43', '#4D4D4D'])
        self.line_linewidths = kwargs.pop('line_linewidths', [1.0, 1.0, 0.75, 0.75, 0.5])
        self.line_labels = kwargs.pop('line_labels', [])
        self.draw_river = kwargs.pop('draw_river', False)
        self.river_colors = kwargs.pop('river_colors', ['r', 'b', 'b'])
        self.river_linewidths = kwargs.pop('river_linewidths', [1.0, 0.8, 0.5])
        self.river_labels = kwargs.pop('river_labels', [])
        self.draw_lands_type = kwargs.pop('draw_lands_type', False)
        self.draw_coastline = kwargs.pop('draw_coastline', False)
        self.draw_colorbar = kwargs.pop('draw_colorbar', True)
        self.show_fig = kwargs.pop('show_fig', False)
        self.save_fig = kwargs.pop('save_fig', True)
        self.close_fig = kwargs.pop('save_fig', True)
        
        self.colorbar_position = kwargs.pop('colorbar_position', [0.01, 0.0, 0.02, 1.0])  # 默认 x 轴右侧 0.01, 垂直居中, 宽 0.02px , 高 1.0 height
        
        self.__get_kwargs_cnmaps__()
        self.__get_border__(region_path)
        self.extent = kwargs.pop('extent', None)
        self.__get_extent__()
        self.__get_proj__()
        
        self.line = self.get_lines(line_path)
        self.river = self.get_lines(river_path)
        
        self.kwargs: dict = copy.deepcopy(kwargs)
        pass
    
    def __get_kwargs_cnmaps__(self):
        
        # string -> list
        if isinstance(self.region, list):
            region = self.region
        elif isinstance(self.region, str):
            region = self.region.split("-")
        else:
            region = [self.region]
        
        if self.region_level == 1:
            self.kwargs_cnmaps['province'] = region
            self.kwargs_cnmaps['level'] = '省'
        elif self.region_level == 2:
            self.kwargs_cnmaps['city'] = region
            self.kwargs_cnmaps['level'] = '市'
        elif self.region_level == 3:
            self.kwargs_cnmaps['district'] = region
            self.kwargs_cnmaps['level'] = '区县'
        else: 
            pass
    
    def __get_extent__(self):
        
        if not self.extent:
            minx, miny, maxx, maxy = zip(*self.border['geometry'].apply(lambda geom: geom.bounds))
            lon_min = np.nanmin(minx)
            lon_max = np.nanmax(maxx)
            lat_min = np.nanmin(miny)
            lat_max = np.nanmax(maxy)
            lon_extent = lon_max - lon_min
            lat_extent = lat_max - lat_min
            lon_min = lon_min - 0.12 * lon_extent
            lon_max = lon_max + 0.12 * lon_extent
            lat_min = lat_min - 0.12 * lat_extent
            lat_max = lat_max + 0.12 * lat_extent
            self.extent = [lon_min, lon_max, lat_min, lat_max]
        
        # else:
        #     lon_min, lon_max, lat_min, lat_max = self.extent
        
        # lon_center = (lon_min + lon_max) / 2
        # lat_center = (lat_min + lat_max) / 2
        # self.cpoint = [lon_center, lat_center]
        
        # lon_rep = self.border.loc[0, 'geometry'].representative_point().x
        # lat_rep = self.border.loc[0, 'geometry'].representative_point().y
        # self.rpoint = [lon_rep, lat_rep]
        
        return
    
    def __get_proj__(self):
        
        if isinstance(self.proj, ccrs.Projection):
            return
        
        elif isinstance(self.proj, str):
            lon_min, lon_max, lat_min, lat_max = self.extent
            central_longitude = ( lon_min + lon_max ) / 2
            central_latitude  = ( lat_min + lat_max ) / 2
            standard_parallels = (lat_min, lat_max)
            if self.proj.lower() == 'lambert':
                # self.proj = ccrs.LambertConformal(central_longitude, central_latitude, standard_parallels=standard_parallels)
                self.proj = ccrs.LambertConformal(central_longitude, central_latitude)
            elif self.proj.lower() == 'lambert_china':
                # self.proj = ccrs.LambertConformal(central_longitude, central_latitude, standard_parallels=(16, 54))
                self.proj = ccrs.LambertConformal(105, 35, standard_parallels=(25, 47))
                # self.extent = [73, 136, 14, 54]
            else:
                self.proj = ccrs.PlateCarree()
            
            return
        
        self.proj = ccrs.PlateCarree()
    
    def __get_cnmaps__(self):
        return get_cnmaps(**self.kwargs_cnmaps)
    
    def get_shape(self, shp_path):
        return get_shape(shp_path=shp_path)
    
    def get_lines(self, shp_path):
        return get_lines(shp_path=shp_path)
    
    def __get_border__(self, shp_path):
        try:
            gdf = self.get_shape(shp_path)
            
            if gdf is None:
                gdf = self.__get_cnmaps__()
            
            self.border = gdf
            return None
        
        except Exception as e:
            print(f"[ERROR] 处理 `self.border` 出错: {e}")
            return None
    
    def clip_geometry(self, geom:gpd.GeoSeries):
        return clip_geometry(border=self.border, geom=geom)
    
    def set_basemap(self, ax, proj):
        ax.set_extent(self.extent, ccrs.PlateCarree())
        # # 去除边框
        # for spine in ax.spines.values():
        #     spine.set_visible(False)
        if (self.ticker is True) and (isinstance(proj, ccrs.PlateCarree)):
            ax.set_xticks(np.arange(np.ceil(self.extent[0]), self.extent[1], 2), crs=ccrs.PlateCarree())
            ax.set_yticks(np.arange(np.ceil(self.extent[2]), self.extent[3], 2), crs=ccrs.PlateCarree())
            lon_formatter = LongitudeFormatter(zero_direction_label=False)
            lat_formatter = LatitudeFormatter()
            ax.xaxis.set_major_formatter(lon_formatter)
            ax.yaxis.set_major_formatter(lat_formatter)
            pass
        
        if self.draw_coastline is True:
            ax.add_feature(cfeature.COASTLINE.with_scale('50m'), linewidth=0.5, edgecolor='grey', zorder=5)
            ax.add_feature(cfeature.OCEAN.with_scale('50m'), edgecolor='none', facecolor='#E6FFFF', zorder=1)
        
        return None
    
    def add_border_name(self, ax, border=None, col_NAME=None):
        
        if col_NAME is None:
            col_NAME = self.border_name_column
        
        if border is None:
            border = self.border
        
        add_text_gdf_names(ax, border, col_NAME)
    
    def add_border(self, ax, clip=True):
        
        kwargs_cfeature = dict(crs=ccrs.PlateCarree(), fc='none', ec='k', lw=1.0)
        
        if self.border is None:
            return None
        
        # 绘制行政边界 zorder=7
        border_feature = cfeature.ShapelyFeature(self.border.geometry, **kwargs_cfeature)
        add = ax.add_feature(border_feature, zorder=7)
        
        if self.draw_border_name:
            self.add_border_name(ax, border=self.border, col_NAME=self.border_name_column)
        
        if self.draw_subborder is False:
            return add
        
        if isinstance(self.region, list):
            region = self.region
        elif isinstance(self.region, str):
            region = self.region.split("-")
        else:
            region = [self.region]
        
        region_level = self.region_level
        draw_name = self.draw_subborder_name
        
        for name in region:
            # 添加子边界 zorder=5
            if region_level == 0:
                # 国家级行政边界 添加 省级子边界
                sub_kw = copy.deepcopy(self.kwargs_cnmaps)
                sub_kw.update(level='省')
                self.add_cnmaps(ax=ax, cnmaps_kw=sub_kw, clip=clip, lw=0.5, name=draw_name)
            
            elif region_level == 1:
                # 省级行政边界 添加 市级子边界
                if (name.endswith('市')) or (name.endswith('行政区')):
                    pass
                
                elif name in ['海南省']:
                    # 海南省只画城市边界，不写具体城市名
                    sub_kw = copy.deepcopy(self.kwargs_cnmaps)
                    sub_kw.update(level='市', province=name)
                    self.add_cnmaps(ax=ax, cnmaps_kw=sub_kw, clip=clip, lw=0.5, name=False)
                
                else:
                    # 省画城市边界和城市名
                    sub_kw = copy.deepcopy(self.kwargs_cnmaps)
                    sub_kw.update(level='市', province=name)
                    self.add_cnmaps(ax=ax, cnmaps_kw=sub_kw, clip=clip, lw=0.5, name=draw_name)
            
            elif region_level==2:
                # 市行政边界 添加 区县级子边界
                sub_kw = copy.deepcopy(self.kwargs_cnmaps)
                sub_kw.update(level='区县', city=name)
                self.add_cnmaps(ax=ax, cnmaps_kw=sub_kw, clip=clip, lw=0.5, name=draw_name)
            
            else: 
                break
        
        return add
    
    def add_cnmaps(self, ax, cnmaps_kw: dict = {}, name=False, clip=True, **kwargs):
        return add_cnmaps(ax=ax, cnmaps_kw=cnmaps_kw, name=name, border=self.border, clip=clip, **kwargs)
    
    def add_river(self, ax, clip=False):
        legends = add_lines(ax, self.river, self.river_colors, self.river_linewidths, self.river_labels, self.border, clip=clip)
        if legends is not None:
            ax.legend(
                handles=[handle for handle,_ in legends],
                labels=[label for _, label in legends], 
                loc = 'upper right', ncol=1, fontsize=10, frameon=False, 
                title = '河流', alignment='left', 
            )
        return None
    
    def add_line(self, ax, clip=False):
        legends = add_lines(ax, self.line, self.line_colors, self.line_linewidths, self.line_labels, self.border, clip=clip)
        if legends is not None:
            ax.legend(
                handles=[handle for handle,_ in legends],
                labels=[label for _, label in legends], 
                loc='lower right', ncol=1, fontsize=10, frameon=False, 
                title='输电线路', alignment='left', 
            )
        return None
    
    def add_init_time(self, ax, init_time, kw_fonts={}):
        return add_init_time(ax=ax, init_time=init_time, kw_fonts=kw_fonts)
    
    def clip_contourfs(self, ax, cf):
        return clip_contourfs(ax=ax, cf=cf, border=self.border)
    
    def clip_collections(self, ax):
        return clip_collections(ax=ax, border=self.border)
    
    def add_lands_cover(self, ax, lands_type):
        return add_lands_cover(ax, lands_type)
    
    def add_colorbar_from_contourf(self, fig, ax, cf, varname, interval, x0=None, y0=None, width=None, height=None, kw_fonts={}):
        if x0 is None:
            x0 = ax.get_position().x1 + self.colorbar_position[0]
        if y0 is None:
            y0 = ax.get_position().y0 + (1-self.colorbar_position[3]) * ax.get_position().height / 2 + self.colorbar_position[1]
        if width is None:
            width = self.colorbar_position[2]
        if height is None:
            height = ax.get_position().height * self.colorbar_position[3]
        return add_colorbar_from_contourf(fig, ax, cf, varname, x0, y0, width, height, kw_fonts, interval)
    
    def add_colorbar(self, fig, ax, varname, interval, cf=None, x0=None, y0=None, width=None, height=None, kw_fonts={}):
        if x0 is None:
            x0 = ax.get_position().x1 + self.colorbar_position[0]
        if y0 is None:
            y0 = ax.get_position().y0 + (1-self.colorbar_position[3]) * ax.get_position().height / 2 + self.colorbar_position[1]
        if width is None:
            width = self.colorbar_position[2]
        if height is None:
            height = ax.get_position().height * self.colorbar_position[3]
        return add_colorbar(fig, ax, varname, cf, x0, y0, width, height, kw_fonts, interval)
    
    def check_data(self, lon, lat, arr, varname):
        """
        检查并处理经度 (lon)、纬度 (lat) 和数据 (arr) 数组的一致性。
        - 如果 arr 为 None 或形状不匹配，返回 None, None, None。
        - 允许输入的 lon 和 lat 为 1D 数组或 2D 网格。
        """
        return check_data(lon=lon, lat=lat, arr=arr, varname=varname)
    
    def smooth_data(self, arr, sigma):
        return smooth_data(arr, sigma)
    
    def plot_contourf(
        self, 
        lon, lat, data, varname, 
        title=None, 
        outpath=None, 
        dpi=None,
        proj=None,
        snow=None,
        sleet=None,
        uwind=None,
        vwind=None,
        quiver_kw=dict(),
        contour=None,
        contour_kw=dict(),
        contour2=None,
        contour2_kw=dict(),
        vapor=None,
        vapor_kw=dict(),
        jet=None,
        jet_kw=dict(),
        **kwargs
    ):
        warnings.filterwarnings('ignore')
        
        # 0. 参数设置
        # 全局参数设置
        dpi = dpi if dpi is not None else self.dpi
        proj = proj if proj is not None else self.proj
        interval = kwargs.pop('interval', self.interval)
        draw_border = kwargs.pop('draw_border', self.draw_border)
        draw_river = kwargs.pop('draw_river', self.draw_river)
        draw_line = kwargs.pop('draw_line', self.draw_line)
        draw_lands_type = kwargs.pop('draw_lands_type', self.draw_lands_type)
        draw_colorbar = kwargs.pop('draw_colorbar', self.draw_colorbar)
        init_time = kwargs.pop('init_time', self.init_time)
        clip_border = kwargs.pop('clip_border', self.clip_border)
        show_fig = kwargs.pop('show_fig', self.show_fig)
        save_fig = kwargs.pop('show_fig', self.save_fig)
        close_fig = kwargs.pop('close_fig', self.close_fig)
        smooth = kwargs.pop("smooth", self.smooth)
        
        # 图层-填色 : 参数设置
        kwargs_contourf = get_kwargs_contourf(varname, interval)
        kwargs_contourf.update(kwargs)
        # 图层-雪 : 参数设置
        kwargs_snow = get_kwargs_contourf('snow', interval)
        # 图层-雨夹雪// ： 参数设置
        kwargs_sleet = get_kwargs_contourf('sleet', interval)
        kwargs_sleet.pop('hatch_colors', None)
        hatch_colors = kwargs.pop('hatch_colors', self.hatch_colors)
        # 图层-矢量 : 参数设置
        kwargs_quiver = dict(
            transform=ccrs.PlateCarree(), 
            length=4, barbcolor='b', barb_increments={'half':2, 'full':4, 'flag':20}, 
            sizes=dict(emptybarb=0.01), linewidth=0.5, fill_empty=False )
        kwargs_quiver.update(quiver_kw)
        skip = kwargs_quiver.pop('skip', self.quiver_skip)
        # 图层-等值线 : 参数设置
        kwargs_contour_default = dict(colors='b', linewidths=1.0, transform=ccrs.PlateCarree(), clabel_kw={'inline':True, 'inline_spacing':10}, )
        kwargs_contour = copy.deepcopy(kwargs_contour_default)
        kwargs_contour.update(contour_kw)
        kwargs_contour_label = kwargs_contour.pop('clabel_kw', dict())
        smooth_contour = kwargs_contour.pop('smooth', self.smooth_contour)
        # 图层-等值线2 : 参数设置
        kwargs_contour2 = copy.deepcopy(kwargs_contour)
        kwargs_contour2.update(contour2_kw)
        kwargs_contour2_label = kwargs_contour2.pop('clabel_kw', kwargs_contour_label)
        smooth_contour2 = kwargs_contour2.pop('smooth', smooth_contour)
        # 图层-水汽界线 // : 参数设置
        kwargs_vapor = get_kwargs_contourf('vapor')
        kwargs_vapor.update(vapor_kw)
        hatch_colors_vapor = kwargs_vapor.pop('hatch_colors', self.hatch_colors_vapor)
        smooth_vapor = kwargs_vapor.pop('smooth', self.smooth_vapor)
        # 图层-急流覆盖 : 参数设置
        kwargs_jet = get_kwargs_contourf('jet')
        kwargs_jet.update(jet_kw)
        smooth_jet = kwargs_jet.pop('smooth', self.smooth_jet)
        
        # 1. 数据形状控制
        data = self.check_data(lon, lat, data, 'contourf')
        snow = self.check_data(lon, lat, snow, 'snow')
        sleet = self.check_data(lon, lat, sleet, 'sleet')
        uwind = self.check_data(lon, lat, uwind, 'uwind')
        vwind = self.check_data(lon, lat, vwind, 'vwind')
        vapor = self.check_data(lon, lat, vapor, 'vapor')
        jet = self.check_data(lon, lat, jet, 'jet')
        contour = self.check_data(lon, lat, contour, 'contour')
        contour2 = self.check_data(lon, lat, contour2, 'contour2')
        
        # 2.数据平滑处理
        data = self.smooth_data(data, sigma=smooth)
        snow = self.smooth_data(snow, sigma=smooth)
        sleet = self.smooth_data(sleet, sigma=smooth)
        # uwind = self.smooth_data(uwind, sigma=smooth)
        # vwind = self.smooth_data(vwind, sigma=smooth)
        vapor = self.smooth_data(vapor, sigma=smooth_vapor)
        jet = self.smooth_data(jet, sigma=smooth_jet)
        contour = self.smooth_data(contour, sigma=smooth_contour)
        contour2 = self.smooth_data(contour2, sigma=smooth_contour2)
        
        # 1. 创建图
        fig_ratio = (self.extent[1]-self.extent[0]) / (self.extent[-1]-self.extent[-2])  # 长:宽
        fig = plt.figure(figsize=(8, 8/fig_ratio), dpi=dpi)
        ax = fig.add_axes([0.1, 0.1, 0.8, 0.8], projection=proj)
        
        # 2. 绘制基础地图
        self.set_basemap(ax, proj)
        
        # 3. 绘制填色 contourf
        if data  is not None: ax.contourf(lon, lat, data, zorder=1, **kwargs_contourf)
        if sleet is not None:
            cf_sleet = ax.contourf(lon, lat, sleet, zorder=2, **kwargs_sleet)
            for collection in cf_sleet.collections:
                collection.set_edgecolor(hatch_colors)
                collection.set_linewidth(0)
        if snow  is not None: ax.contourf(lon, lat, snow, zorder=3, **kwargs_snow)
        if vapor is not None:
            cf_vapor = ax.contourf(lon, lat, vapor, zorder=4, **kwargs_vapor)
            for collection in cf_vapor.collections:
                collection.set_edgecolor(hatch_colors_vapor)
                collection.set_linewidth(1.25)
        if jet   is not None: ax.contourf(lon, lat, jet, zorder=1, **kwargs_jet)
        
        # 4. 绘制等值线 contour
        if contour is not None:
            cs = ax.contour(lon, lat, contour, zorder=4, **kwargs_contour)
            ax.clabel(cs, cs.levels, **kwargs_contour_label)
        if contour2 is not None:
            cs2 = ax.contour(lon, lat, contour2, zorder=4, **kwargs_contour2)
            ax.clabel(cs2, cs2.levels, **kwargs_contour2_label)
        
        # 5. 绘制矢量 quiver
        if uwind is not None and vwind is not None:
            uwind_skip = uwind[(slice(None, None, skip), slice(None, None, skip))] # 重采样
            vwind_skip = vwind[(slice(None, None, skip), slice(None, None, skip))]
            if lon.ndim == 2 and lat.ndim == 2:
                lon_skip = lon[(slice(None, None, skip), slice(None, None, skip))]
                lat_skip = lat[(slice(None, None, skip), slice(None, None, skip))]
                ax.barbs(lon_skip, lat_skip, uwind_skip, vwind_skip, zorder=5, **kwargs_quiver)
            elif lon.ndim == 1 and lat.ndim == 1:
                lon_skip = lon[::skip]
                lat_skip = lat[::skip]
            ax.barbs(lon_skip, lat_skip, uwind_skip, vwind_skip, zorder=5, **kwargs_quiver)
        
        # 6. 绘制土壤类型
        if draw_lands_type:
            self.add_lands_cover(ax, draw_lands_type)
        # 6. 增加矢量
        if draw_river:
            self.add_river(ax, clip=False)
        if draw_line:
            self.add_line(ax, clip=False)
        if draw_border:
            self.add_border(ax, clip=clip_border)
        
        # 7. 裁剪边界
        if clip_border:
            self.clip_collections(ax)
        
        # 8. 增加标题
        title = title or get_title(region=self.region, var=varname)
        ax.set_title(title, y=1.0, loc='center')
        
        # 9. 增加发布时间文字
        self.add_init_time(ax, init_time, kw_fonts={'fontsize': 10})
        
        # 10. 调整图片
        fig.tight_layout()
        
        # 11. 增加色带
        if draw_colorbar:
            self.add_colorbar(fig, ax, varname, interval=interval)
            if not (snow is None and sleet is None):
                x0 = ax.get_position().x0 + 0.01
                y0 = ax.get_position().y0 + 0.01
                width = 0.02
                height = ax.get_position().height * 0.3
                
                # 判断是否属于特定地区并调整位置
                regions_with_adjusted_position = [
                    '北京市', '上海市', '天津市', '重庆市', '河北省', '山东省', '浙江省', 
                    '福建省', '台湾省', '广东省', '江西省', '山西省', '陕西省', '青海省', 
                    '香港特别行政区', '新疆维吾尔自治区', '内蒙古自治区'
                ]
                if self.region in regions_with_adjusted_position:
                    x0 = ax.get_position().x1 - 0.19
                self.add_colorbar(fig, ax, 'snow', interval=interval, x0=x0, y0=y0, width=width, height=height, kw_fonts={'fontsize': 10})
                x0 = x0 + 0.10
                self.add_colorbar(fig, ax, 'sleet', interval=interval, x0=x0, y0=y0, width=width, height=height, kw_fonts={'fontsize': 10})
        
        if ((data is None) and (contour is None) and
            (snow is None) and (sleet is None) and 
            (uwind is None) and (vwind is None) 
        ):
            print(f'[WARNING] {title} 绘图数据为空')
            save_fig = False
        
        if save_fig:
            outpath = outpath or get_outpath(region=self.region, var=varname, filetype='png')
            outdir, filename = os.path.split(outpath)
            if outdir: os.makedirs(outdir, exist_ok=True)
            plt.savefig(outpath, transparent=False, format='png', dpi=dpi)
            plt.close()
            print(f"绘制完成 {title} \t -> {outpath}")
        else:
            print(f"绘制完成 {title}")
        
        if show_fig:
            plt.show()
        
        if close_fig:
            plt.close()
        
        return fig, ax
    
    def plot_imshow(
        self, 
        lon, lat, data, varname, 
        title=None, 
        outpath=None, 
        dpi=None,
        proj=None,
        snow=None,
        sleet=None,
        uwind=None,
        vwind=None,
        quiver_kw=dict(),
        contour=None,
        contour_kw=dict(),
        contour2=None,
        contour2_kw=dict(),
        vapor=None,
        vapor_kw=dict(),
        jet=None,
        jet_kw=dict(),
        **kwargs
    ):
        warnings.filterwarnings('ignore')
        
        # 0. 参数设置
        dpi  = dpi if dpi is not None else self.dpi
        proj = proj if proj is not None else self.proj
        interval = kwargs.pop('interval', self.interval)
        draw_border = kwargs.pop('draw_border', self.draw_border)
        draw_river = kwargs.pop('draw_river', self.draw_river)
        draw_line = kwargs.pop('draw_line', self.draw_line)
        draw_lands_type = kwargs.pop('draw_lands_type', self.draw_lands_type)
        draw_colorbar = kwargs.pop('draw_colorbar', self.draw_colorbar)
        init_time = kwargs.pop('init_time', self.init_time)
        clip_border = kwargs.pop('clip_border', self.clip_border)
        show_fig = kwargs.pop('show_fig', self.show_fig)
        save_fig = kwargs.pop('show_fig', self.save_fig)
        close_fig = kwargs.pop('close_fig', self.close_fig)
        smooth = kwargs.pop("smooth", self.smooth)
        
        # 图层-填色 : 参数设置
        kwargs_imshow = get_kwargs_imshow(varname, interval)
        kwargs_imshow.update(kwargs)
        # 图层-雪 : 参数设置
        kwargs_snow = get_kwargs_imshow('snow', interval)
        # 图层-雨夹雪// ： 参数设置
        kwargs_sleet = get_kwargs_contourf('sleet', interval)
        kwargs_sleet.pop('hatch_colors', None)
        hatch_colors = kwargs.pop('hatch_colors', self.hatch_colors)
        # 图层-矢量 : 参数设置
        kwargs_quiver = dict(
            transform=ccrs.PlateCarree(), 
            length=4, barbcolor='b', barb_increments={'half':2, 'full':4, 'flag':20}, 
            sizes=dict(emptybarb=0.01), linewidth=0.5, fill_empty=False )
        kwargs_quiver.update(quiver_kw)
        skip = kwargs_quiver.pop('skip', self.quiver_skip)
        # 图层-等值线 : 参数设置
        kwargs_contour_default = dict(colors='b', linewidths=1.0, transform=ccrs.PlateCarree(), clabel_kw={'inline':True, 'inline_spacing':10}, )
        kwargs_contour = copy.deepcopy(kwargs_contour_default)
        kwargs_contour.update(contour_kw)
        kwargs_contour_label = kwargs_contour.pop('clabel_kw', dict())
        smooth_contour = kwargs_contour.pop('smooth', self.smooth_contour)
        # 图层-等值线2 : 参数设置
        kwargs_contour2 = copy.deepcopy(kwargs_contour)
        kwargs_contour2.update(contour2_kw)
        kwargs_contour2_label = kwargs_contour2.pop('clabel_kw', kwargs_contour_label)
        smooth_contour2 = kwargs_contour2.pop('smooth', smooth_contour)
        # 图层-水汽界线 // : 参数设置
        kwargs_vapor = get_kwargs_contourf('vapor')
        kwargs_vapor.update(vapor_kw)
        hatch_colors_vapor = kwargs_vapor.pop('hatch_colors', self.hatch_colors_vapor)
        smooth_vapor = kwargs_vapor.pop('smooth', self.smooth_vapor)
        # 图层-急流覆盖 : 参数设置
        kwargs_jet = get_kwargs_imshow('jet')
        kwargs_jet.update(jet_kw)
        smooth_jet = kwargs_jet.pop('smooth', self.smooth_jet)
        
        # 1. 数据形状控制
        data = self.check_data(lon, lat, data, 'contourf')
        snow = self.check_data(lon, lat, snow, 'snow')
        sleet = self.check_data(lon, lat, sleet, 'sleet')
        uwind = self.check_data(lon, lat, uwind, 'uwind')
        vwind = self.check_data(lon, lat, vwind, 'vwind')
        vapor = self.check_data(lon, lat, vapor, 'vapor')
        jet = self.check_data(lon, lat, jet, 'jet')
        contour = self.check_data(lon, lat, contour, 'contour')
        contour2 = self.check_data(lon, lat, contour2, 'contour2')
        
        # 2.数据平滑处理
        # data = self.smooth_data(data, sigma=smooth)
        # snow = self.smooth_data(snow, sigma=smooth)
        sleet = self.smooth_data(sleet, sigma=smooth)
        # uwind = self.smooth_data(uwind, sigma=smooth)
        # vwind = self.smooth_data(vwind, sigma=smooth)
        vapor = self.smooth_data(vapor, sigma=smooth_vapor)
        # jet = self.smooth_data(jet, sigma=smooth_jet)
        contour = self.smooth_data(contour, sigma=smooth_contour)
        contour2 = self.smooth_data(contour2, sigma=smooth_contour2)
        
        # 1. 创建图
        fig_ratio = (self.extent[1]-self.extent[0]) / (self.extent[-1]-self.extent[-2])  # 长:宽
        fig = plt.figure(figsize=(8, 8/fig_ratio), dpi=dpi)
        ax = fig.add_axes([0.1, 0.1, 0.8, 0.8], projection=proj)
        
        # 2. 绘制基础地图
        self.set_basemap(ax, proj)
        
        # 3. 绘制填色 contourf
        if data  is not None: ax.pcolormesh(lon, lat, data, zorder=1, **kwargs_imshow)
        if sleet is not None:
            cf_sleet = ax.contourf(lon, lat, sleet, zorder=2, **kwargs_sleet)
            for collection in cf_sleet.collections:
                collection.set_edgecolor(hatch_colors)
                collection.set_linewidth(0)
        if snow  is not None: ax.pcolormesh(lon, lat, snow, zorder=3, **kwargs_snow)
        if vapor is not None:
            cf_vapor = ax.contourf(lon, lat, vapor, zorder=4, **kwargs_vapor)
            for collection in cf_vapor.collections:
                collection.set_edgecolor(hatch_colors_vapor)
                collection.set_linewidth(1.25)
        if jet   is not None: ax.pcolormesh(lon, lat, jet, zorder=1, **kwargs_jet)
        
        # 4. 绘制等值线 contour
        if contour is not None:
            cs = ax.contour(lon, lat, contour, zorder=4, **kwargs_contour)
            ax.clabel(cs, cs.levels, **kwargs_contour_label)
        if contour2 is not None:
            cs2 = ax.contour(lon, lat, contour2, zorder=4, **kwargs_contour2)
            ax.clabel(cs2, cs2.levels, **kwargs_contour2_label)
        
        # 5. 绘制矢量 quiver
        if uwind is not None and vwind is not None:
            uwind_skip = uwind[(slice(None, None, skip), slice(None, None, skip))] # 重采样
            vwind_skip = vwind[(slice(None, None, skip), slice(None, None, skip))]
            if lon.ndim == 2 and lat.ndim == 2:
                lon_skip = lon[(slice(None, None, skip), slice(None, None, skip))]
                lat_skip = lat[(slice(None, None, skip), slice(None, None, skip))]
                ax.barbs(lon_skip, lat_skip, uwind_skip, vwind_skip, zorder=5, **kwargs_quiver)
            elif lon.ndim == 1 and lat.ndim == 1:
                lon_skip = lon[::skip]
                lat_skip = lat[::skip]
            ax.barbs(lon_skip, lat_skip, uwind_skip, vwind_skip, zorder=5, **kwargs_quiver)
        
        # 6. 绘制土壤类型
        if draw_lands_type:
            self.add_lands_cover(ax, draw_lands_type)
        # 6. 增加矢量
        if draw_river:
            self.add_river(ax, clip=False)
        if draw_line:
            self.add_line(ax, clip=False)
        if draw_border:
            self.add_border(ax, clip=clip_border)
        
        # 7. 裁剪边界
        if clip_border:
            self.clip_collections(ax)
        
        # 8. 增加标题
        title = title or get_title(region=self.region, var=varname)
        ax.set_title(title, y=1.0, loc='center')
        
        # 9. 增加发布时间文字
        self.add_init_time(ax, init_time, kw_fonts={'fontsize': 10})
        
        # 10. 调整图片
        fig.tight_layout()
        
        # 11. 增加色带
        if draw_colorbar:
            self.add_colorbar(fig, ax, varname, interval=interval)
            if not (snow is None and sleet is None):
                x0 = ax.get_position().x0 + 0.01
                y0 = ax.get_position().y0 + 0.01
                width = 0.02
                height = ax.get_position().height * 0.3
                
                # 判断是否属于特定地区并调整位置
                regions_with_adjusted_position = [
                    '北京市', '上海市', '天津市', '重庆市', '河北省', '山东省', '浙江省', 
                    '福建省', '台湾省', '广东省', '江西省', '山西省', '陕西省', '青海省', 
                    '香港特别行政区', '新疆维吾尔自治区', '内蒙古自治区'
                ]
                if self.region in regions_with_adjusted_position:
                    x0 = ax.get_position().x1 - 0.19
                self.add_colorbar(fig, ax, 'snow', interval=interval, x0=x0, y0=y0, width=width, height=height, kw_fonts={'fontsize': 10})
                x0 = x0 + 0.10
                self.add_colorbar(fig, ax, 'sleet', interval=interval, x0=x0, y0=y0, width=width, height=height, kw_fonts={'fontsize': 10})
        
        if ((data is None) and (contour is None) and
            (snow is None) and (sleet is None) and 
            (uwind is None) and (vwind is None) 
        ):
            print(f'[WARNING] {title} 绘图数据为空')
            save_fig = False
        
        if save_fig:
            outpath = outpath or get_outpath(region=self.region, var=varname, filetype='png')
            outdir, filename = os.path.split(outpath)
            if outdir: os.makedirs(outdir, exist_ok=True)
            plt.savefig(outpath, transparent=False, format='png', dpi=dpi)
            plt.close()
            print(f"绘制完成 {title} \t -> {outpath}")
        else:
            print(f"绘制完成 {title}")
        
        if show_fig:
            plt.show()
        
        if close_fig:
            plt.close()
        
        return fig, ax
    
    
    def plot_contourf_simple(
        self, 
        lon, lat, data, varname, 
        outpath=None, 
        dpi=None,
        proj=None,
        snow=None,
        sleet=None,
        uwind=None,
        vwind=None,
        quiver_kw=dict(),
        contour=None,
        contour_kw=dict(),
        contour2=None,
        contour2_kw=dict(),
        vapor=None,
        vapor_kw=dict(),
        jet=None,
        jet_kw=dict(),
        **kwargs
    ):
        warnings.filterwarnings('ignore')
        
        # 0. 参数设置
        dpi  = dpi if dpi is not None else self.dpi
        proj = proj if proj is not None else self.proj
        
        interval = kwargs.pop('interval', self.interval)
        clip_border = kwargs.pop('clip_border', self.clip_border)
        show_fig = kwargs.pop('show_fig', self.show_fig)
        save_fig = kwargs.pop('show_fig', self.save_fig)
        close_fig = kwargs.pop('close_fig', self.close_fig)
        smooth = kwargs.pop("smooth", self.smooth)
        
        # 图层-填色 : 参数设置
        kwargs_contourf = get_kwargs_contourf(varname, interval)
        kwargs_contourf.update(kwargs)
        # 图层-雪 : 参数设置
        kwargs_snow = get_kwargs_contourf('snow', interval)
        # 图层-雨夹雪// ： 参数设置
        kwargs_sleet = get_kwargs_contourf('sleet', interval)
        kwargs_sleet.pop('hatch_colors', None)
        hatch_colors = kwargs.pop('hatch_colors', self.hatch_colors)
        # 图层-矢量 : 参数设置
        kwargs_quiver = dict(
            transform=ccrs.PlateCarree(), 
            length=4, barbcolor='b', barb_increments={'half':2, 'full':4, 'flag':20}, 
            sizes=dict(emptybarb=0.01), linewidth=0.5, fill_empty=False )
        kwargs_quiver.update(quiver_kw)
        skip = kwargs_quiver.pop('skip', self.quiver_skip)
        # 图层-等值线 : 参数设置
        kwargs_contour_default = dict(colors='b', linewidths=1.0, transform=ccrs.PlateCarree(), clabel_kw={'inline':True, 'inline_spacing':10}, )
        kwargs_contour = copy.deepcopy(kwargs_contour_default)
        kwargs_contour.update(contour_kw)
        kwargs_contour_label = kwargs_contour.pop('clabel_kw', dict())
        smooth_contour = kwargs_contour.pop('smooth', self.smooth_contour)
        # 图层-等值线2 : 参数设置
        kwargs_contour2 = copy.deepcopy(kwargs_contour)
        kwargs_contour2.update(contour2_kw)
        kwargs_contour2_label = kwargs_contour2.pop('clabel_kw', kwargs_contour_label)
        smooth_contour2 = kwargs_contour2.pop('smooth', smooth_contour)
        # 图层-水汽界线 // : 参数设置
        kwargs_vapor = get_kwargs_contourf('vapor')
        kwargs_vapor.update(vapor_kw)
        hatch_colors_vapor = kwargs_vapor.pop('hatch_colors', self.hatch_colors_vapor)
        smooth_vapor = kwargs_vapor.pop('smooth', self.smooth_vapor)
        # 图层-急流覆盖 : 参数设置
        kwargs_jet = get_kwargs_contourf('jet')
        kwargs_jet.update(jet_kw)
        smooth_jet = kwargs_jet.pop('smooth', self.smooth_jet)
        
        # 1. 数据形状控制
        data = self.check_data(lon, lat, data, 'contourf')
        snow = self.check_data(lon, lat, snow, 'snow')
        sleet = self.check_data(lon, lat, sleet, 'sleet')
        uwind = self.check_data(lon, lat, uwind, 'uwind')
        vwind = self.check_data(lon, lat, vwind, 'vwind')
        vapor = self.check_data(lon, lat, vapor, 'vapor')
        jet = self.check_data(lon, lat, jet, 'jet')
        contour = self.check_data(lon, lat, contour, 'contour')
        contour2 = self.check_data(lon, lat, contour2, 'contour2')
        
        # 2.数据平滑处理
        data = self.smooth_data(data, sigma=smooth)
        snow = self.smooth_data(snow, sigma=smooth)
        sleet = self.smooth_data(sleet, sigma=smooth)
        # uwind = self.smooth_data(uwind, sigma=smooth)
        # vwind = self.smooth_data(vwind, sigma=smooth)
        vapor = self.smooth_data(vapor, sigma=smooth_vapor)
        jet = self.smooth_data(jet, sigma=smooth_jet)
        contour = self.smooth_data(contour, sigma=smooth_contour)
        contour2 = self.smooth_data(contour2, sigma=smooth_contour2)
        
        # 1. 创建图
        fig_ratio = (self.extent[1]-self.extent[0]) / (self.extent[-1]-self.extent[-2])  # 长:宽
        fig = plt.figure(figsize=(8, 8/fig_ratio), dpi=dpi)
        ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], projection=proj)
        
        # 2. 绘制基础地图  / ticker / extent 控制
        ax.set_extent(self.extent, ccrs.PlateCarree())
        ax.axis('off')
        
        # 3. 绘制填色 contourf
        if data  is not None: ax.contourf(lon, lat, data, zorder=1, **kwargs_contourf)
        if sleet is not None:
            cf_sleet = ax.contourf(lon, lat, sleet, zorder=2, **kwargs_sleet)
            for collection in cf_sleet.collections:
                collection.set_edgecolor(hatch_colors)
                collection.set_linewidth(0)
        if snow  is not None: ax.contourf(lon, lat, snow, zorder=3, **kwargs_snow)
        if vapor is not None:
            cf_vapor = ax.contourf(lon, lat,vapor, zorder=4, **kwargs_vapor)
            for collection in cf_vapor.collections:
                collection.set_edgecolor(hatch_colors_vapor)
                collection.set_linewidth(1.25)
        if jet   is not None: ax.contourf(lon, lat, jet, zorder=1, **kwargs_jet)
        
        # 4. 绘制等值线 contour
        if contour is not None:
            cs = ax.contour(lon, lat, contour, zorder=4, **kwargs_contour)
            ax.clabel(cs, cs.levels, **kwargs_contour_label)
        if contour2 is not None:
            cs2 = ax.contour(lon, lat, contour2, zorder=4, **kwargs_contour2)
            ax.clabel(cs2, cs2.levels, **kwargs_contour2_label)
        
        # 5. 绘制矢量 quiver
        if uwind is not None and vwind is not None:
            uwind_skip = uwind[(slice(None, None, skip), slice(None, None, skip))] # 重采样
            vwind_skip = vwind[(slice(None, None, skip), slice(None, None, skip))]
            if lon.ndim == 2 and lat.ndim == 2:
                lon_skip = lon[(slice(None, None, skip), slice(None, None, skip))]
                lat_skip = lat[(slice(None, None, skip), slice(None, None, skip))]
                ax.barbs(lon_skip, lat_skip, uwind_skip, vwind_skip, zorder=5, **kwargs_quiver)
            elif lon.ndim == 1 and lat.ndim == 1:
                lon_skip = lon[::skip]
                lat_skip = lat[::skip]
            ax.barbs(lon_skip, lat_skip, uwind_skip, vwind_skip, zorder=5, **kwargs_quiver)
        
        # 7. 裁剪边界
        if clip_border:
            self.clip_collections(ax)
        
        # 10. 调整图片
        fig.tight_layout()
        
        if ((data is None) and (contour is None) and
            (snow is None) and (sleet is None) and 
            (uwind is None) and (vwind is None) 
        ):
            print(f'[WARNING] 绘图数据为空')
            save_fig = False
        
        if save_fig:
            outpath = outpath or get_outpath(region=self.region, var=varname, filetype='png')
            outdir, filename = os.path.split(outpath)
            if outdir: os.makedirs(outdir, exist_ok=True)
            plt.savefig(outpath, transparent=True, bbox_inches='tight', pad_inches=0.0, format='png', dpi=dpi)
            plt.close(fig)
            print(f"绘制完成 -> {outpath}")
        
        if show_fig:
            plt.show()
        
        if close_fig:
            plt.close()
        
        return fig, ax
    
    
    def plot_imshow_simple(
        self, 
        lon, lat, data, varname, 
        outpath=None,
        dpi=None,
        proj=None,
        snow=None,
        sleet=None,
        uwind=None,
        vwind=None,
        quiver_kw=dict(),
        contour=None,
        contour_kw=dict(),
        contour2=None,
        contour2_kw=dict(),
        vapor=None,
        vapor_kw=dict(),
        jet=None,
        jet_kw=dict(),
        **kwargs
    ):
        warnings.filterwarnings('ignore')
        
        # 0. 参数设置
        dpi  = dpi if dpi is not None else self.dpi
        proj = proj if proj is not None else self.proj
        interval = kwargs.pop('interval', self.interval)
        clip_border = kwargs.pop('clip_border', self.clip_border)
        show_fig = kwargs.pop('show_fig', self.show_fig)
        save_fig = kwargs.pop('show_fig', self.save_fig)
        close_fig = kwargs.pop('close_fig', self.close_fig)
        smooth = kwargs.pop("smooth", self.smooth)
        
        # 图层-填色 : 参数设置
        kwargs_imshow = get_kwargs_imshow(varname, interval)
        kwargs_imshow.update(kwargs)
        # 图层-雪 : 参数设置
        kwargs_snow = get_kwargs_imshow('snow', interval)
        # 图层-雨夹雪// ： 参数设置
        kwargs_sleet = get_kwargs_contourf('sleet', interval)
        kwargs_sleet.pop('hatch_colors', None)
        hatch_colors = kwargs.pop('hatch_colors', self.hatch_colors)
        # 图层-矢量 : 参数设置
        kwargs_quiver = dict(
            transform=ccrs.PlateCarree(), 
            length=4, barbcolor='b', barb_increments={'half':2, 'full':4, 'flag':20}, 
            sizes=dict(emptybarb=0.01), linewidth=0.5, fill_empty=False )
        kwargs_quiver.update(quiver_kw)
        skip = kwargs_quiver.pop('skip', self.quiver_skip)
        # 图层-等值线 : 参数设置
        kwargs_contour_default = dict(colors='b', linewidths=1.0, transform=ccrs.PlateCarree(), clabel_kw={'inline':True, 'inline_spacing':10}, )
        kwargs_contour = copy.deepcopy(kwargs_contour_default)
        kwargs_contour.update(contour_kw)
        kwargs_contour_label = kwargs_contour.pop('clabel_kw', dict())
        smooth_contour = kwargs_contour.pop('smooth', self.smooth_contour)
        # 图层-等值线2 : 参数设置
        kwargs_contour2 = copy.deepcopy(kwargs_contour)
        kwargs_contour2.update(contour2_kw)
        kwargs_contour2_label = kwargs_contour2.pop('clabel_kw', kwargs_contour_label)
        smooth_contour2 = kwargs_contour2.pop('smooth', smooth_contour)
        # 图层-水汽界线 // : 参数设置
        kwargs_vapor = get_kwargs_contourf('vapor')
        kwargs_vapor.update(vapor_kw)
        hatch_colors_vapor = kwargs_vapor.pop('hatch_colors', self.hatch_colors_vapor)
        smooth_vapor = kwargs_vapor.pop('smooth', self.smooth_vapor)
        # 图层-急流覆盖 : 参数设置
        kwargs_jet = get_kwargs_imshow('jet')
        kwargs_jet.update(jet_kw)
        smooth_jet = kwargs_jet.pop('smooth', self.smooth_jet)
        
        # 1. 数据形状控制
        data = self.check_data(lon, lat, data, 'contourf')
        snow = self.check_data(lon, lat, snow, 'snow')
        sleet = self.check_data(lon, lat, sleet, 'sleet')
        uwind = self.check_data(lon, lat, uwind, 'uwind')
        vwind = self.check_data(lon, lat, vwind, 'vwind')
        vapor = self.check_data(lon, lat, vapor, 'vapor')
        jet = self.check_data(lon, lat, jet, 'jet')
        contour = self.check_data(lon, lat, contour, 'contour')
        contour2 = self.check_data(lon, lat, contour2, 'contour2')
        
        # 2.数据平滑处理
        # data = self.smooth_data(data, sigma=smooth)
        # snow = self.smooth_data(snow, sigma=smooth)
        sleet = self.smooth_data(sleet, sigma=smooth)
        # uwind = self.smooth_data(uwind, sigma=smooth)
        # vwind = self.smooth_data(vwind, sigma=smooth)
        vapor = self.smooth_data(vapor, sigma=smooth_vapor)
        # jet = self.smooth_data(jet, sigma=smooth_jet)
        contour = self.smooth_data(contour, sigma=smooth_contour)
        contour2 = self.smooth_data(contour2, sigma=smooth_contour2)
        
        # 1. 创建图
        fig_ratio = (self.extent[1]-self.extent[0]) / (self.extent[-1]-self.extent[-2])  # 长:宽
        fig = plt.figure(figsize=(8, 8/fig_ratio), dpi=dpi)
        ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], projection=proj)   # 墨卡托投影
        
        # 2. 绘制基础地图  / ticker / extent 控制
        ax.set_extent(self.extent, ccrs.PlateCarree())
        ax.axis('off')
        
        # 3. 绘制填色 contourf
        if data  is not None: ax.pcolormesh(lon, lat, data, zorder=1, **kwargs_imshow)
        if sleet is not None:
            cf_sleet = ax.contourf(lon, lat, sleet, zorder=2, **kwargs_sleet)
            for collection in cf_sleet.collections:
                collection.set_edgecolor(hatch_colors)
                collection.set_linewidth(0)
        if snow  is not None: ax.pcolormesh(lon, lat, snow, zorder=3, **kwargs_snow)
        if vapor is not None:
            cf_vapor = ax.contourf(lon, lat,vapor, zorder=4, **kwargs_vapor)
            for collection in cf_vapor.collections:
                collection.set_edgecolor(hatch_colors_vapor)
                collection.set_linewidth(1.25)
        if jet   is not None: ax.pcolormesh(lon, lat, jet, zorder=1, **kwargs_jet)
        
        # 4. 绘制等值线 contour
        if contour is not None:
            cs = ax.contour(lon, lat, contour, zorder=4, **kwargs_contour)
            ax.clabel(cs, cs.levels, **kwargs_contour_label)
        if contour2 is not None:
            cs2 = ax.contour(lon, lat, contour2, zorder=4, **kwargs_contour2)
            ax.clabel(cs2, cs2.levels, **kwargs_contour2_label)
        
        # 5. 绘制矢量 quiver
        if uwind is not None and vwind is not None:
            uwind_skip = uwind[(slice(None, None, skip), slice(None, None, skip))] # 重采样
            vwind_skip = vwind[(slice(None, None, skip), slice(None, None, skip))]
            if lon.ndim == 2 and lat.ndim == 2:
                lon_skip = lon[(slice(None, None, skip), slice(None, None, skip))]
                lat_skip = lat[(slice(None, None, skip), slice(None, None, skip))]
                ax.barbs(lon_skip, lat_skip, uwind_skip, vwind_skip, zorder=5, **kwargs_quiver)
            elif lon.ndim == 1 and lat.ndim == 1:
                lon_skip = lon[::skip]
                lat_skip = lat[::skip]
            ax.barbs(lon_skip, lat_skip, uwind_skip, vwind_skip, zorder=5, **kwargs_quiver)
        
        # 7. 裁剪边界
        if clip_border:
            self.clip_collections(ax)
        
        # 10. 调整图片
        fig.tight_layout()
        
        if ((data is None) and (contour is None) and
            (snow is None) and (sleet is None) and 
            (uwind is None) and (vwind is None) 
        ):
            print(f'[WARNING] 绘图数据为空')
            save_fig = False
        
        if save_fig:
            outpath = outpath or get_outpath(region=self.region, var=varname, filetype='png')
            outdir, filename = os.path.split(outpath)
            if outdir: os.makedirs(outdir, exist_ok=True)
            plt.savefig(outpath, transparent=True, bbox_inches='tight', pad_inches=0.0, format='png', dpi=dpi)
            plt.close(fig)
            print(f"绘制完成 -> {outpath}")
        
        if show_fig:
            plt.show()
        
        if close_fig:
            plt.close()
        
        return fig, ax


def plot_series(
    df, 
    col_time, 
    col_prec, 
    col_temp, col_tmax, col_tmin, 
    title, 
    outpath, 
    **kwargs):
    
    # 数据预处理
    df[col_time] = pd.to_datetime(df[col_time])
    df_groups = df.groupby([col_time])
    df = df_groups.first()
    df[[col_prec,col_temp,col_tmax,col_tmin]] = df_groups[[col_prec,col_temp,col_tmax,col_tmin]].mean()
    df.reset_index(inplace=True)
    df = df.sort_values(by=col_time)
    times = df[col_time].copy()

    # 时间处理
    time_diff = int(times.diff().dt.total_seconds().min())  # seconds
    time_xticks = pd.concat([times, times.iloc[-1:]+pd.Timedelta(seconds=time_diff)])
    times = times + pd.Timedelta(seconds=time_diff/2)
    
    # 设置降水纵坐标
    prec_levels = np.array([1.0, 2.5, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0, 320.0])
    prec_yticks = prec_levels.copy()
    # 1. 分别获取降水最大值和最小值
    prec_max = np.nanmax(df[col_prec].values)
    prec_min = np.nanmin(df[col_prec].values)
    # 2. ticks 最大值
    prec_ticks_max = max(prec_max, 10.0)
    prec_yticks = prec_yticks[prec_yticks<=prec_ticks_max*2]
    # 3. ticks 最小值, -5 对应 prec_ticks_max*2 最少向前5个就到 1.0
    prec_yticks_min = min(prec_min, prec_yticks[-5])
    prec_yticks = prec_yticks[prec_yticks > prec_yticks_min]
    # 4. 扩充一个较小的刻度值
    prec_yticks_minidx = np.where(prec_levels == prec_yticks[0])[0][0] - 1
    if prec_yticks_minidx >= 0:
        prec_yticks = np.insert(prec_yticks, 0, prec_levels[prec_yticks_minidx])
    # 5. ylim
    prec_ylim = (prec_yticks[0]/2, prec_yticks[-1]*2)
    
    prec_prop_max = prec_max / prec_ylim[-1]
    
    # print(prec_min, prec_max)
    # print(prec_ylim)
    
    # 气温排序
    temps = df[[col_temp, col_tmax, col_tmin]].values.copy()
    df[col_temp] = np.nanmedian(temps, axis=1)
    df[col_tmin] = np.nanmin(temps, axis=1)
    df[col_tmax] = np.nanmax(temps, axis=1)
    
    temp_min = np.nanmin(temps)
    temp_max = np.nanmax(temps)
    temp_mid = (temp_min + temp_max) / 2
    temp_range = max(temp_max-temp_min, 10.0)
    temp_ylim_min = temp_mid - temp_range*0.6 - temp_range*min(prec_prop_max, 0.2)
    temp_ylim_max = temp_mid + temp_range*0.6
    temp_ylim = (np.ceil(temp_ylim_min), np.ceil(temp_ylim_max)+1)
    temp_yticks = np.arange(temp_ylim[0], temp_ylim[1]+4, 4)
    
    fig = plt.figure(figsize=(8, 4.8))
    ax = fig.add_axes([0.1, 0.15, 0.8, 0.75])
    
    ax1 = ax
    # 气温
    temp_kwargs = dict(ls='--', lw=1.5, c='k', marker='o', ms=3, mec='b', mew=1, mfc='w')
    
    ax1.plot(times, df[col_temp], label='平均气温', zorder=3, **temp_kwargs)
    # 使用红色填充 tmin 到 temp 之间的区域，蓝色填充 temp 到 tmax 之间的区域
    ax1.fill_between(times, df[col_tmin], df[col_temp], color='b', alpha=0.2, zorder=2)
    ax1.fill_between(times, df[col_temp], df[col_tmax], color='r', alpha=0.2, zorder=2)
    ax1.plot(times, df[col_tmin], label='最低气温', zorder=3, lw=0.5, ls='-', c='b')
    ax1.plot(times, df[col_tmax], label='最高气温', zorder=3, lw=0.5, ls='-', c='r')
    
    ax2 = ax.twinx()
    # 降水量
    prec_kwargs = dict(width=(time_diff/(24*3600))*0.5, fc='#00C730')
    ax2.bar(times, df[col_prec], label='降水量', zorder=1, **prec_kwargs)
    ax2.tick_params(pad=1)
    
    # print(time_xticks)
    # 设置 yaxis
    ax1.set(ylim=temp_ylim, yticks=temp_yticks, ylabel='温度/$^oC$')
    ax2.set(yscale='log', ylim=prec_ylim, ylabel='降水量/$mm$')
    ax2.yaxis.set_major_locator(mticker.LogLocator(base=2.0, subs=prec_yticks,  numticks=len(prec_yticks)))
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:.1f}'))
    ax2.set_yticks(prec_yticks)
    prec_yticks_minor = prec_yticks[:-1] + np.diff(prec_yticks) / 2
    ax2.yaxis.set_minor_locator(mticker.LogLocator(base=2.0, subs=prec_yticks_minor))
    ax2.set_yticks(prec_yticks_minor, minor=True)
    ax2.set_yticklabels([], minor=True)
    
    # 设置 xaxis 和日期格式化
    ax1.set_xticks(time_xticks)  # 设置刻度位置
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%d日%H时'))  # 设置刻度格式化
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45)  # 旋转 xticklabel
    
    # 设置 ax1 和 ax2 的上下相对位置
    ax1.patch.set_alpha(0)                  # ax1 背景设为透明
    ax1.set_zorder(ax2.get_zorder() + 1)    # ax1 放在 ax2 的上面
    
    ax1.grid(True, which="major", axis='y', linestyle="--", alpha=0.7)
    
    legends1, labels1 = ax2.get_legend_handles_labels()
    legends2, labels2 = ax1.get_legend_handles_labels()
    ax2.legend(
        legends1+legends2, 
        labels1+labels2, 
        ncols=4, 
        loc='upper left', 
        fontsize=10
    )
    
    ax.set_title(title, y=1.0, loc='center', )
    plt.savefig(outpath, transparent=False, format='png')
    
    print(f"绘制完成 {title} \t -> {outpath}")
    
    plt.close(fig=fig)
    
    return

def plot_series_ssrd(
    df, 
    col_time,
    col_ssrd,
    col_tcc,
    title,
    outpath,
    **kwargs):

    # 数据预处理
    df[col_time] = pd.to_datetime(df[col_time])
    df_groups = df.groupby([col_time])
    df = df_groups.first()
    df[[col_ssrd, col_tcc]] = df_groups[[col_ssrd, col_tcc]].mean()
    df.reset_index(inplace=True)
    df = df.sort_values(by=col_time)
    times = df[col_time].copy()

    # 时间处理
    time_diff = int(times.diff().dt.total_seconds().min())  # seconds
    time_xticks = pd.concat([times, times.iloc[-1:]+pd.Timedelta(seconds=time_diff)])
    #time_xticks = [t for t in time_xticks if (t.hour-8)%3==0]
    #times = times + pd.Timedelta(seconds=time_diff/2)


    fig = plt.figure(figsize=(8, 4.8))
    ax = fig.add_axes([0.1, 0.15, 0.8, 0.75])

    ax1 = ax
    bar_kwargs = dict(width=(time_diff/(24*3600))*0.5, fc='#F8B42C')
    ax1.bar(times, df[col_ssrd], label='辐照度', zorder=1, **bar_kwargs)

    ax2 = ax.twinx()
    line1_kwargs = dict(ls='--', lw=1.5, c='k', marker='o', ms=3, mec='k', mew=1, mfc='w')
    ax2.plot(times, df[col_tcc]*100, label='云量', zorder=3, **line1_kwargs)

    ylim_ax2 = (0, (max(df[col_tcc]*100)//10+1)*10 + 5)

    ax1.set(ylabel="辐照度 ($W/m^2$)")
    ax2.set(ylabel="云量 ($\%$)", ylim=ylim_ax2)

    # 设置 xaxis 和日期格式化
    ax1.set_xticks(time_xticks)  # 设置刻度位置
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))  # 设置刻度格式化
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45)  # 旋转 xticklabel

    # 设置 ax1 和 ax2 的上下相对位置
    ax2.patch.set_alpha(0)                  # ax1 背景设为透明
    ax2.set_zorder(ax1.get_zorder() + 1)    # ax1 放在 ax2 的上面

    ax1.grid(True, which="major", axis='y', linestyle="--", alpha=0.7)

    legends1, labels1 = ax2.get_legend_handles_labels()
    legends2, labels2 = ax1.get_legend_handles_labels()
    ax2.legend(
        legends1+legends2,
        labels1+labels2,
        ncols=4,
        loc='upper right',
        fontsize=10
    )

    ax.set_title(title, y=1.0, loc='center', )
    plt.savefig(outpath, transparent=False, format='png')

    print(f"绘制完成 {title} \t -> {outpath}")

    plt.close(fig=fig)

    return


def plot_fcst_validate(
    obs:dict[str, Union[pd.Series]], 
    fcst:dict[str, Union[pd.Series]], 
    title:str, 
    outpath:str, 
    rmse=True,
    mae=True,
    cc=True,
    colors:Union[list, dict[str, str]]=None,
    markers:Union[list, dict[str, str]]=None,
    **kwargs,
):
    
    data_all = dict()
    data_all.update(obs)
    data_all.update(fcst)
    text_list = list()
    score_list = list()
    ylabel = kwargs.pop("ylabel", None)
    
    fig = plt.figure(figsize=(10, 4))
    ax = fig.add_axes([0.1, 0.1, 0.8, 0.8])
    
    if colors is None:
        tab_colors = plt.rcParams['axes.prop_cycle'].by_key()['color']
        colors = [tab_colors[i % len(tab_colors)] for i in range(len(data_all))]
    if isinstance(colors, list):
        colors = {k:colors[:i+1][-1] for i,k in enumerate(data_all.keys())}
    
    if markers is None:
        markers = ["o"] * len(data_all)
    if isinstance(markers, list):
        markers = {k:markers[:i+1][-1] for i,k in enumerate(data_all.keys())}
    
    for i, (k, v) in enumerate(obs.items()):
        ax.plot(v.index, v.values, ls="-", label=k, color=colors[k], marker=markers[k], **kwargs)
    for i, (k, v) in enumerate(fcst.items()):
        ax.plot(v.index, v.values, ls="--", label=k, color=colors[k], marker=markers[k], **kwargs)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H"))
    
    for ko,vo in obs.items():
        for kf,vf in fcst.items():
            idx = list(set(vo.index) & set(vf.index))
            if rmse is True:
                rmse = np.sqrt(metrics.mean_squared_error(vo.loc[idx], vf.loc[idx]))
                score_list.append(("RMSE", ko, kf, rmse))
            if mae is True:
                mae = metrics.mean_absolute_error(vo.loc[idx], vf.loc[idx])
                score_list.append(("MAE", ko, kf, mae))
            if cc is True:
                cc = vo.loc[idx].corr(vf.loc[idx])
                score_list.append(("CC", ko, kf, cc))
    
    score_list = sorted(score_list, key=lambda x: x[0])
    
    # 添加指标文本
    for score in score_list:
        text_list.append(f"{score[0]}({score[1]},{score[2]}): {score[3]:.2f}")
    ax.text(
        0.01, 0.01, "\n".join(text_list), transform=ax.transAxes, 
        va='bottom', ha='left', bbox=dict(facecolor='white', alpha=0.5, edgecolor='none'))
    
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(True, ls='--', lw=0.5, color='#B0B0B0', )
    ax.legend(loc="upper right", ncol=len(data_all)//3+1)
    fig.tight_layout()
    
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    plt.savefig(outpath, transparent=False, format='png')
    plt.close(fig)
    
    score = pd.DataFrame(score_list, columns=["score", "obs", "fcst", "value"])
    score.to_csv(outpath.replace(".png", ".csv"), index=False)
    
    return score