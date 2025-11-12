# -*- encoding: utf-8 -*-
'''
Created on 2025/09/11 15:43:03

@author: Bingye Jin
'''
#%%
import os
import numpy as np
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo
from model import session_query_from_df, StatRegionForecastTable, StatRegionObservationTable
from model import GetSession
from typing import Union, Any
from src.webot_push import push_file_webot 
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import sklearn.metrics as metrics
import matplotlib as mpl
from scipy.interpolate import interp1d

import warnings
warnings.filterwarnings('ignore')

# 配置全局字体
mpl.rcParams['figure.figsize'] = (15.0, 4.0)
mpl.rcParams['figure.dpi'] = 400
mpl.rcParams['font.size'] = 12
mpl.rcParams['axes.labelsize'] = 14
mpl.rcParams['axes.titlesize'] = 16
mpl.rcParams['axes.titleweight'] = 'bold'
mpl.rcParams['axes.labelweight'] = 'semibold'
mpl.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'Microsoft YaHei']
plt.rcParams["axes.unicode_minus"] = False

# 准确率计算
def evaluate_accuracy(forecast_df, observation_df, start_date, end_date, **kwargs):
    """
    准确率计算
    forecast_df: 预报数据的DataFrame
    observation_df: 观测数据的DataFrame
    start_date: 开始日期
    end_date: 结束日期
    var_list: 要评估的变量列表，默认为['wspd', 'ssrd']
    
    返回:
    包含每个变量的NRMSE、准确率和准确率等级的字典
    """

    var_list = kwargs.pop("var_list", None)
    if var_list is None:
        var_list = ['wspd', 'ssrd']
    
    forecast_df['data_time'] = pd.to_datetime(forecast_df['data_time'])
    observation_df['data_time'] = pd.to_datetime(observation_df['data_time'])
    
    forecast_df.set_index('data_time', inplace=True)
    observation_df.set_index('data_time', inplace=True)
    
    forecast_df = forecast_df.loc[start_date:end_date]
    observation_df = observation_df.loc[start_date:end_date]
    
    forecast_df = forecast_df.select_dtypes(include=[np.number]).resample('1h').mean()
    observation_df = observation_df.select_dtypes(include=[np.number]).resample('1h').mean()
    
    # 合并预报和观测数据
    merged_df = pd.merge(forecast_df, observation_df, 
                         left_index=True, right_index=True, 
                         suffixes=('_forecast', '_observation'))

    results = {}
    for var in var_list:
        # 配置归一化参数
        if var == 'ssrd':
            # QX/T 771-2025
            if merged_df[f'{var}_observation'].mean() <= 250:
                normalization_para = 600
            else:
                normalization_para = merged_df[f'{var}_observation'].max()
        
        elif var == 'wspd':
            # QX/T 243-2024
            normalization_para = 12 # 额定风速
            if merged_df[f'{var}_observation'].max() > normalization_para:
                normalization_para = merged_df[f'{var}_observation'].max()
        
        else:
            normalization_para = merged_df[f'{var}_observation'].max() # 其他变量暂定为观测最大值
        
        # 计算NRMSE
        nrmse = np.sqrt(np.mean(((merged_df[f'{var}_forecast'] - merged_df[f'{var}_observation'])/normalization_para)**2))
        
        # 计算准确率
        accuracy = (1 - nrmse) * 100
        
        # 计算准确率等级
        if accuracy >= 85 and accuracy <= 100:
            accuracy_level = "高"
        elif accuracy < 85 and accuracy >= 75:
            accuracy_level = "中"
        else:
            accuracy_level = "低"
        
        results[var] = {
            'nrmse': nrmse,
            'accuracy': accuracy,
            'accuracy_level': accuracy_level
        }

    return results

# csv读取
def read_csv_to_df(file_path: str,**kwargs) -> pd.DataFrame:
    """
    读取CSV文件到DataFrame
    :param file_path: CSV文件路径
    :param kwargs: 其他参数传递给pd.read_csv
    :return: DataFrame对象
    """

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"文件 {file_path} 不存在")
    
    df = pd.read_csv(file_path, **kwargs)
    df = df.rename(columns={'time_stop': 'data_time', 'ssrd_mean': 'ssrd',
                            'wspd_mean': 'wspd'})
    # df = df.rename(columns={'time_stop': 'data_time', 'ssrd_mean': 'ssrd',
    #                         'wspd_mean': 'wspd', 'temp_mean': 'temp',
    #                         'rh_mean': 'rh', 'prec_mean':'prec'}) # 根据需求调整
    df["data_time"] = pd.to_datetime(df["data_time"], utc=True).dt.tz_localize(None)
    
    return df

# 数据库读取
def read_session_to_df(period: int = 0):
    session = GetSession()
    try:
        if period == 1:
            df = session_query_from_df(session, StatRegionForecastTable, df=df_query)
        elif period == 2:
            df = session_query_from_df(session, StatRegionObservationTable, df=df_query)
        else:
            raise ValueError("不支持的period值，必须为1或2")
    except Exception as e:
        raise ValueError(f"读取数据失败: {e}")
    session.close()

    df = (df.sort_values(by="update_time", ascending=False)
        .drop_duplicates(subset=list(df_query.columns), keep='first')
        .sort_values(by=["data_time"])
        .reset_index(drop=True))

# 绘图函数
def plot_series(
    obs:dict[str, Union[pd.Series]], 
    fcst:dict[str, Union[pd.Series]], 
    title:str, 
    outpath:str, 
    rmse=True,
    mae=True,
    r=True,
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
    ylim = kwargs.pop("ylim", None)
    var = kwargs.pop("var", None)
    accuracy = kwargs.pop("accuracy", None)
    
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
        ax.plot(v.index, v.values, ls="-", label=k, color=colors[k], marker=markers[k], zorder=3,**kwargs)
    for i, (k, v) in enumerate(fcst.items()):
        ax.plot(v.index, v.values, ls="--", label=k, color=colors[k], marker=markers[k], zorder=2,**kwargs)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H"))
    ax.set_ylim(ylim["min"], ylim["max"])
    ax.set_xlim(time_start_cst - pd.Timedelta(hours=0.5), time_stop_cst + pd.Timedelta(hours=0.5))
    
    if accuracy:
        best_model = max(accuracy, key=accuracy.get)
        best_acc = accuracy[best_model]
        ax.text(
            0.02, 0.95, f"准确率最佳: {best_model} {best_acc:.2f}%",
            transform=ax.transAxes,
            va='top', ha='left',
            bbox=dict(facecolor='white', alpha=0.6, edgecolor='none')
        )
    
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(True, ls='--', lw=0.5, color='#B0B0B0', )
    if var == "rh":
        ax.legend(loc="lower right", ncol=len(data_all)//3+1)
    else:
        ax.legend(loc="upper right", ncol=len(data_all)//3+1)
    fig.tight_layout()
    
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    plt.savefig(outpath, transparent=False, format='png')
    plt.close(fig)

def get_exec_time():
    # 获取当前时间
    cst_tz = ZoneInfo("Asia/Shanghai")  # 中国标准时间，UTC+8
    time_start_cst = datetime.now(cst_tz)- pd.Timedelta(days=1)
    time_start_cst = time_start_cst.replace(hour=0,minute=0, second=0, microsecond=0, tzinfo=None)
        
    return time_start_cst

#%
if __name__ == "__main__":
    # 参数设置
    vars = {"ssrd": "SSRD ($W/m^2$)",
            "wspd": "WSPD (m/s)",}
    ylim = pd.DataFrame({
        "var": ["ssrd", "wspd"],
        "min": [-50, 0],
        "max": [1000, 6],
    }).set_index("var").to_dict(orient="index")
    province = {"江苏省"}

    # 设置时间范围
    time_start_cst = get_exec_time()
    time_stop_cst = time_start_cst + pd.Timedelta(days=1)
    # time_start_cst = datetime(2025, 9, 17, 0)
    # time_stop_cst = datetime(2025, 9, 18, 0)

    time_h_str = time_start_cst.strftime("%Y%m%d%H")
    time_d_str = time_start_cst.strftime("%Y%m%d")
    time_d1d_str = (time_start_cst - pd.Timedelta(hours=24)).strftime("%Y%m%d")
    time_delta = time_stop_cst - time_start_cst
    hours_diff = int(time_delta.total_seconds() / 3600)
    output_dir = f"eval_output/{time_d_str}"

    df_query = pd.DataFrame({"data_time": pd.date_range(time_start_cst, time_stop_cst, freq="1h"),})

    # 读取数据
    base_path = "outpics"
    df_hres = read_csv_to_df(f"{base_path}/A1D/{time_h_str}/{time_h_str}.csv")
    df_gfs = read_csv_to_df(f"{base_path}/GFS/{time_h_str}/{time_h_str}.csv")
    df_wrf = read_csv_to_df(f"{base_path}/WRF_JS/{time_h_str}/{time_h_str}.csv")
    df_cldas = read_csv_to_df(f"{base_path}/CLDASNC/{time_h_str}/{time_h_str}.csv")
    # df_cldas['wspd'] = df_cldas['wspd'] * 1.5

    # 数据清洗
    df_hres["ssrd"] = df_hres["ssrd"].where(df_hres["ssrd"]>=0, 0)
    df_wrf["ssrd"] = df_wrf["ssrd"].where(df_wrf["ssrd"]>=0, 0)

    
    df_cldas_eval = df_cldas.rename(columns={'wspd': 'wspd_observation', 'ssrd': 'ssrd_observation'})
    forecast_models = {
        'EC-HRES': df_hres.rename(columns={'wspd': 'wspd_forecast', 'ssrd': 'ssrd_forecast'}),
        'GFS': df_gfs.rename(columns={'wspd': 'wspd_forecast', 'ssrd': 'ssrd_forecast'}),
        'WRF': df_wrf.rename(columns={'wspd': 'wspd_forecast', 'ssrd': 'ssrd_forecast'})
    }

    all_model_accuracy = {}
    all_model_accuracy_level = {}
    for model_name, model_df in forecast_models.items():
        results = evaluate_accuracy(
            model_df.copy(),
            df_cldas_eval.copy(), 
            time_start_cst, 
            time_stop_cst,
            var_list=vars
        )
        all_model_accuracy[model_name] = {var: res['accuracy'] for var, res in results.items()}
        all_model_accuracy_level[model_name] = {var: res['accuracy_level'] for var, res in results.items()}

    os.makedirs(output_dir, exist_ok=True)
    txt_out = f"{output_dir}/accuracy_results_{time_h_str}.txt"
    with open(txt_out, "w", encoding="utf-8") as f:
        # 写入每个模型的评估结果
        for model_name in forecast_models:
            f.write(f"\n=== {model_name} 源评估结果 ===\n")
            for var in vars:
                acc = all_model_accuracy[model_name][var]
                acc_level = all_model_accuracy_level[model_name][var]
                f.write(f"\n{var} 评估:\n准确率: {acc:.2f}%\n准确率等级: {acc_level}\n") 
        
    # 按变量绘图
    for var in vars: 
        score_df = plot_series(
            {"CLDAS": df_cldas.set_index("data_time")[var]},
            fcst={
                "EC-HRES": df_hres.set_index("data_time")[var], 
                "GFS": df_gfs.set_index("data_time")[var], 
                "WRF": df_wrf.set_index("data_time")[var], 
            },
            title=f"{var}_{time_h_str}",
            var=var,
            ylabel=vars.get(var, var),
            ylim=ylim.get(var, var),
            outpath=f"{output_dir}/{var}_{hours_diff}h_{time_h_str}.png",
            accuracy={m: all_model_accuracy[m][var] for m in forecast_models}
        )
        # push_file_webot(f"{output_dir}/{var}_{hours_diff}h_{time_h_str}.png")

# %%
