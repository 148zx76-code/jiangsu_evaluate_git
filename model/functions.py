# -*- encoding: utf-8 -*-
'''
Created on 2024/10/23 09:31:16

@author: BOJUN WANG
'''
from typing import List, Dict
import datetime
import numpy as np
import pandas as pd
from typing import Union
from sqlalchemy import or_, and_
from sqlalchemy.exc import IntegrityError, OperationalError

from .Engine import GetSession, GetEngine

batch_size=1000  # 处理数据库时, 以此同时最大处理量

def create_table(table):
    engine = GetEngine()
    table.__table__.create(engine, checkfirst=True)
    return

def fill_ErrorData(value):
    if isinstance(value, (float, int)):
        if pd.isna(value):
            return None
        elif np.isinf(value):
            return None
    
    if isinstance(value, np.ma.core.MaskedConstant):
        return None
    
    return value

def filter_dataframe(df:pd.DataFrame, cols:list=None, keys:list=None):
    """
    根据 cols 和 keys , 筛选 df 中 cols 列的数据, 并重命名列名为 keys 
    
    :param df: pd.DataFrame
    :param cols: list/None, df 中索要筛选的列名, 如为 None 表示 df.columns
    :param keys: list/None, 需要重命名的列名, 如为 None 表示不重命名
    
    :return: pd.DataFrame, 重塑后的 df 
    """
    if df is None: return None
    elif not isinstance(df, pd.DataFrame):
        raise TypeError(f"输入的 df 须为 None 或 pd.DataFrame 类型")
    
    # 检查 cols 和 keys 参数
    if cols is not None and keys is not None:
        if len(cols) != len(keys):
            print("[ERROR] The length of 'cols' and 'keys' must be the same.")
            return None
        if len(set(keys)) != len(keys):
            print("[ERROR] The values in 'keys' must be unique.")
            return None
    
    # 保留 DataFrame 中与 cols 匹配的列
    if cols is not None:
        df = df[list(set(cols) & set(df.columns))]
    
    # 重命名 DataFrame 列为 keys 中的名称
    if keys is not None and cols is not None:
        rename_mapping = {col: keys[i] for i, col in enumerate(cols) if col in df.columns}
        df = df.rename(columns=rename_mapping)
    
    return df


def handle_record_error(record, error):
    """统一处理记录的错误日志"""
    print(f"[ERROR] 无法处理记录 {record}, 错误信息: {error}")


"""增"""
def _merge_records(session, table, records: List[Dict], unique_keys: list, batch_size: int = 1000, **kwargs):
    """
    合并记录到数据库表中, 存在时更新, 不存在时插入, 如果相同唯一键的记录有多条，只保留一条，删除多余的记录
    
    :session: SQLAlchemy 会话对象
    :table: SQLAlchemy ORM 表模型
    :records: list[dict], 需要插入或更新的记录
    :unique_keys: list[str], 用于唯一标识记录的键字段
    :batch_size: int, 批量提交的大小
    :return: 合并的记录数
    """
    add_count = 0
    delete_count = 0
    
    if not records:
        print("[INFO] 没有需要合并的记录")
        return add_count
    
    # 如果有 kwargs 参数, 更新每条记录中的共有属性
    if kwargs:
        for record in records:
            record.update(**kwargs)
    
    # 处理合并时的限制条件, 相同限制条件下, 若数据已经存在, 则更新, 否则插入
    # 若限制条件为空, 则限制条件设置为与 record 一模一样的记录
    if unique_keys is None:
        unique_keys = []
    if not isinstance(unique_keys, list):
        try:
            unique_keys = list(unique_keys)
        except Exception as e:
            print("[ERROR] 输入的 unique_keys 数据类型 有误")
            return add_count
    unique_keys = list(set(unique_keys) & set(records[0].keys()))
    
    if unique_keys:
        # 如果有筛选, 批量删除记录
        unique_keys_records = pd.DataFrame(records)
        unique_keys_records = unique_keys_records.loc[:, unique_keys]
        unique_keys_records = unique_keys_records.drop_duplicates().to_dict(orient='records')
        # print(unique_keys_records[0:2])
        delete_count = _delete_records(session, table, unique_keys_records)
    
    for i, record in enumerate(records, start=1):
        
        record = {key:fill_ErrorData(value) for key,value in record.items()}
        
        # print('----------------')
        # print(record)
        # print('----------------')
        # [print(type(v)) for k,v in record.items()]
        
        try:
            session.add(table(**record))
            add_count += 1
            
        except Exception as e:
            session.rollback()
            handle_record_error(record, e)
        
        # 批量提交
        if i % batch_size == 0 or i == len(records):
            session.flush()
            if i % (batch_size) == 0 or i == len(records):
                print(f"[INFO] 已处理 {i}/{len(records)} 条记录...")
            
    # 提交所有更改
    session.commit()
    print(f"[INFO] 合并完成, 共插入 {add_count} 条记录, 其中删除 {delete_count} 条记录")
    
    return add_count


def session_merge_from_df(session, table, df, unique_keys=None, cols=None, keys=None, **kwargs):
    
    df_filtered = filter_dataframe(df, cols=cols, keys=keys)
    
    if df_filtered is None or df_filtered.empty:
        print("[INFO] 输入的 DataFrame 无有效数据, 无需入库")
        return
    
    df_filtered = df_filtered[list(set(df_filtered.columns) & set(table.__dict__.keys()))]
    records = df_filtered.to_dict(orient='records')
    merged_count = _merge_records(session, table, records, unique_keys, **kwargs)
    
    return merged_count


def session_merge_from_records(session, table, records:list[dict], unique_keys=None, cols=None, keys=None, **kwargs):
    
    records_df = pd.DataFrame(records)
    df_filtered = filter_dataframe(records_df, cols=cols, keys=keys)
    
    if df_filtered is None or df_filtered.empty:
        print("[INFO] 输入的 DataFrame 无有效数据, 无需入库")
        return
    
    df_filtered = df_filtered[list(set(df_filtered.columns) & set(table.__dict__.keys()))]
    records = df_filtered.to_dict(orient='records')
    merged_count = _merge_records(session, table, records, unique_keys, **kwargs)
    
    return merged_count


"""删"""
def _delete_all(session, table, batch_size=batch_size):
    """
    删除所有记录的辅助函数
    """
    deleted_count = 0
    try:
        while True:
            # 分批查询所有记录的主键 ID
            ids_to_delete = [row.id for row in session.query(table.id).limit(batch_size).all()]
            if not ids_to_delete:
                break
            
            # 批量删除记录
            session.query(table).filter(table.id.in_(ids_to_delete)).delete(synchronize_session=False)
            session.commit()
            deleted_count += len(ids_to_delete)
    except Exception as e:
        session.rollback()
        print(f"[ERROR] 删除所有记录操作失败, 错误信息: {e}")
    return deleted_count


def _delete_record(session, table, record, batch_size=batch_size):
    """
    按条件删除记录的辅助函数
    """
    deleted_count = 0
    try:
        while True:
            # 构造查询条件
            query = session.query(table.id)  # 假设表有 `id` 主键
            for col, val in record.items():
                query = query.filter(getattr(table, col) == val)
            
            # 查询需要删除的主键 ID
            ids_to_delete = [row.id for row in query.limit(batch_size).all()]
            if not ids_to_delete:
                break
            
            # 批量删除记录
            session.query(table).filter(table.id.in_(ids_to_delete)).delete(synchronize_session=False)
            session.commit()
            deleted_count += len(ids_to_delete)
    except Exception as e:
        session.rollback()
        print(f"[ERROR] 删除操作失败, 错误信息: {e}")
    return deleted_count


def _delete_records(session, table, records, batch_size=batch_size, **kwargs):
    """
    按条件批量删除记录的辅助函数
    """
    deleted_count = 0
    if records:
        
        records = list({frozenset(record.items()): record for record in records}.values())
        
        # 如果有 kwargs 参数, 更新每条记录中的共有属性
        if kwargs:
            for record in records:
                record.update(**kwargs)
        
        # 收集所有要删除的查询条件
        ids_to_delete = set()
        
        for n, record in enumerate(records, start=1):
            query = session.query(table.id)  # 假设表有 `id` 主键
            for col, val in record.items():
                query = query.filter(getattr(table, col) == val)
            
            ids_to_delete.update([row.id for row in query.all()])
            
            if len(ids_to_delete) >= batch_size or n == len(records):
                try:
                    # 按照 batch_size 划分 ids_to_delete 为多个小批次
                    ids_to_delete_batches = [list(ids_to_delete)[i:i + batch_size] for i in range(0, len(ids_to_delete), batch_size)]
                    
                    # 依次处理每个批次进行删除
                    for batch in ids_to_delete_batches:
                        # 执行批量删除
                        session.query(table).filter(table.id.in_(batch)).delete(synchronize_session=False)
                        deleted_count += len(batch)
                    
                    # 提交删除操作
                    session.commit()
                    print(f"[INFO] 已删除 {deleted_count} 条记录...")
                
                except Exception as e:
                    handle_record_error(record, e)
                
                # 清空已删除的 ID 列表，准备下一批次
                ids_to_delete.clear()
    
    elif kwargs:
        # 仅有 kwargs 条件时, 删除符合条件的记录
        deleted_count += _delete_record(session, table, record=kwargs, )
    
    else:
        # 如果 records 和 kwargs 都为空, 删除所有记录
        # deleted_count += _delete_all(session, table)
        pass
    
    print(f"[INFO] 删除完成, 共删除 {deleted_count} 条记录")
    return deleted_count


def session_delete_from_df(session, table, df, cols=None, keys=None, batch_size=100, **kwargs):
    """
    从数据库删除与 DataFrame 指定列值匹配的记录, 避免重复数据
    
    :session: SQLAlchemy 会话对象
    :table: SQLAlchemy ORM 表模型
    :df: pandas.DataFrame, 包含待检查的记录
    :cols: list, DataFrame 中的关键字段列表
    :keys: list, 表中与 cols 对应的字段名
    :batch_size: int, 批量删除的大小
    :kwargs: dict, 附加的查询条件 (列名 -> 值)
    :return: 删除的记录总数
    """
    records_unq = []
    
    # 过滤并去重 DataFrame 数据
    df_filtered = filter_dataframe(df, cols=cols, keys=keys)
    if not (df_filtered is None or df_filtered.empty):
        records_unq = df_filtered.drop_duplicates().to_dict(orient='records')
    
    # 按条件批量删除记录
    deleted_count = _delete_records(session, table, records_unq, batch_size=batch_size, **kwargs)
    return deleted_count


def session_delete_from_records(session, table, records, cols=None, keys=None, **kwargs):
    """
    删除数据库中具有与给定记录相同前序值的记录, 防止重复入库
    :param session: SQLAlchemy 会话对象
    :param table: SQLAlchemy ORM 表模型
    :param records: [dict], 包含待检查的记录
    :param cols: list, 记录中的关键字段列表
    :param keys: list, 表中与 cols 对应的字段名
    :param kwargs: dict, 附加的查询条件 (列名 -> 值)
    :return: int, 删除的记录总数
    """
    records_df = pd.DataFrame(records)
    records_unq = []
    
    df_filtered = filter_dataframe(records_df, cols=cols, keys=keys)
    if not (df_filtered is None or df_filtered.empty):
        records_unq = df_filtered.drop_duplicates().to_dict(orient='records')
    
    # 按条件批量删除记录
    deleted_count = _delete_records(session, table, records_unq, batch_size=batch_size, **kwargs)
    return deleted_count


def session_clear_all(session, table):
    """
    清空指定表中的所有数据
    
    :table: SQLAlchemy ORM 表模型
    """
    try:
        # 使用 bulk delete 方法以提高性能
        deleted_rows = session.query(table).delete(synchronize_session=False)
        session.commit()
        print(f"[INFO] 清空 {table.__tablename__} 表完成, 共删除 {deleted_rows} 条记录")
    except Exception as e:
        session.rollback()  # 出现异常时回滚事务
        print(f"[ERROR] 清空 {table.__tablename__} 表数据时发生错误: {e}")
    return


'''
查
'''
def _query_record(session, table, record=None, **kwargs):
    """
    查询单条记录或根据附加条件查询记录, 返回结果为 DataFrame
    
    :param session: SQLAlchemy 会话对象
    :param table: SQLAlchemy ORM 表模型
    :param record: dict, 单条记录的查询条件
    :param kwargs: 附加的查询条件 (列名 -> 值)
    :return: pandas.DataFrame, 查询结果
    """
    try:
        record.update(**kwargs)
        
        # 构造查询条件
        and_conditions = []
        if record:
            and_conditions.extend([getattr(table, col) == val for col, val in record.items()])
        
        if and_conditions:
            query = session.query(table)
            query = query.filter(and_(*and_conditions))
            # 执行查询
            results = query.all()
        
        else:
            results = []
        
        # 转换为 DataFrame
        if not results:
            print("[INFO] 未查询到匹配的记录")
            return pd.DataFrame()
        return pd.DataFrame([record.__dict__ for record in results]).drop('_sa_instance_state', axis=1)
    
    except Exception as e:
        print(f"[ERROR] 查询数据库时出错: {e}")
        session.rollback()
        return pd.DataFrame()


def _query_records(session, table, records=None, **kwargs):
    """
    批量查询记录或根据附加条件查询所有记录, 返回结果为 DataFrame
    
    :param session: SQLAlchemy 会话对象
    :param table: SQLAlchemy ORM 表模型
    :param records: list[dict], 多条记录的查询条件
    :param kwargs: 附加的查询条件 (列名 -> 值)
    :return: pandas.DataFrame, 查询结果
    """
    try:
        conditions = []
        
        # 处理批量查询条件
        if records:
            # 去重: 利用 frozenset 避免记录重复
            records = list({frozenset(record.items()): record for record in records}.values())
            
            or_conditions = [
                and_(*(getattr(table, col) == val for col, val in record.items()))
                for record in records
            ]
            conditions.append(or_(*or_conditions))
        
        # 构造附加的全局查询条件
        if kwargs:
            and_conditions = [getattr(table, col) == val for col, val in kwargs.items()]
            conditions.append(and_(*and_conditions))
        
        # 构造查询语句
        
        if conditions:
            query = session.query(table)
            query = query.filter(and_(*conditions))
            results = query.all()
        
        else:
            results = []
        
        # 转换为 DataFrame
        if not results:
            print("[INFO] 未查询到匹配的记录")
            return pd.DataFrame()
        return pd.DataFrame([record.__dict__ for record in results]).drop('_sa_instance_state', axis=1)
    
    except Exception as e:
        print(f"[ERROR] 查询数据库时出错: {e}")
        session.rollback()
        return pd.DataFrame()


def session_query_all(session, table):
    try:
        results = session.query(table).all()
        # 转换为 DataFrame
        if not results:
            print("[WARNING] 未查询到匹配的记录")
            return pd.DataFrame()
        return pd.DataFrame([record.__dict__ for record in results]).drop('_sa_instance_state', axis=1)
    except Exception as e:
        print(f"[ERROR] 查询数据库时出错: {e}")
        session.rollback()
        return pd.DataFrame()


def session_query_from_df(session, table, df, cols=None, keys=None, **kwargs):
    '''
    查询
    '''
    records_unq = []
    
    df_filtered = filter_dataframe(df, cols=cols, keys=keys)
    if not (df_filtered is None or df_filtered.empty):
        records_unq = df_filtered.drop_duplicates().to_dict(orient='records')
    
    df_query = _query_records(session, table, records=records_unq, **kwargs)
    
    return df_query


def session_query_from_records(session, table, records, cols=None, keys=None, **kwargs):
    '''
    查询
    '''
    records_unq = []
    
    records_df = pd.DataFrame(records)
    df_filtered = filter_dataframe(records_df, cols=cols, keys=keys)
    
    if not (df_filtered is None or df_filtered.empty):
        records_unq = df_filtered.drop_duplicates().to_dict(orient='records')
    
    df_query = _query_records(session, table, records=records_unq, **kwargs)
    
    return df_query



'''
改
'''

def check_time_info(
    time_start      :Union[datetime.datetime, pd.Timestamp], 
    time_length     :int, 
    time_interval   :int, 
    time_period     :str):
    
    # 判断长度是否大于等于间隔
    if time_length<time_interval:
        print("[ERROR] 输入时间错误: 时间跨度应大于等于 `interval`")
        return None
    
    # time_range [ start, end )
    time_range = pd.date_range(start=time_start, periods=(time_length//time_interval)+1, freq=time_period)
    
    if time_start < time_range[0]:
        time_range_start = pd.date_range(end=time_start,periods=1,freq=time_period)
        time_range = time_range_start.append(time_range)
    
    time_range = time_range[:time_length+1]
    
    time_start = time_range[0]
    time_end = time_range[-1]
    
    time_delta = time_end - time_start
    time_length_hour = int(time_delta.days*24 + time_delta.seconds//3600)
    
    return dict(
        time_start=time_start, time_end=time_end, 
        time_range=time_range, time_length=time_length, time_interval=time_interval)
