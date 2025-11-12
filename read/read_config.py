# -*- encoding: utf-8 -*-
'''
Created on 2024/09/12 09:23:51

@author: BOJUN WANG
'''
import os
from configs import output_prefix, folder_mapping, get_outpath

from .read_configs import *

file_info = dict(
    CLDAS = CLDAS_file,
    CLDASNC = CLDASNC_file,
    WRF_JS = WRF_JS_file,
    WRF_HLJ = WRF_HLJ_file,
    WRF_YN = WRF_YN_file,
    WRF_d01_YN = WRF_d01_YN_file,
    WRF_CFS_HLJ = WRF_CFS_HLJ_file,
    GJD = GJD_file,
    GFS = GFS_file,
    GFS_3H = GFS_file_3H,
    C1D_sfc = C1D_sfc_file,
    C1D_sfc_6H = C1D_sfc_file_6H,
    C1D_sfc2 = C1D_sfc2_file,
    C1D_sfc2_6H = C1D_sfc2_file_6H,
    C1D_pl = C1D_pl_file,
    D1D_sfc = D1D_sfc_file,
    D1D_sfc_6H = D1D_sfc_file_6H,
    D1D_sfc2 = D1D_sfc2_file,
    D1D_sfc2_6H = D1D_sfc2_file_6H,
    D1D_pl = D1D_pl_file,
    D1D = D1D_file,
    D1D_6H = D1D_file_6H,
    A1D = A1D_file,
    A1D_3H = A1D_file_3H,
    A2D = A2D_file,
    A2D_3H = A2D_file_3H,
    A3M = A3M_file,
    A3M_3H = A3M_file_3H,
)

data_info = dict(
    CLDAS = CLDAS_data,
    CLDASNC = CLDASNC_data,
    WRF = WRF_data,
    GJD = GJD_data,
    GFS = GFS_data,
    EC_sfc = EC_sfc_data,
    EC_sfc2 = EC_sfc2_data,
    EC_pl = EC_pl_data,
    EC = EC_sfc_data,
)

data_info.update(
    WRF_JS = data_info['WRF'],
    WRF_HLJ = data_info['WRF'],
    WRF_YN  = data_info['WRF'],
    WRF_d01_YN  = data_info['WRF'],
    WRF_CFS_HLJ  = data_info['WRF'],
    GFS  = data_info['GFS'],
    GFS_3H  = data_info['GFS'],
    C1D_sfc  = data_info['EC_sfc'],
    C1D_sfc_6H  = data_info['EC_sfc'],
    C1D_sfc2  = data_info['EC_sfc2'],
    C1D_sfc2_6H  = data_info['EC_sfc2'],
    C1D_pl  = data_info['EC_pl'],
    D1D_sfc  = data_info['EC_sfc'],
    D1D_sfc_6H  = data_info['EC_sfc'],
    D1D_sfc2  = data_info['EC_sfc2'],
    D1D_sfc2_6H  = data_info['EC_sfc2'],
    D1D_pl  = data_info['EC_pl'],
    D1D = data_info['EC'],
    D1D_6H = data_info['EC'],
    A1D = data_info['EC'],
    A1D_3H = data_info['EC'],
    A2D = data_info['EC'],
    A2D_3H = data_info['EC'],
    A3M = data_info['EC'],
    A3M_3H = data_info['EC'],
)
