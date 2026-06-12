import mysql.connector
from mysql.connector import Error
from typing import List, Dict, Any, Optional, Tuple


class MySQLClient:
    """MySQL 数据库操作封装类"""

    def __init__(self, host: str = "localhost", port: int = 3306, 
                 user: str = "root", password: str = "root", 
                 database: str = None, charset: str = "utf8mb4"):
        """
        初始化 MySQL 客户端
        
        :param host: 数据库主机地址
        :param port: 数据库端口
        :param user: 用户名
        :param password: 密码
        :param database: 数据库名称
        :param charset: 字符集
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.charset = charset
        self.connection = None
        self.cursor = None

    def connect(self) -> bool:
        """
        连接数据库
        
        :return: 连接成功返回 True，失败返回 False
        """
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                charset=self.charset
            )
            
            if self.connection.is_connected():
                self.cursor = self.connection.cursor(dictionary=True)
                return True
            return False
        except Error as e:
            print(f"数据库连接失败: {e}")
            return False

    def close(self) -> None:
        """关闭数据库连接"""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()

    def __enter__(self):
        """上下文管理器进入"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.close()

    def execute(self, sql: str, params: Optional[Tuple] = None) -> bool:
        """
        执行 SQL 语句（非查询）
        
        :param sql: SQL 语句
        :param params: 参数元组
        :return: 执行成功返回 True
        """
        if not self.connection or not self.cursor:
            print("数据库未连接")
            return False
        
        try:
            self.cursor.execute(sql, params)
            self.connection.commit()
            return True
        except Error as e:
            self.connection.rollback()
            print(f"SQL 执行失败: {e}")
            return False

    def query_one(self, sql: str, params: Optional[Tuple] = None) -> Optional[Dict]:
        """
        查询单条记录
        
        :param sql: SQL 查询语句
        :param params: 参数元组
        :return: 返回字典形式的单条记录，无结果返回 None
        """
        if not self.connection or not self.cursor:
            print("数据库未连接")
            return None
        
        try:
            self.cursor.execute(sql, params)
            return self.cursor.fetchone()
        except Error as e:
            print(f"查询失败: {e}")
            return None

    def query_all(self, sql: str, params: Optional[Tuple] = None) -> List[Dict]:
        """
        查询所有记录
        
        :param sql: SQL 查询语句
        :param params: 参数元组
        :return: 返回字典列表
        """
        if not self.connection or not self.cursor:
            print("数据库未连接")
            return []
        
        try:
            self.cursor.execute(sql, params)
            return self.cursor.fetchall()
        except Error as e:
            print(f"查询失败: {e}")
            return []

    def query_with_pagination(self, sql: str, params: Optional[Tuple] = None, 
                             page: int = 1, page_size: int = 10) -> Dict:
        """
        分页查询
        
        :param sql: SQL 查询语句（不含 LIMIT 和 OFFSET）
        :param params: 参数元组
        :param page: 页码（从 1 开始）
        :param page_size: 每页记录数
        :return: 包含数据和分页信息的字典
        """
        if not self.connection or not self.cursor:
            print("数据库未连接")
            return {"data": [], "total": 0, "page": page, "page_size": page_size}
        
        try:
            offset = (page - 1) * page_size
            count_sql = f"SELECT COUNT(*) as total FROM ({sql}) as temp"
            self.cursor.execute(count_sql, params)
            total = self.cursor.fetchone()["total"]
            
            paginated_sql = f"{sql} LIMIT %s OFFSET %s"
            final_params = tuple(list(params or []) + [page_size, offset])
            self.cursor.execute(paginated_sql, final_params)
            data = self.cursor.fetchall()
            
            return {
                "data": data,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size
            }
        except Error as e:
            print(f"分页查询失败: {e}")
            return {"data": [], "total": 0, "page": page, "page_size": page_size}

    def insert(self, table: str, data: Dict[str, Any]) -> Optional[int]:
        """
        插入单条记录
        
        :param table: 表名
        :param data: 字典形式的数据
        :return: 返回自增 ID，失败返回 None
        """
        if not data:
            return None
        
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["%s"] * len(data))
        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        
        if self.execute(sql, tuple(data.values())):
            return self.cursor.lastrowid
        return None

    def batch_insert(self, table: str, data: List[Dict[str, Any]]) -> bool:
        """
        批量插入记录
        
        :param table: 表名
        :param data: 字典列表
        :return: 成功返回 True
        """
        if not data:
            return True
        
        columns = ", ".join(data[0].keys())
        placeholders = ", ".join(["%s"] * len(data[0]))
        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        
        try:
            values = [tuple(row.values()) for row in data]
            self.cursor.executemany(sql, values)
            self.connection.commit()
            return True
        except Error as e:
            self.connection.rollback()
            print(f"批量插入失败: {e}")
            return False

    def update(self, table: str, data: Dict[str, Any], condition: str, 
               condition_params: Optional[Tuple] = None) -> int:
        """
        更新记录
        
        :param table: 表名
        :param data: 要更新的字段和值
        :param condition: WHERE 条件
        :param condition_params: 条件参数
        :return: 受影响的行数
        """
        if not data:
            return 0
        
        set_clause = ", ".join([f"{k} = %s" for k in data.keys()])
        sql = f"UPDATE {table} SET {set_clause} WHERE {condition}"
        
        params = tuple(list(data.values()) + list(condition_params or []))
        
        try:
            self.cursor.execute(sql, params)
            self.connection.commit()
            return self.cursor.rowcount
        except Error as e:
            self.connection.rollback()
            print(f"更新失败: {e}")
            return 0

    def delete(self, table: str, condition: str, 
               condition_params: Optional[Tuple] = None) -> int:
        """
        删除记录
        
        :param table: 表名
        :param condition: WHERE 条件
        :param condition_params: 条件参数
        :return: 受影响的行数
        """
        sql = f"DELETE FROM {table} WHERE {condition}"
        
        try:
            self.cursor.execute(sql, condition_params)
            self.connection.commit()
            return self.cursor.rowcount
        except Error as e:
            self.connection.rollback()
            print(f"删除失败: {e}")
            return 0

    def transaction(self, sql_list: List[Tuple[str, Optional[Tuple]]]) -> bool:
        """
        执行事务
        
        :param sql_list: SQL 语句列表，每个元素为 (sql, params)
        :return: 成功返回 True
        """
        if not self.connection or not self.cursor:
            print("数据库未连接")
            return False
        
        try:
            # MySQL connector 默认自动开启事务，无需显式调用 start_transaction()
            for sql, params in sql_list:
                self.cursor.execute(sql, params)
            
            self.connection.commit()
            return True
        except Error as e:
            self.connection.rollback()
            print(f"事务执行失败: {e}")
            return False

    def call_procedure(self, procedure_name: str, params: Optional[Tuple] = None) -> List[Dict]:
        """
        调用存储过程
        
        :param procedure_name: 存储过程名称
        :param params: 参数元组
        :return: 返回结果列表
        """
        if not self.connection or not self.cursor:
            print("数据库未连接")
            return []
        
        try:
            self.cursor.callproc(procedure_name, params or ())
            result = []
            for result_set in self.cursor.stored_results():
                result.extend(result_set.fetchall())
            self.connection.commit()
            return result
        except Error as e:
            self.connection.rollback()
            print(f"调用存储过程失败: {e}")
            return []

    def get_table_columns(self, table: str) -> List[Dict]:
        """
        获取表结构信息
        
        :param table: 表名
        :return: 列信息列表
        """
        sql = f"DESCRIBE {table}"
        return self.query_all(sql)

    def execute_script(self, file_path: str) -> bool:
        """
        执行 SQL 脚本文件
        
        :param file_path: SQL 文件路径
        :return: 成功返回 True
        """
        if not self.connection or not self.cursor:
            print("数据库未连接")
            return False
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            statements = sql_content.split(';')
            for statement in statements:
                statement = statement.strip()
                if statement:
                    self.cursor.execute(statement)
            
            self.connection.commit()
            return True
        except (Error, IOError) as e:
            self.connection.rollback()
            print(f"执行脚本失败: {e}")
            return False
