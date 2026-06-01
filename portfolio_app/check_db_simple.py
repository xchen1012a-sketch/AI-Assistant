"""
Simple database consistency check without emoji characters
"""
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from portfolio_app.database import DB_PATH as database_py_path, engine as database_engine
from portfolio_app.core.config import settings
from portfolio_app.core.db import DATABASE_URL as core_db_url
from sqlalchemy import text, inspect

print("=" * 60)
print("Database Connection Consistency Check")
print("=" * 60)

# Check paths
print("\n1. database.py path:")
print(f"   {database_py_path.resolve()}")
print(f"   Exists: {database_py_path.exists()}")

print("\n2. core/config.py path:")
config_path = settings.database_url_resolved.replace("sqlite:///", "")
print(f"   {Path(config_path).resolve()}")

print("\n3. core/db.py path:")
core_path = core_db_url.replace("sqlite:///", "")
print(f"   {Path(core_path).resolve()}")

# Check if all paths are the same
paths = [
    str(database_py_path.resolve()),
    str(Path(config_path).resolve()),
    str(Path(core_path).resolve())
]

print("\n" + "=" * 60)
if len(set(paths)) == 1:
    print("RESULT: All configurations point to the same database file")
    print(f"Database: {paths[0]}")
else:
    print("WARNING: Configurations point to different database files!")
    for i, p in enumerate(paths, 1):
        print(f"  {i}. {p}")

# Check database structure
print("\n" + "=" * 60)
print("Database Structure Check")
print("=" * 60)

inspector = inspect(database_engine)
tables = inspector.get_table_names()

print(f"\nTotal tables: {len(tables)}")
print("\nAll tables:")
for table in sorted(tables):
    print(f"  - {table}")

# Check required tables
required_tables = ['app_configs', 'projects', 'project_detail_pages', 'list_items', 'leads']
print("\nRequired tables check:")
all_present = True
for table in required_tables:
    present = table in tables
    status = "[OK]" if present else "[MISSING]"
    print(f"  {status} {table}")
    if not present:
        all_present = False

# Check data integrity
print("\n" + "=" * 60)
print("Data Integrity Check")
print("=" * 60)

with database_engine.connect() as conn:
    projects_count = conn.execute(text("SELECT COUNT(*) FROM projects")).scalar()
    print(f"\nProjects: {projects_count}")
    
    pages_count = conn.execute(text("SELECT COUNT(*) FROM project_detail_pages")).scalar()
    print(f"Project detail pages: {pages_count}")
    
    orphan_pages = conn.execute(text("""
        SELECT COUNT(*) FROM project_detail_pages 
        WHERE project_id NOT IN (SELECT id FROM projects)
    """)).scalar()
    
    if orphan_pages > 0:
        print(f"[WARNING] Found {orphan_pages} orphan detail pages (no matching project)")
    else:
        print(f"[OK] All detail pages have matching projects")
    
    projects_without_pages = conn.execute(text("""
        SELECT COUNT(*) FROM projects 
        WHERE id NOT IN (SELECT project_id FROM project_detail_pages)
    """)).scalar()
    
    if projects_without_pages > 0:
        print(f"[INFO] Found {projects_without_pages} projects without detail pages")
    else:
        print(f"[OK] All projects have detail pages")
    
    list_categories = conn.execute(text("""
        SELECT category, COUNT(*) as count 
        FROM list_items 
        GROUP BY category
    """)).fetchall()
    
    print(f"\nList items by category:")
    for category, count in list_categories:
        print(f"  - {category}: {count}")
    
    configs = conn.execute(text("SELECT key FROM app_configs")).fetchall()
    print(f"\nConfiguration keys:")
    for (key,) in configs:
        print(f"  - {key}")
    
    leads_count = conn.execute(text("SELECT COUNT(*) FROM leads")).scalar()
    print(f"\nContact form submissions: {leads_count}")

# Check main.py imports
print("\n" + "=" * 60)
print("main.py Import Check")
print("=" * 60)

main_py_path = Path(__file__).parent / "main.py"
with open(main_py_path, 'r', encoding='utf-8') as f:
    content = f.read()

if 'from portfolio_app.database import' in content:
    print("\n[OK] main.py uses portfolio_app.database")

if 'from portfolio_app.core.db import' in content:
    print("[INFO] main.py also imports portfolio_app.core.db")

# Summary
print("\n" + "=" * 60)
print("Summary")
print("=" * 60)

if len(set(paths)) == 1 and all_present:
    print("\n[SUCCESS] Database configuration is consistent")
    print(f"All modules use the same database: {paths[0]}")
    print("Data connection is working properly")
else:
    print("\n[WARNING] Found configuration issues")
    print("Recommendation: Use portfolio_app.database module consistently")

print("\n" + "=" * 60)
