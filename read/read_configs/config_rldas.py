# -*- encoding: utf-8 -*-
'''
Created on 2024/11/08 09:31:59

@author: BOJUN WANG
'''
from .functions import *

WRF_JS_file = {
    'file_root': '/lustre/Datasets/WRF-RLDAS/Jiangsu/wrfoutput-ldas-2km-2nests',
    'file_format' : r'wrfout_d01_{yb_time}:00',
    'file_re': r'wrfout_d01_(\d{4}-\d{2}-\d{2}_\d{2}:\d{2}):00$',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%Y-%m-%d_%H:%M',
    'file_interval': 0.25,
    'fcst_interval': 0.25,
    'fcst_length': 108,
    'fcst_inithours': [0, 6, 12, 18],
}

WRF_HLJ_file = {
    'file_root': '/share/data/WRF-RLDAS-Heilongjiang',
    'file_format' : r'wrfout_d02_{yb_time}:00:00',
    'file_re': r'wrfout_d02_(\d{4}-\d{2}-\d{2}_\d{2}):00:00$',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%Y-%m-%d_%H',
    'file_interval': 1, 
    'fcst_interval': 1, 
    'fcst_length': 108,
    'fcst_inithours': [0, 12],
}

WRF_CFS_HLJ_file = {
    'file_root': '/data/Datasets/WRF-RLDAS/Heilongjiang/WRF-CFS',
    'file_format' : r'wrfout_d02_{yb_time}:00:00',
    'file_re': r'wrfout_d02_(\d{4}-\d{2}-\d{2}_\d{2}):00:00$',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%Y-%m-%d_%H',
    'file_interval': 3, 
    'fcst_interval': 3, 
    'fcst_length': 1080,
    'fcst_inithours': [0, 12],
}

WRF_YN_file = {
    'file_root': '/data/Datasets/WRF-RLDAS/Yunnan',
    'file_format' : r'wrfout_d02_{yb_time}:00:00',
    'file_re': r'wrfout_d02_(\d{4}-\d{2}-\d{2}_\d{2}):00:00$',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%Y-%m-%d_%H',
    'file_interval': 1, 
    'fcst_interval': 1, 
    'fcst_length': 108,
    'fcst_inithours': [12],
}


WRF_d01_YN_file = {
    'file_root': '/data/Datasets/WRF-RLDAS/Yunnan',
    'file_format' : r'wrfout_d01_{yb_time}:00:00',
    'file_re': r'wrfout_d01_(\d{4}-\d{2}-\d{2}_\d{2}):00:00$',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%Y-%m-%d_%H',
    'file_interval': 6, 
    'fcst_interval': 6, 
    'fcst_length': 108,
    'fcst_inithours': [12],
}

WRF_data = {
    'renames': {
        'lon'   : 'XLONG',
        'lat'   : 'XLAT',
        'any'   : 'T2',
        'gust'  : 'WSPD10MAX',
        'cp'    : 'RAINC', 
        'lsp'   : 'RAINNC', 
        'snowfall'  : 'SNOWNC',
        'temp'   : 'T2',
        'dtemp'   : 'td2',
        'q'   : 'Q2',
        'sp'    : 'PSFC',
        'rh'    : 'rh2',
        'RJONES': 'RJONES',
        'RMAKO' : 'RMAKO',
        'RMAKOW': 'RMAKOW',
        'uwind'   : 'U10',
        'vwind'   : 'V10',
        'hgt'   : 'HGT',
        'tcc'   : 'CLDFRA',
        'ssrd'  : 'SWDOWN',
        'cape'  : ('cape_2d', {'level': 0}), 
        'pressure' : ('pressure', {'level': None}),
        'PH': ('PH', {'level': None}),
        'PHB' : ('PHB', {'level': None}),
        # 'U': ('U', {'level': None}),
        # 'V' : ('V', {'level': None}),
        'U': ('ua', {'level': None}),
        'V' : ('va', {'level': None}),
        'U0' : ('ua', {'level': 0}),
        'V0' : ('va', {'level': 0}),
        'T' : ('T', {'level': None}),
        'QVAPOR': ('QVAPOR', {'level': None}),
    }, 
    'other_vars': {
        'wins': (cal_wind_speed, ['U10', 'V10']),
        'wins0': (cal_wind_speed, ['U0', 'V0']),
        'prec'    : (cal_total_precipitation, ['cp', 'lsp']),
        'ptype' : (cal_ptype_T, ['temp']),
        # 'rh'   : (cal_relative_humidity, ['q', 'temp', 'sp']),
        'ice'   : (cal_ice_cover_thickness, ['RJONES', 'RMAKO', 'RMAKOW']),
        'ice_glaze' : (cal_single_ice_cover_thickness, ['RJONES']),     # 雨凇
        'ice_rime'  : (cal_single_ice_cover_thickness, ['RMAKO']),      # 雾凇
        'ice_mixed' : (cal_single_ice_cover_thickness, ['RMAKOW']),     # 混合凇
        'h500' : (cal_H500_wrf, ['pressure', 'PH', 'PHB']), 
        'h850' : (cal_H850_wrf, ['pressure', 'PH', 'PHB']), 
        'u500' : (cal_VAR500_wrf, ['pressure', 'U']), 
        'u700' : (cal_VAR700_wrf, ['pressure', 'U']), 
        'u850' : (cal_VAR850_wrf, ['pressure', 'U']), 
        'v500' : (cal_VAR500_wrf, ['pressure', 'V']), 
        'v700' : (cal_VAR700_wrf, ['pressure', 'V']), 
        'v850' : (cal_VAR850_wrf, ['pressure', 'V']), 
        't925' : (cal_VAR925_wrf, ['pressure', 'T']),
        'q500' : (cal_VAR500_wrf, ['pressure', 'QVAPOR']), 
        'q700' : (cal_VAR700_wrf, ['pressure', 'QVAPOR']), 
        'storm' : (predict_storm_TStamp_wrf, ['dtemp', 'temp', 'cape', 'QVAPOR', 'U', 'V', 'pressure'])
    },
    'units':{
        'temp'   : 'K',
        'q'   : 'kg kg-1',
        'sp'    : 'Pa',
        'ice'   : 'm',
        'ice_glaze' : 'm',
        'ice_rime'  : 'm',
        'ice_mixed' : 'm',
    }
}
