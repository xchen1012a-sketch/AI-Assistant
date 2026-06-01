"""
SQLite 数据库完整性和连通性检查
检查数据库文件的物理完整性、连接状态和数据一致性
"""
import sys
import sqlite3
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from portfolio_app.database import DB_PATH, SQLALCHEMY_DATABASE_URL

def check_sqlite_file():
    """检查 SQLite 数据库文件"""
    print("=" * 60)
    print("SQLite 数据库文件检查")
    print("=" * 60)
    
    print(f"\n数据库路径: {DB_PATH}")
    print(f"数据库URL: {SQLALCHEMY_DATABASE_URL}")
    print(f"文件存在: {DB_PATH.exists()}")
    
    if DB_PATH.exists():
        file_size = DB_PATH.stat().st_size
        print(f"文件大小: {file_size:,} bytes ({file_size / 1024:.2f} KB)")
        print(f"文件权限: {oct(DB_PATH.stat().st_mode)[-3:]}")
    else:
        print("[ERROR] 数据库文件不存在！")
        return False
    
    return True

def check_sqlite_integrity():
    """运行 SQLite 内置的完整性检查"""
    print("\n" + "=" * 60)
    print("SQLite PRAGMA integrity_check")
    print("=" * 60)
    
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        # 运行完整性检查
        cursor.execute("PRAGMA integrity_check")
        result = cursor.fetchone()
        
        if result and result[0] == "ok":
            print("\n[OK] 数据库完整性检查通过")
            return True
        else:
            print(f"\n[ERROR] 数据库完整性检查失败: {result}")
            return False
            
    except sqlite3.Error as e:
        print(f"\n[ERROR] 无法连接数据库: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def check_sqlite_schema():
    """检查数据库架构"""
    print("\n" + "=" * 60)
    print("数据库架构检查")
    print("=" * 60)
    
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        # 获取所有表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = cursor.fetchall()
        
        print(f"\n表总数: {len(tables)}")
        print("\n所有表:")
        for (table_name,) in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            print(f"  - {table_name}: {count} 条记录")
        
        return True
        
    except sqlite3.Error as e:
        print(f"\n[ERROR] 架构检查失败: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def check_sqlite_indexes():
    """检查索引"""
    print("\n" + "=" * 60)
    print("索引检查")
    print("=" * 60)
    
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT name, tbl_name 
            FROM sqlite_master 
            WHERE type='index' 
            ORDER BY tbl_name, name
        """)
        indexes = cursor.fetchall()
        
        print(f"\n索引总数: {len(indexes)}")
        
        current_table = None
        for idx_name, tbl_name in indexes:
            if tbl_name != current_table:
                print(f"\n表 {tbl_name}:")
                current_table = tbl_name
            print(f"  - {idx_name}")
        
        return True
        
    except sqlite3.Error as e:
        print(f"\n[ERROR] 索引检查失败: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def check_foreign_keys():
    """检查外键约束"""
    print("\n" + "=" * 60)
    print("外键约束检查")
    print("=" * 60)
    
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        # 检查外键是否启用
        cursor.execute("PRAGMA foreign_keys")
        fk_enabled = cursor.fetchone()[0]
        print(f"\n外键约束状态: {'启用' if fk_enabled else '禁用'}")
        
        # 检查外键完整性
        cursor.execute("PRAGMA foreign_key_check")
        violations = cursor.fetchall()
        
        if violations:
            print(f"\n[WARNING] 发现 {len(violations)} 个外键约束违规:")
            for v in violations:
                print(f"  - {v}")
        else:
            print("\n[OK] 所有外键约束正常")
        
        return len(violations) == 0
        
    except sqlite3.Error as e:
        print(f"\n[ERROR] 外键检查失败: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def check_connection_pool():
    """检查 SQLAlchemy 连接池"""
    print("\n" + "=" * 60)
    print("SQLAlchemy 连接池检查")
    print("=" * 60)
    
    try:
        from portfolio_app.database import engine
        from sqlalchemy import text
        
        # 测试连接
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
            if result == 1:
                print("\n[OK] SQLAlchemy 引擎连接正常")
            
            # 获取连接池信息
            pool = engine.pool
            print(f"\n连接池状态:")
            print(f"  - 池大小: {pool.size()}")
            print(f"  - 已签出连接: {pool.checkedout()}")
            print(f"  - 溢出连接: {pool.overflow()}")
            print(f"  - 已签入连接: {pool.checkedin()}")
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] 连接池检查失败: {e}")
        return False

def check_data_consistency():
    """检查数据一致性"""
    print("\n" + "=" * 60)
    print("数据一致性检查")
    print("=" * 60)
    
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        # 检查项目和详情页的关联
        cursor.execute("""
            SELECT 
                (SELECT COUNT(*) FROM projects) as projects_count,
                (SELECT COUNT(*) FROM project_detail_pages) as pages_count,
                (SELECT COUNT(*) FROM project_detail_pages 
                 WHERE project_id NOT IN (SELECT id FROM projects)) as orphan_pages,
                (SELECT COUNT(*) FROM projects 
                 WHERE id NOT IN (SELECT project_id FROM project_detail_pages)) as projects_without_pages
        """)
        
        projects, pages, orphans, no_pages = cursor.fetchone()
        
        print(f"\n项目数据:")
        print(f"  - 项目总数: {projects}")
        print(f"  - 详情页总数: {pages}")
        
        if orphans > 0:
            print(f"  - [WARNING] 孤立详情页: {orphans}")
        else:
            print(f"  - [OK] 无孤立详情页")
        
        if no_pages > 0:
            print(f"  - [INFO] 无详情页的项目: {no_pages}")
        else:
            print(f"  - [OK] 所有项目都有详情页")
        
        # 检查 list_items 分类
        cursor.execute("""
            SELECT category, COUNT(*) 
            FROM list_items 
            GROUP BY category
        """)
        categories = cursor.fetchall()
        
        print(f"\n列表项分类:")
        for cat, count in categories:
            print(f"  - {cat}: {count} 条")
        
        # 检查配置项
        cursor.execute("SELECT key FROM app_configs")
        configs = cursor.fetchall()
        
        print(f"\n配置项:")
        for (key,) in configs:
            print(f"  - {key}")
        
        return orphans == 0
        
    except sqlite3.Error as e:
        print(f"\n[ERROR] 数据一致性检查失败: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def check_sqlite_journal():
    """检查 SQLite 日志文件"""
    print("\n" + "=" * 60)
    print("SQLite 日志文件检查")
    print("=" * 60)
    
    journal_file = DB_PATH.with_suffix('.db-journal')
    wal_file = DB_PATH.with_suffix('.db-wal')
    shm_file = DB_PATH.with_suffix('.db-shm')
    
    print(f"\n日志文件状态:")
    print(f"  - journal 文件: {'存在' if journal_file.exists() else '不存在'}")
    print(f"  - WAL 文件: {'存在' if wal_file.exists() else '不存在'}")
    print(f"  - SHM 文件: {'存在' if shm_file.exists() else '不存在'}")
    
    if journal_file.exists() or wal_file.exists():
        print("\n[INFO] 发现日志文件，可能有未完成的事务")
    else:
        print("\n[OK] 无活动日志文件")
    
    # 检查日志模式
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode")
        mode = cursor.fetchone()[0]
        print(f"\n日志模式: {mode}")
        conn.close()
    except sqlite3.Error as e:
        print(f"\n[ERROR] 无法检查日志模式: {e}")

def main():
    print("\n" + "=" * 60)
    print("SQLite 数据库完整性检查工具")
    print("=" * 60)
    
    results = []
    
    # 1. 文件检查
    results.append(("文件存在性", check_sqlite_file()))
    
    # 2. 完整性检查
    results.append(("数据库完整性", check_sqlite_integrity()))
    
    # 3. 架构检查
    results.append(("数据库架构", check_sqlite_schema()))
    
    # 4. 索引检查
    results.append(("索引状态", check_sqlite_indexes()))
    
    # 5. 外键检查
    results.append(("外键约束", check_foreign_keys()))
    
    # 6. 连接池检查
    results.append(("连接池", check_connection_pool()))
    
    # 7. 数据一致性
    results.append(("数据一致性", check_data_consistency()))
    
    # 8. 日志文件检查
    check_sqlite_journal()
    
    # 总结
    print("\n" + "=" * 60)
    print("检查总结")
    print("=" * 60)
    
    print("\n检查结果:")
    all_passed = True
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {status} {name}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("结论: SQLite 数据库连通性和完整性正常")
        print("数据库文件状态良好，可以安全使用")
    else:
        print("结论: 发现问题，建议检查失败的项目")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    main()
