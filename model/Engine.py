# -*- encoding: utf-8 -*-
'''
Created on 2024/10/21 18:02:51

@author: BOJUN WANG
'''
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import urllib.parse
import pymysql

# 初始化 pymysql 替代 MySQLdb
pymysql.install_as_MySQLdb()

# 数据库连接信息
info_default = {
    'host': '47.104.225.193',   # 主机
    'port': '33060',            # 端口
    'schema': 'atmos_platform', # 数据库名称
    'user': 'root',             # 用户名
    'pw': urllib.parse.quote_plus("geovis@123,.")   # URL编码后的密码
}

class CreateEngine:
    def __init__(self, info:dict=info_default):
        # 初始化时创建数据库连接
        self.info = info
        self.conn = self.conn_to_sql()

    def conn_to_sql(self):
        # 拼接数据库连接命令
        cmd_user = f"{self.info['user']}:{self.info['pw']}"
        cmd_host = f"{self.info['host']}:{self.info['port']}"
        cmd_schema = self.info['schema']
        cmd = f"mysql://{cmd_user}@{cmd_host}/{cmd_schema}"
        engine = create_engine(cmd)
        return engine

# 获取数据库连接引擎
def GetEngine(info=info_default):
    instance = CreateEngine(info)
    return instance.conn

# 获取 Session 用于数据库操作
def GetSession(info=info_default):
    engine = GetEngine(info)  # 获取引擎
    SessionMaker = sessionmaker(bind=engine)
    session = SessionMaker()  # 创建 session 实例
    return session
