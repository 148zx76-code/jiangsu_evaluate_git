# -*- encoding: utf-8 -*-
'''
Created on 2024/11/08 09:36:59

@author: BOJUN WANG
'''

from .functions import *

GFS_file = {
    'file_root': '/local_data/Datasets/NCEP/GFS/',
    'file_format' : r'gfs.t{fb_hour}z.pgrb2.0p25.f{yb_step}',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_re': r'gfs.t\d{2}z.pgrb2.0p25.f(\d{3})(?:\.grib2)?',
    'file_interval': 1, 
    'fcst_interval': 1, 
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}
GFS_file_3H = {
    'file_root': '/local_data/Datasets/NCEP/GFS/',
    'file_format' : r'gfs.t{fb_hour}z.pgrb2.0p25.f{yb_step}',
    'file_re': r'gfs.t\d{2}z.pgrb2.0p25.f(\d{3})(?:\.grib2)?',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 3, 
    'fcst_interval': 3, 
    'fcst_length': 384,
    'fcst_inithours': [0, 12],
}

GFS_data = {
    'renames': {
        'ssrd'  : 'dswrf',    # Downward short-wave radiation flux, W m**-2
        #'prec'  : 'Total Precipitation',
        #'temp'  : '2 metre temperature',
        #'rh'    : '2 metre relative humidity',
        #'uwind' : '10 metre U wind component',
        #'vwind' : '10 metre V wind component',
        'uwind' : '10u',
        'vwind' : '10v',
        'gust': 'gust',    # Wind speed (gust)
        #'q'     : '2 metre specific humidity',
        #'sp'    : 'Surface pressure',
        #'ptype' : 'Categorical rain',
    },
    'other_vars' : {
        'wins'  : (cal_wind_speed, ['uwind', 'vwind'])
    },
    'units':{
        'prec'  : 'kg m-2',
        'temp'  : 'K',
        'q'     : 'kg kg-1',
        'sp'    : 'Pa',
    },
}
