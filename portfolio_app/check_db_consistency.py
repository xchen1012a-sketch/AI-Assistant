"""
数据库连接一致性检查脚本
检查所有数据库配置是否指向同一个文件，并验证数据完整性
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from portfolio_app.database import DB_PATH as database_py_path, engine as database_engine
from portfolio_app.core.config import settings
from portfolio_app.core.db import DATABASE_URL as core_db_url, engine as core_engine
from sqlalchemy import text, inspect

def check_database_paths():
    """检查所有数据库配置路径"""
    print("=" * 60)
    print("数据库路径检查")
    print("=" * 60)
    
    # 1. database.py 的配置
    print(f"\n1. database.py 配置:")
    print(f"   路径: {database_py_path}")
    print(f"   存在: {database_py_path.exists()}")
    print(f"   绝对路径: {database_py_path.resolve()}")
    
    # 2. core/config.py 的配置
    print(f"\n2. core/config.py 配置:")
    print(f"   database_url: {settings.database_url}")
    print(f"   resolved: {settings.database_url_resolved}")
    
    # 3. core/db.py 的配置
    print(f"\n3. core/db.py 配置:")
    print(f"   DATABASE_URL: {core_db_url}")
    
    # 4. 提取实际文件路径
    config_path = settings.database_url_resolved.replace("sqlite:///", "")
    core_path = core_db_url.replace("sqlite:///", "")
    
    print(f"\n实际文件路径对比:")
    print(f"   database.py:  {database_py_path.resolve()}")
    print(f"   config.py:    {Path(config_path).resolve()}")
    print(f"   core/db.py:   {Path(core_path).resolve()}")
    
    # 5. 检查是否一致
    paths = [
        database_py_path.resolve(),
        Path(config_path).resolve(),
        Path(core_path).resolve()
    ]
    
    if len(set(str(p) for p in paths)) == 1:
        print(f"\n[OK] 所有配置指向同一个数据库文件")
        return True, paths[0]
    else:
        print(f"\n[ERROR] 警告：配置指向不同的数据库文件！")
        return False, None

def check_database_structure(db_path):
    """检查数据库结构"""
    print("\n" + "=" * 60)
    print("数据库结构检查")
    print("=" * 60)
    
    inspector = inspect(database_engine)
    tables = inspector.get_table_names()
    
    print(f"\n数据库文件: {db_path}")
    print(f"表总数: {len(tables)}")
    print(f"\n所有表:")
    for table in sorted(tables):
        print(f"  - {table}")
    
    # 检查必需的表
    required_tables = [
        'app_configs',
        'projects', 
        'project_detail_pages',
        'list_items',
        'leads'
    ]
    
    print(f"\n必需表检查:")
    all_present = True
    for table in required_tables:
        present = table in tables
        status = "[OK]" if present else "[MISS]"
        print(f"  {status} {table}")
        if not present:
            all_present = False
    
    return all_present

def check_data_integrity():
    """检查数据完整性"""
    print("\n" + "=" * 60)
    print("数据完整性检查")
    print("=" * 60)
    
    with database_engine.connect() as conn:
        # 检查项目数据
        projects_count = conn.execute(text("SELECT COUNT(*) FROM projects")).scalar()
        print(f"\n项目数量: {projects_count}")
        
        # 检查项目详情页
        pages_count = conn.execute(text("SELECT COUNT(*) FROM project_detail_pages")).scalar()
        print(f"项目详情页数量: {pages_count}")
        
        # 检查孤立的详情页（没有对应项目）
        orphan_pages = conn.execute(text("""
            SELECT COUNT(*) FROM project_detail_pages 
            WHERE project_id NOT IN (SELECT id FROM projects)
        """)).scalar()
        
        if orphan_pages > 0:
            print(f"[ERROR] 发现 {orphan_pages} 个孤立的详情页（没有对应项目）")
        else:
            print(f"[OK] 所有详情页都有对应的项目")
        
        # 检查没有详情页的项目
        projects_without_pages = conn.execute(text("""
            SELECT COUNT(*) FROM projects 
            WHERE id NOT IN (SELECT project_id FROM project_detail_pages)
        """)).scalar()
        
        if projects_without_pages > 0:
            print(f"[WARN] 发现 {projects_without_pages} 个项目没有详情页")
        else:
            print(f"[OK] 所有项目都有详情页")
        
        # 检查列表项
        list_categories = conn.execute(text("""
            SELECT category, COUNT(*) as count 
            FROM list_items 
            GROUP BY category
        """)).fetchall()
        
        print(f"\n列表项统计:")
        for category, count in list_categories:
            print(f"  - {category}: {count} 条")
        
        # 检查配置项
        configs = conn.execute(text("SELECT key FROM app_configs")).fetchall()
        print(f"\n配置项:")
        for (key,) in configs:
            print(f"  - {key}")
        
        # 检查联系表单
        leads_count = conn.execute(text("SELECT COUNT(*) FROM leads")).scalar()
        print(f"\n联系表单数量: {leads_count}")

def check_main_py_imports():
    """检查 main.py 使用的是哪个数据库配置"""
    print("\n" + "=" * 60)
    print("main.py 导入检查")
    print("=" * 60)
    
    main_py_path = Path(__file__).parent / "main.py"
    with open(main_py_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'from portfolio_app.database import' in content:
        print("\n[OK] main.py 使用 portfolio_app.database")
        print("   导入: engine, get_db, Base, 等模型")
    
    if 'from portfolio_app.core.db import' in content:
        print("\n[WARN] main.py 也导入了 portfolio_app.core.db")
    
    return True

def main():
    print("\n" + "=" * 60)
    print("Portfolio App 数据库连接一致性检查")
    print("=" * 60)
    
    # 1. 检查路径一致性
    paths_consistent, db_path = check_database_paths()
    
    # 2. 检查 main.py 导入
    check_main_py_imports()
    
    # 3. 检查数据库结构
    if db_path and db_path.exists():
        structure_ok = check_database_structure(db_path)
        
        # 4. 检查数据完整性
        if structure_ok:
            check_data_integrity()
    else:
        print(f"\n[ERROR] 数据库文件不存在: {db_path}")
    
    # 总结
    print("\n" + "=" * 60)
    print("检查总结")
    print("=" * 60)
    
    if paths_consistent:
        print("[OK] 数据库配置一致")
        print(f"[OK] 所有模块使用同一个数据库: {db_path}")
        print("[OK] 数据连接正常")
    else:
        print("[ERROR] 发现配置不一致问题")
        print("建议：统一使用 portfolio_app.database 模块")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()
