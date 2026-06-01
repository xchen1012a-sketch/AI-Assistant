import sqlite3

conn = sqlite3.connect('portfolio.db')
cursor = conn.cursor()

print("All tables:")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
for row in cursor.fetchall():
    print(f"  - {row[0]}")

print("\nProjects table structure:")
cursor.execute("PRAGMA table_info(projects)")
for row in cursor.fetchall():
    print(f"  {row[1]} ({row[2]})")

print("\nProject detail pages table structure:")
cursor.execute("PRAGMA table_info(project_detail_pages)")
for row in cursor.fetchall():
    print(f"  {row[1]} ({row[2]})")

conn.close()
print("\nDatabase structure verified!")
