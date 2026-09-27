import os
import sys

# Ensure Windows discovers PostgreSQL libpq DLL and uses AppLocker-safe pure-python psycopg
if sys.platform == "win32":
    for pg_bin in [
        r"C:\Program Files\PostgreSQL\18\bin",
        r"C:\Program Files\PostgreSQL\17\bin",
        r"C:\Program Files\PostgreSQL\16\bin",
    ]:
        if os.path.exists(pg_bin) and pg_bin not in os.environ.get("PATH", ""):
            os.environ["PATH"] = pg_bin + ";" + os.environ.get("PATH", "")
            try:
                os.add_dll_directory(pg_bin)
            except Exception:
                pass
            break
    os.environ.setdefault("PSYCOPG_IMPL", "python")
