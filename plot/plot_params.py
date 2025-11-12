# -*- encoding: utf-8 -*-
'''
Created on 2024/11/06 16:07:42

@author: BOJUN WANG
'''
import matplotlib as mpl

from .plot_config import hatch_colors, hatch_linewidth

mpl.rcParams['figure.figsize'] = (8.0, 8.0)
mpl.rcParams['figure.dpi'] = 400
mpl.rcParams['font.size'] = 10
mpl.rcParams['axes.titlesize'] = 20
mpl.rcParams['axes.titleweight'] = 'bold'
mpl.rcParams['axes.labelsize'] = 10
mpl.rcParams['xtick.labelsize'] = 10
mpl.rcParams['ytick.labelsize'] = 10
mpl.rcParams['font.sans-serif'] = ['SimHei']
mpl.rcParams['axes.unicode_minus'] = False
mpl.rcParams['hatch.linewidth'] = hatch_linewidth