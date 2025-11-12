# -*- encoding: utf-8 -*-
'''
Created on 2024/11/08 09:22:31

@author: BOJUN WANG
'''
from .functions import *

CLDASNC_file = {
    'file_root' : '/data/Datasets/yl_qx/CMA/CLDAS/',
    'file_format' : r'hhups_HOR_{time}.nc',
    'file_timefmt' : '%Y%m%d%H',
    'file_re': r'hhups_HOR_(\d{10})\.nc',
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

CLDASNC_data = {
    'renames': {
        'lon'   : 'LON',
        'lat'   : 'LAT',
        'wins'  : 'WIN',
        'prec'    : 'PRE',
        'temp'   : 'TMP',
        'q'   : 'SHU',
        'sp'    : 'PRS',
        'ssrd' : 'SSRA',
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
