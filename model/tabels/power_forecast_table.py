# -*- encoding: utf-8 -*-
'''
Created on 2025/06/26 14:31:16

@author: BOJUN WANG
'''
from ..Base import Base
from sqlalchemy import Column, BigInteger, String, Integer, SmallInteger, Float, DateTime

class PowerForecastTable(Base):
    __tablename__ = 'stat_region_forecast_table'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    region = Column(String(255), nullable=True, comment="区域名")
    region_id = Column(String(255), nullable=True, comment="行政区划ID")
    # region_level = Column(Integer, nullable=True, comment="区域等级, 1-省, 2-省方位, 3-市, 4-市方位, 5-县, 6-镇")
    data_from = Column(String(255), nullable=True, comment="数据源, WRF/ECMWF")
    start_time = Column(DateTime, nullable=True, comment="数据开始时次, CST")
    init_time = Column(DateTime, nullable=True, comment="数据起报时间, CST")
    data_time = Column(DateTime, nullable=True, comment="数据时次, CST")
    # period = Column(SmallInteger, nullable=True, comment="数据时间粒度, 1-分钟, 2-小时, 3-天, 4-月, 5-年")
    step = Column(Integer, nullable=True, comment="数据时间间隔, N分钟/N小时/N天/N月/N年")
    # weather = Column(String(255), comment="天气")
    # temp = Column(Float, comment="时段平均温度, ℃")
    # tmax = Column(Float, comment="时段最高温度, ℃")
    # tmin = Column(Float, comment="时段最低温度, ℃")
    # prec = Column(Float, comment="累计降水量, mm")
    wspd = Column(Float, comment="风速, m/s")
    # wspdmax = Column(Float, comment="时段最高风速, m/s")
    # wspdmin = Column(Float, comment="时段最低风速, m/s")
    # wlev = Column(Float, comment="风级, 级")
    # wlevmax = Column(Float, comment="时段最高风级, 级")
    # wlevmin = Column(Float, comment="时段最低风级, 级")
    # wori = Column(Float, comment="风向, 0-7, 0-正北风")
    # rhu = Column(Float, comment="相对湿度, %")
    ssrd = Column(Float, comment="ssrd, W/m2")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    
