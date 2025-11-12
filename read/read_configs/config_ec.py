# -*- encoding: utf-8 -*-
'''
Created on 2024/11/08 09:38:20

@author: BOJUN WANG
'''
from .functions import *

A1D_file = {
    'file_root': r'/share/ECMWF_HRES',
    'file_format': r'A1D{fb_time}00{yb_time}0*',
    'file_re': r'A1D\d{8}(\d{6})\d{3}',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%m%d%H',
    'file_interval': 1,
    'fcst_interval': 1,
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}

A1D_file_3H = {
    'file_root': r'/share/ECMWF_HRES',
    'file_format': r'A1D{fb_time}00{yb_time}0*',
    'file_re': r'A1D\d{8}(\d{6})\d{3}',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%m%d%H',
    'file_interval': 3,
    'fcst_interval': 3,
    'fcst_length': 360,
    'fcst_inithours': [0, 12],
}

A2D_file = {
    'file_root': r'/data/Datasets/ECMWF_HRES',
    'file_format': r'A2D{fb_time}00{yb_time}0*',
    'file_re': r'A2D\d{8}(\d{6})\d{3}',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%m%d%H',
    'file_interval': 1,
    'fcst_interval': 1,
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}

A2D_file_3H = {
    'file_root': r'/data/Datasets/ECMWF_HRES',
    'file_format': r'A2D{fb_time}00{yb_time}0*',
    'file_re': r'A2D\d{8}(\d{6})\d{3}',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%m%d%H',
    'file_interval': 3,
    'fcst_interval': 3,
    'fcst_length': 360,
    'fcst_inithours': [0, 12],
}

A3M_file = {
    'file_root': r'/data/Datasets/ECMWF_HRES',
    'file_format': r'A1D{fb_time}00{yb_time}0*',
    'file_re': r'A3M\d{8}(\d{6})\d{3}',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%m%d%H',
    'file_interval': 1,
    'fcst_interval': 1,
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}

A3M_file_3H = {
    'file_root': r'/data/Datasets/ECMWF_HRES',
    'file_format': r'A1D{fb_time}00{yb_time}0*',
    'file_re': r'A3M\d{8}(\d{6})\d{3}',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%m%d%H',
    'file_interval': 3,
    'fcst_interval': 3,
    'fcst_length': 360,
    'fcst_inithours': [0, 12],
}


D1D_file = {
    # 'file_root': '/data/Datasets/ECMWF_D1D/grib',
    'file_root': r'F:\\share\\Datasets\\ECMWF\\D1D\\grib',
    'file_format': r'W_NAFP_C_ECMF_*_P_D1D{fb_time}00{yb_time}*-ACHN',
    'file_re': r'W_NAFP_C_ECMF_\d{14}_P_D1D\d{8}(\d{6})\d{3}-ACHN',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%m%d%H',
    'file_interval': 3,
    'fcst_interval': 3,
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}

D1D_file_6H = {
    # 'file_root': '/data/Datasets/ECMWF_D1D/grib',
    'file_root': r'F:\\share\\Datasets\\ECMWF\\D1D\\grib',
    'file_format': r'W_NAFP_C_ECMF_*_P_D1D{fb_time}00{yb_time}*-ACHN',
    'file_re': r'W_NAFP_C_ECMF_\d{14}_P_D1D\d{8}(\d{6})\d{3}-ACHN',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : '%m%d%H',
    'file_interval': 6, 
    'fcst_interval': 6, 
    'fcst_length': 240,
    'fcst_inithours': [0, 12],
}


C1D_pl_file = {
    'file_root': '/data/Datasets/ECMWF_C1D-grib',
    'file_format' : r'pl_{fb_date}_{yb_step}.grib1',
    'file_re': r'pl_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 3, 
    'fcst_interval': 3, 
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}


C1D_sfc_file = {
    'file_root': '/data/Datasets/ECMWF_C1D-grib',
    'file_format' : r'sfc_{fb_date}_{yb_step}.grib1',
    'file_re': r'sfc_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 3, 
    'fcst_interval': 3, 
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}

C1D_sfc2_file = {
    'file_root': '/data/Datasets/ECMWF_C1D-grib',
    'file_format' : r'sfc_{fb_date}_{yb_step}.grib2',
    'file_re': r'sfc_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 3, 
    'fcst_interval': 3, 
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}


C1D_sfc_file_6H = {
    'file_root': '/data/Datasets/ECMWF_C1D-grib',
    'file_format' : r'sfc_{fb_date}_{yb_step}.grib1',
    'file_re': r'sfc_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 6, 
    'fcst_interval': 6, 
    'fcst_length': 240,
    'fcst_inithours': [0, 12],
}

C1D_sfc2_file_6H = {
    'file_root': '/data/Datasets/ECMWF_C1D-grib',
    'file_format' : r'sfc_{fb_date}_{yb_step}.grib2',
    'file_re': r'sfc_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 6, 
    'fcst_interval': 6, 
    'fcst_length': 240,
    'fcst_inithours': [0, 12],
}

D1D_pl_file = {
    'file_root': '/data/Datasets/ECMWF_D1D-grib',
    'file_format' : r'pl_{fb_date}_{yb_step}.grib1',
    'file_re': r'pl_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 3, 
    'fcst_interval': 3, 
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}


D1D_sfc_file = {
    'file_root': '/data/Datasets/ECMWF_D1D-grib',
    'file_format' : r'sfc_{fb_date}_{yb_step}.grib1',
    'file_re': r'sfc_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 3, 
    'fcst_interval': 3, 
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}

D1D_sfc2_file = {
    'file_root': '/data/Datasets/ECMWF_D1D-grib',
    'file_format' : r'sfc_{fb_date}_{yb_step}.grib2',
    'file_re': r'sfc_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 3, 
    'fcst_interval': 3, 
    'fcst_length': 72,
    'fcst_inithours': [0, 12],
}


D1D_sfc_file_6H = {
    'file_root': '/data/Datasets/ECMWF_D1D-grib',
    'file_format' : r'sfc_{fb_date}_{yb_step}.grib1',
    'file_re': r'sfc_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 6, 
    'fcst_interval': 6, 
    'fcst_length': 240,
    'fcst_inithours': [0, 12],
}

D1D_sfc2_file_6H = {
    'file_root': '/data/Datasets/ECMWF_D1D-grib',
    'file_format' : r'sfc_{fb_date}_{yb_step}.grib2',
    'file_re': r'sfc_\d{8}_(\d+).grib1',
    'file_fbtfmt' : '%Y%m%d%H',
    'file_ybtfmt' : 'steps',
    'file_interval': 6, 
    'fcst_interval': 6, 
    'fcst_length': 240,
    'fcst_inithours': [0, 12],
}

EC_sfc_data = {
    'renames': {
        #'ssrd'  : 'Surface solar radiation downwards',
        #'tcc': 'Total cloud cover',
        #'lcc': 'Low cloud cover',
        #'mcc': 'Medium cloud cover',
        #'hcc': 'High cloud cover',
        #'prec'  : 'Total precipitation',
        'prec': 'tp',
        #'snowfall': 'Snowfall',
        'snowfall': 'sf',
        #'temp'  : '2 metre temperature',
        'temp': '2t',
        #'dtemp' : '2 metre dewpoint temperature',
        'dtemp' : '2d',
        #'uwind' : '10 metre U wind component',
        'uwind' : '10u',
        #'vwind' : '10 metre V wind component',
        'vwind' : '10v',
        #'sp'    : 'Surface pressure',
        #'slp'   : 'Mean sea level pressure',
        'slp': 'msl',
        # 'cape' : 'Convective available potential energy',
        #'capes' : 'Convective available potential energy shear',
        'gust'  : '10fg',      # 在 Reader.get_data 中, 基于 dsname 进行判断
        #'gust3' : '10 metre wind gust in the last 3 hours',
        'gust3': '10fg3',
        #'gust6' : '10 metre wind gust in the last 6 hours',
        'gust6': '10fg6',
        'tmin'  : 'mn2t',      # 在 Reader.get_data 中, 基于 dsname 进行判断
        #'tmin3' : 'Minimum temperature at 2 metres in the last 3 hours',
        #'tmin6' : 'Minimum temperature at 2 metres in the last 6 hours',
        'tmin3' : 'mn2t3',
        'tmin6' : 'mn2t6',
        'tmax'  : 'mx2t',      # 在 Reader.get_data 中, 基于 dsname 进行判断
        #'tmax3' : 'Maximum temperature at 2 metres in the last 3 hours',
        #'tmax6' : 'Maximum temperature at 2 metres in the last 6 hours',
        'tmax3' : 'mx2t3',
        'tmax6' : 'mx2t6',
        'soilw1' : 'swvl1',
        #'u'     : ('U component of wind', {'level': None}),
        #'v'     : ('V component of wind', {'level': None}),
        #'w'     : ('Vertical velocity', {'level': None}),
        #'gph'   : ('Geopotential Height', {'level': None}),
        #'t'     : ('Temperature', {'level': None}),
        #'q'     : ('Specific humidity', {'level': None}),
        #'u500'  : ('U component of wind', {'level': 500}),
        #'v500'  : ('V component of wind', {'level': 500}),
        #'h500'  : ('Geopotential Height', {'level': 500}),
        #'t500'  : ('Temperature', {'level': 500}),
        #'q500'  : ('Specific humidity', {'level': 500}),
        #'u700'  : ('U component of wind', {'level': 700}),
        #'v700'  : ('V component of wind', {'level': 700}),
        #'h700'  : ('Geopotential Height', {'level': 700}),
        #'t700'  : ('Temperature', {'level': 700}),
        #'q700'  : ('Specific humidity', {'level': 700}),
        #'u850'  : ('U component of wind', {'level': 850}),
        #'v850'  : ('V component of wind', {'level': 850}),
        #'h850'  : ('Geopotential Height', {'level': 850}),
        #'t850'  : ('Temperature', {'level': 850}),
        #'q850'  : ('Specific humidity', {'level': 850}),
        #'u1000'  : ('U component of wind', {'level': 1000}),
        #'v1000'  : ('V component of wind', {'level': 1000}),
        'u'     : ('u', {'level': None}),
        'v'     : ('v', {'level': None}),
        'w'     : ('w', {'level': None}),
        'gph'   : ('gh', {'level': None}),
        't'     : ('t', {'level': None}),
        'q'     : ('q', {'level': None}),
        'u500'  : ('u', {'level': 500}),
        'v500'  : ('v', {'level': 500}),
        'h500'  : ('gh', {'level': 500}),
        't500'  : ('t', {'level': 500}),
        'q500'  : ('q', {'level': 500}),
        'u700'  : ('u', {'level': 700}),
        'v700'  : ('v', {'level': 700}),
        'h700'  : ('gh', {'level': 700}),
        't700'  : ('t', {'level': 700}),
        'q700'  : ('q', {'level': 700}),
        'u850'  : ('u', {'level': 850}),
        'v850'  : ('v', {'level': 850}),
        'h850'  : ('gh', {'level': 850}),
        't850'  : ('t', {'level': 850}),
        'q850'  : ('q', {'level': 850}),
        'u1000'  : ('u', {'level': 1000}),
        'v1000'  : ('v', {'level': 1000}),
    },
    'other_vars': {
        'wins'  : (cal_wind_speed, ['uwind', 'vwind']),
        'wori'  : (cal_wind_orientation, ['uwind', 'vwind']),
        'wins1000' : (cal_wind_speed, ['u1000', 'v1000']),
        'wins850' : (cal_wind_speed, ['u850', 'v850']),
        'wins700' : (cal_wind_speed, ['u700', 'v700']),
        'ptype' : (cal_ptype_T, ['temp']),
        'rh'    : (cal_relative_humidity_DT, ['dtemp', 'temp']), 
        'sh'    : (cal_specific_humidity_DT, ['dtemp', 'sp']), 
        'storm' : (predict_storm_TStamp, ['dtemp', 'temp', 'capes', 'q500', 'q700', 'u500', 'u850', 'v500', 'v850']),
    },
    'units':{
        'prec'  : 'm',
        'snowfall' : 'm', 
        'temp'  : 'K',
        'tmin'  : 'K',
        'tmin3' : 'K',
        'tmin6' : 'K',
        'tmax'  : 'K',
        'tmax3' : 'K',
        'tmax6' : 'K',
        't500'  : 'K',
        't700'  : 'K',
        't850'  : 'K',
        't1000' : 'K',
        'sp'    : 'Pa',
        'slp'   : 'Pa',
    },
}


EC_pl_data = {
    'renames': {
        'h500': ('Geopotential Height', {'level': 500})
    },
    'other_vars': {
    },
    'units':{
    },
}

EC_sfc2_data = {
    'renames': {
        # 'ptype' : 'Precipitation type',
    },
    'other_vars' : {
        'ptype' : (cal_ptype_PType, ['Precipitation type']),
    },
    'units':{},
}
