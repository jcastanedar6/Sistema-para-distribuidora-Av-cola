#!/usr/bin/env python3
"""Migrate pagos_factura from Neon to SQL Server."""
import subprocess

import psycopg2

NEON_URL = "postgresql://neondb_owner:npg_3thmzb0adiYp@ep-withered-waterfall-am29xk91-pooler.c-5.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"


def _sqlcmd(sql: str):
    proc = subprocess.run(
        [
            "docker", "exec", "sqlserver",
            "/opt/mssql-tools18/bin/sqlcmd",
            "-S", "localhost", "-U", "sa", "-P", "SqlServer2024!",
            "-No", "-d", "pollo_mayoreo",
            "-Q", sql,
        ],
        capture_output=True, text=True, timeout=15,
    )
    out = proc.stdout + proc.stderr
    if "Msg " in out and "Level " in out:
        print(f"  ERROR: {out.strip()[:200]}")
        return False
    return True


def _escape(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v).replace("'", "''")
    return f"N'{s}'"


def main():
    conn = psycopg2.connect(NEON_URL)
    cur = conn.cursor()
    cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='pagos_factura' AND table_schema='public' ORDER BY ordinal_position")
    cols = [r[0] for r in cur.fetchall()]

    cur.execute("SELECT * FROM pagos_factura ORDER BY created_at")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    if not rows:
        print("pagos_factura: vacia en Neon")
        return

    col_list = ", ".join(cols)
    for row in rows:
        val_list = ", ".join(_escape(v) for v in row)
        sql = f"INSERT INTO pagos_factura ({col_list}) VALUES ({val_list});"
        if _sqlcmd(sql):
            print(".", end="", flush=True)
    print(f"\npagos_factura: {len(rows)} registros migrados")


if __name__ == "__main__":
    main()
