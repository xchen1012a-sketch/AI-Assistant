"""
数据库迁移脚本 - 将旧表结构迁移到新表结构
"""
import sqlite3
import sys
from pathlib import Path

# 数据库路径
DB_PATH = Path(__file__).parent / "portfolio.db"


def migrate_database():
    """迁移数据库到新结构"""
    print(f"正在迁移数据库: {DB_PATH}")
    
    if not DB_PATH.exists():
        print("数据库文件不存在，将创建新数据库")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # 1. 检查 projects 表结构
        cursor.execute("PRAGMA table_info(projects)")
        columns = {row[1]: row for row in cursor.fetchall()}
        print(f"\n当前 projects 表有 {len(columns)} 列")
        
        # 2. 备份旧数据
        print("\n备份旧数据...")
        cursor.execute("SELECT * FROM projects")
        old_projects = cursor.fetchall()
        print(f"找到 {len(old_projects)} 条项目记录")
        
        # 3. 重命名旧表
        print("\n重命名旧表...")
        cursor.execute("ALTER TABLE projects RENAME TO projects_old")
        
        # 4. 创建新表结构
        print("创建新表结构...")
        cursor.execute("""
            CREATE TABLE projects (
                id INTEGER PRIMARY KEY,
                title VARCHAR DEFAULT '',
                summary TEXT DEFAULT '',
                page_content TEXT DEFAULT '',
                preview_image_url VARCHAR DEFAULT '',
                metric_1_label VARCHAR DEFAULT '',
                metric_1_value VARCHAR DEFAULT '',
                metric_2_label VARCHAR DEFAULT '',
                metric_2_value VARCHAR DEFAULT '',
                metric_3_label VARCHAR DEFAULT '',
                metric_3_value VARCHAR DEFAULT ''
            )
        """)
        
        # 5. 迁移数据
        print("迁移数据...")
        for row in old_projects:
            old_id = row[0]
            old_title = row[1] if len(row) > 1 else ""
            old_summary = row[2] if len(row) > 2 else ""
            old_details = row[3] if len(row) > 3 else ""  # 旧的 details 字段
            old_preview_image = row[9] if len(row) > 9 else ""
            
            # 将 details 迁移到 page_content
            cursor.execute("""
                INSERT INTO projects 
                (id, title, summary, page_content, preview_image_url)
                VALUES (?, ?, ?, ?, ?)
            """, (old_id, old_title, old_summary, old_details, old_preview_image))
        
        print(f"成功迁移 {len(old_projects)} 条记录")
        
        # 6. 删除旧表
        print("\n删除旧表...")
        cursor.execute("DROP TABLE projects_old")
        
        # 7. 检查其他表是否需要迁移
        print("\n检查其他表...")
        
        # 确保 project_detail_pages 表存在
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS project_detail_pages (
                id INTEGER PRIMARY KEY,
                project_id INTEGER UNIQUE NOT NULL,
                route_slug VARCHAR(180) UNIQUE NOT NULL DEFAULT '',
                page_title VARCHAR(220) DEFAULT '',
                page_subtitle TEXT DEFAULT '',
                page_content TEXT DEFAULT '',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 确保 app_configs 表存在
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_configs (
                key VARCHAR PRIMARY KEY,
                value JSON NOT NULL
            )
        """)
        
        # 确保 list_items 表存在且有 tags 列
        cursor.execute("PRAGMA table_info(list_items)")
        list_columns = {row[1]: row for row in cursor.fetchall()}
        
        if not list_columns:
            cursor.execute("""
                CREATE TABLE list_items (
                    id INTEGER PRIMARY KEY,
                    category VARCHAR,
                    title VARCHAR DEFAULT '',
                    desc TEXT DEFAULT '',
                    image_url VARCHAR DEFAULT '',
                    tags TEXT DEFAULT ''
                )
            """)
            cursor.execute("CREATE INDEX idx_list_items_category ON list_items(category)")
        elif 'tags' not in list_columns:
            print("为 list_items 表添加 tags 列...")
            cursor.execute("ALTER TABLE list_items ADD COLUMN tags TEXT DEFAULT ''")
        
        # 确保 leads 表存在
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY,
                name VARCHAR DEFAULT '',
                email VARCHAR DEFAULT '',
                message TEXT DEFAULT '',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        print("\n✓ 数据库迁移成功！")
        
    except Exception as e:
        conn.rollback()
        print(f"\n✗ 迁移失败: {e}")
        print("\n正在回滚...")
        
        # 尝试恢复
        try:
            cursor.execute("DROP TABLE IF EXISTS projects")
            cursor.execute("ALTER TABLE projects_old RENAME TO projects")
            conn.commit()
            print("已回滚到原始状态")
        except:
            print("回滚失败，请手动检查数据库")
        
        sys.exit(1)
    
    finally:
        conn.close()


if __name__ == "__main__":
    migrate_database()
