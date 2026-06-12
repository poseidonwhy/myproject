#!/usr/bin/env python3
"""MySQLClient 测试脚本"""

import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from myproject.mysql_client import MySQLClient


def test_mysql_client():
    """测试 MySQL 客户端的各种功能"""
    
    # 创建客户端实例
    client = MySQLClient(
        host="localhost",
        port=3306,
        user="root",
        password="root",
        database=None  # 先不指定数据库，后面创建测试库
    )
    
    print("=" * 60)
    print("MySQLClient 测试脚本")
    print("=" * 60)
    
    # 1. 测试连接
    print("\n1. 测试数据库连接...")
    if client.connect():
        print("   [OK] 数据库连接成功")
    else:
        print("   [FAIL] 数据库连接失败，请检查 MySQL 服务是否运行")
        return
    
    try:
        # 2. 创建测试数据库和表
        print("\n2. 创建测试数据库和表...")
        client.execute("CREATE DATABASE IF NOT EXISTS test_db")
        client.execute("USE test_db")
        
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS users (
            id INT PRIMARY KEY AUTO_INCREMENT,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(100) UNIQUE,
            age INT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        if client.execute(create_table_sql):
            print("   [OK] 测试表创建成功")
        else:
            print("   [FAIL] 测试表创建失败")
            return
        
        # 3. 测试插入单条记录
        print("\n3. 测试插入单条记录...")
        user_data = {
            "name": "张三",
            "email": "zhangsan@example.com",
            "age": 25
        }
        user_id = client.insert("users", user_data)
        if user_id:
            print(f"   [OK] 插入成功，ID: {user_id}")
        else:
            print("   [FAIL] 插入失败")
        
        # 4. 测试批量插入
        print("\n4. 测试批量插入...")
        users_data = [
            {"name": "李四", "email": "lisi@example.com", "age": 30},
            {"name": "王五", "email": "wangwu@example.com", "age": 28},
            {"name": "赵六", "email": "zhaoliu@example.com", "age": 22},
            {"name": "钱七", "email": "qianqi@example.com", "age": 35},
            {"name": "孙八", "email": "sunba@example.com", "age": 27}
        ]
        if client.batch_insert("users", users_data):
            print(f"   [OK] 批量插入成功，共插入 {len(users_data)} 条记录")
        else:
            print("   [FAIL] 批量插入失败")
        
        # 5. 测试查询单条记录
        print("\n5. 测试查询单条记录...")
        result = client.query_one("SELECT * FROM users WHERE id = %s", (user_id,))
        if result:
            print(f"   [OK] 查询成功: {result}")
        else:
            print("   [FAIL] 查询失败")
        
        # 6. 测试查询所有记录
        print("\n6. 测试查询所有记录...")
        results = client.query_all("SELECT * FROM users ORDER BY id")
        if results:
            print(f"   [OK] 查询成功，共 {len(results)} 条记录")
            for row in results:
                print(f"     - ID: {row['id']}, 姓名: {row['name']}, 邮箱: {row['email']}")
        else:
            print("   [FAIL] 查询失败")
        
        # 7. 测试分页查询
        print("\n7. 测试分页查询...")
        page_result = client.query_with_pagination(
            "SELECT * FROM users ORDER BY id",
            page=1,
            page_size=3
        )
        if page_result["data"]:
            print(f"   [OK] 分页查询成功")
            print(f"     总记录数: {page_result['total']}")
            print(f"     当前页: {page_result['page']}/{page_result['total_pages']}")
            print(f"     每页大小: {page_result['page_size']}")
            for row in page_result["data"]:
                print(f"     - ID: {row['id']}, 姓名: {row['name']}")
        else:
            print("   [FAIL] 分页查询失败")
        
        # 8. 测试更新记录
        print("\n8. 测试更新记录...")
        update_data = {"age": 26, "name": "张三更新"}
        affected_rows = client.update("users", update_data, "id = %s", (user_id,))
        if affected_rows > 0:
            print(f"   [OK] 更新成功，影响 {affected_rows} 行")
            
            # 验证更新结果
            updated = client.query_one("SELECT * FROM users WHERE id = %s", (user_id,))
            print(f"   [OK] 更新后数据: {updated}")
        else:
            print("   [FAIL] 更新失败")
        
        # 9. 测试事务
        print("\n9. 测试事务...")
        transaction_sqls = [
            ("INSERT INTO users (name, email, age) VALUES (%s, %s, %s)", 
             ("事务测试1", "transaction1@example.com", 40)),
            ("INSERT INTO users (name, email, age) VALUES (%s, %s, %s)", 
             ("事务测试2", "transaction2@example.com", 45)),
            ("UPDATE users SET age = age + 1 WHERE name = %s", ("张三更新",))
        ]
        if client.transaction(transaction_sqls):
            print("   [OK] 事务执行成功")
            
            # 验证事务结果
            count = client.query_one("SELECT COUNT(*) as cnt FROM users WHERE name LIKE '事务%'")
            print(f"   [OK] 事务插入记录数: {count['cnt']}")
        else:
            print("   [FAIL] 事务执行失败")
        
        # 10. 测试获取表结构
        print("\n10. 测试获取表结构...")
        columns = client.get_table_columns("users")
        if columns:
            print("   [OK] 获取表结构成功")
            print("     字段名 | 类型 | 是否为空 | 键 | 默认值 | 额外信息")
            print("     " + "-" * 50)
            for col in columns:
                print(f"     {col['Field']} | {col['Type']} | {col['Null']} | {col['Key']} | {col['Default']} | {col['Extra']}")
        else:
            print("   [FAIL] 获取表结构失败")
        
        # 11. 测试删除记录
        print("\n11. 测试删除记录...")
        delete_rows = client.delete("users", "name LIKE %s", ("事务%",))
        if delete_rows > 0:
            print(f"   [OK] 删除成功，删除 {delete_rows} 条记录")
        else:
            print("   [FAIL] 删除失败")
        
        # 12. 测试上下文管理器
        print("\n12. 测试上下文管理器...")
        with MySQLClient(host="localhost", user="root", password="root", database="test_db") as ctx_client:
            count = ctx_client.query_one("SELECT COUNT(*) as cnt FROM users")
            print(f"   [OK] 上下文管理器工作正常，当前记录数: {count['cnt']}")
        
        # 清理测试数据
        print("\n13. 清理测试数据...")
        client.execute("DROP DATABASE IF EXISTS test_db")
        print("   [OK] 测试数据库已删除")
        
    finally:
        # 关闭连接
        client.close()
        print("\n[OK] 测试完成，连接已关闭")


if __name__ == "__main__":
    test_mysql_client()
