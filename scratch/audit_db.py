import psycopg
from datetime import datetime, timezone

print("=== CHECKING POSTGRESQL DIRECTLY ===")
for dbname in ["zeyn_ai", "zeyn_mock"]:
    conn = psycopg.connect(f"postgresql://postgres:ZEYN@localhost:5432/{dbname}")
    cur = conn.cursor()
    print(f"\n--- Database: {dbname} ---")
    cur.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        ORDER BY table_name;
    """)
    tables = [r[0] for r in cur.fetchall()]
    print(f"Tables found: {tables}")
    for t in tables:
        cur.execute(f"SELECT COUNT(*) FROM {t};")
        cnt = cur.fetchone()[0]
        # Check latest timestamp if exists
        cur.execute(f"""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = '{t}' AND (column_name LIKE '%time%' OR column_name LIKE '%date%' OR column_name LIKE '%created%');
        """)
        time_cols = [r[0] for r in cur.fetchall()]
        latest_time = None
        if time_cols:
            col = time_cols[0]
            cur.execute(f"SELECT MAX({col}) FROM {t};")
            latest_time = cur.fetchone()[0]
        print(f"  {t:<25}: {cnt} rows | Latest timestamp: {latest_time}")
    cur.close()
    conn.close()
