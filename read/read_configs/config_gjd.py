# -*- encoding: utf-8 -*-
'''
Created on 2024/11/08 09:35:33

@author: BOJUN WANG
'''
from .functions import *

GJD_file = {
    'file_root': '/nas/bak/user/wangbj/Datasets/data_dky/GJD/',
    'file_format' : r'GJD_{fb_time}_{yb_time}:00:00.nc',
    'file_re': r'GJD_(\d{10})_(\d{8}_\d{2}):00:00\.nc',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%Y%m%d_%H',
    'file_interval': 1, 
    'fcst_interval': 1, 
    'fcst_length': 168,
    'fcst_inithours': [0, 12],
}
GJD_data = {
    'renames': {
        'lon'   : 'LON',
        'lat'   : 'LAT',
        'wins'  : 'WS',
        'gust'  : 'GUST',
        'prec'  : 'TP',
        'temp'  : 'T2',
        'rh'    : 'RH',
        'sp'    : 'PRESSURE'
    },
    'units':{},
    'other_vars':{},
}