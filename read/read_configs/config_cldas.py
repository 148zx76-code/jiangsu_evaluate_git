# -*- encoding: utf-8 -*-
'''
Created on 2024/11/08 09:22:31

@author: BOJUN WANG
'''
from .functions import *

CLDAS_file = {
    # 'file_root' : '/share/Datasets/CMA/CLDAS/CLDAS-Forcing/raw',
    'file_root' : r'F:\\share\\Datasets\\CLDAS\\raw',
    'file_format' : r'Z_NAFP_C_BABJ_*_P_CLDAS_*RT_ASI_0P0625_HOR-{var}-{time}*nc',
    'file_timefmt' : '%Y%m%d%H',
    'file_re': r'Z_NAFP_C_BABJ_\d{14}_P_CLDAS_*RT_ASI_0P0625_HOR-([a-zA-Z0-9]+)-(\d{10})(?:_\d+)?\.nc$',
    'file_interval': 1, 
    'file_var': {
        'wins'  : 'WIN', 
        'prec'  : 'PRE', 
        'temp'  : 'TMP', 
        'q'     : 'SHU', 
        'sp'    : 'PRS', 
        'ssrd' : 'SSRA', 
        'lon'   : '*',
        'lat'   : '*',
        'topo'  : 'TOPO', 
    },
    'obs_interval': 1, 
}

CLDAS_data = {
    'renames': {
        'lon'   : 'LON',
        'lat'   : 'LAT',
        'wins'  : 'WIND',
        'prec'    : 'PRCP',
        'temp'   : 'TAIR',
        'q'   : 'QAIR',
        'sp'    : 'PAIR',
        'ssrd' : 'SWDN',
        'topo'  : 'TOPO', 
    },
    'other_vars': {
        'rh'       : (cal_relative_humidity, ['q', 'temp', 'sp']), 
        'ptype'     : (cal_ptype, ['prec', 'temp']),
        'tprec'     : (cal_tprec, ['prec', 'temp']),
        'rainfall'  : (cal_rainfall, ['prec', 'temp']),
        'snowfall'  : (cal_snowfall, ['prec', 'temp']),
        'rain'      : (cal_rainfall, ['prec', 'temp']),
        'snow'      : (cal_snow, ['prec', 'temp']),
        'sleet'     : (cal_sleet, ['prec', 'temp']),
        'slp'       : (cal_sea_level_pressure, ['sp', 'temp', 'q', 'topo'])
    },
    'units':{
        'temp'  : 'K',
        'sp'    : 'Pa',
        'slp'   : 'Pa',
    },
}
