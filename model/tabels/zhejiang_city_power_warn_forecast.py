# -*- encoding: utf-8 -*-
'''
Created on 2025/06/26 14:31:16

@author: BOJUN WANG
'''
from ..Base import Base
from sqlalchemy import Column, BigInteger, String, Integer, DECIMAL, SmallInteger, Float, DateTime

class CpwWarnMonitorResult(Base):
    __tablename__ = 'cpw_warn_monitor_result'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    warn_time = Column(DateTime, nullable=True)
    warn_type = Column(SmallInteger, nullable=True)
    province_name = Column(String(8), nullable=True, comment="省份名称")
    city_name = Column(String(16), nullable=True, comment="城市名称")
    county_name = Column(String(16), nullable=True, comment="县区名称")
    warn_index = Column(DECIMAL(10, 2), comment="预警指数")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    

class CpwDeviceDamageRecord(Base):
    __tablename__ = 'cpw_device_damage_record'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    warn_time = Column(DateTime, nullable=True)
    warn_type = Column(SmallInteger, nullable=True)
    device_name = Column(String(128), nullable=True, comment="设备名称")
    device_type = Column(SmallInteger, nullable=True, comment="设备类型")
    warn_index = Column(DECIMAL(10, 2), comment="预警指数")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    

class CpwWarnRealPng(Base):
    __tablename__ = 'cpw_warn_real_png'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    data_time = Column(DateTime, nullable=True)
    warn_type = Column(String(1), nullable=True)
    warn_level = Column(SmallInteger, comment="预警等级")
    file_path = Column(String(1024), comment="文件路径")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    

class CpwRealPng(Base):
    __tablename__ = 'cpw_real_png'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    data_time = Column(DateTime, nullable=True)
    warn_type = Column(String(1), nullable=True)
    file_path = Column(String(1024), comment="文件路径")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    

class CpwWarnForecastPng(Base):
    __tablename__ = 'cpw_warn_forecast_png'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    fb_time = Column(DateTime, nullable=True)
    forecast_time = Column(DateTime, nullable=True)
    warn_type = Column(String(1), nullable=True)
    warn_level = Column(SmallInteger, comment="预警等级")
    file_path = Column(String(1024), comment="文件路径")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    

class CpwForecastPng(Base):
    __tablename__ = 'cpw_forecast_png'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    fb_time = Column(DateTime, nullable=True)
    forecast_time = Column(DateTime, nullable=True)
    warn_type = Column(String(1), nullable=True)
    file_path = Column(String(1024), comment="文件路径")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    
