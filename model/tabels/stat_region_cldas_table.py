# -*- encoding: utf-8 -*-
'''
Created on 2025/08/14 9:51:16

@author: Bingye Jin
'''
from ..Base import Base
from sqlalchemy import Column, BigInteger, String, Integer, SmallInteger, Float, DateTime

class StatRegionCLDASTable(Base):
    __tablename__ = 'stat_region_cldas_table'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    stat_id = Column(String(255), nullable=True, comment="站点ID")
    stat_lon = Column(Float, nullable=True, comment="站点经度, WGS84")
    stat_lat = Column(Float, nullable=True, comment="站点纬度, WGS84")
    lon = Column(Float, nullable=True, comment="经度, WGS84")
    lat = Column(Float, nullable=True, comment="纬度, WGS84")
    data_time = Column(DateTime, nullable=True, comment="数据时次, CST")
    period = Column(SmallInteger, nullable=True, comment="数据时间粒度, 1-分钟, 2-小时, 3-天, 4-月, 5-年")
    step = Column(Integer, nullable=True, comment="数据时间间隔, N分钟/N小时/N天/N月/N年")
    temp = Column(Float, comment="时段平均温度, ℃")
    prec = Column(Float, comment="累计降水量, mm")
    surf_prs = Column(Float, comment="地表气压, hPa")
    wspd = Column(Float, comment="风速, m/s")
    q = Column(Float, comment="比湿, kg/kg")
    rhu = Column(Float, comment="相对湿度, %")
    ssrd = Column(Float, comment="ssrd, W*m^(-2)")
    update_time = Column(DateTime, comment="更新时间")
    
