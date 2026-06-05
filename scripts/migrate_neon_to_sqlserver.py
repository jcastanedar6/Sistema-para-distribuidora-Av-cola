#!/usr/bin/env python3
"""Migrate data from Neon (PostgreSQL) to local SQL Server."""
import subprocess
import json

import psycopg2

NEON_URL = "postgresql://neondb_owner:npg_3thmzb0adiYp@ep-withered-waterfall-am29xk91-pooler.c-5.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

TABLES = [
    "roles",
    "usuarios",
    "clientes",
    "proveedores",
    "productos",
    "facturas_venta",
    "detalle_factura_venta",
    "facturas_proveedor",
    "detalle_factura_proveedor",
    "pagos_factura",
]


def _sqlcmd(sql: str):
    proc = subprocess.run(
        [
            "docker", "exec", "sqlserver",
            "/opt/mssql-tools18/bin/sqlcmd",
            "-S", "localhost", "-U", "sa", "-P", "SqlServer2024!",
            "-No", "-d", "pollo_mayoreo",
            "-Q", sql,
        ],
        capture_output=True, text=True, timeout=30,
    )
    out = (proc.stderr or "") + (proc.stdout or "")
    if "Msg " in out and "Level " in out:
        print(f"  ERROR: {out.strip()[:200]}")
        return None
    return proc.stdout


def _escape(val):
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "1" if val else "0"
    if isinstance(val, (int, float)):
        return str(val)
    s = str(val).replace("'", "''")
    return f"N'{s}'"


def _migrate_table(name: str, cur):
    cur.execute(f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name='{name}' AND table_schema='public' ORDER BY ordinal_position")
    cols = [row[0] for row in cur.fetchall()]
    col_list = ", ".join(cols)

    cur.execute(f"SELECT * FROM {name} ORDER BY 1")
    rows = cur.fetchall()
    if not rows:
        print(f"  {name}: 0 filas (vacía)")
        return

    batch = []
    for row in rows:
        vals = ", ".join(_escape(v) for v in row)
        batch.append(f"INSERT INTO {name} ({col_list}) VALUES ({vals});")

    BATCH_SIZE = 50
    total = 0
    for i in range(0, len(batch), BATCH_SIZE):
        chunk = batch[i : i + BATCH_SIZE]
        sql = "\n".join(chunk)
        out = _sqlcmd(sql)
        total += len(chunk)
        print(f"  {name}: {total}/{len(rows)}  ", end="\r")

    print(f"  {name}: {len(rows)} filas insertadas")


def main():
    conn = psycopg2.connect(NEON_URL)
    cur = conn.cursor()

    _sqlcmd("""IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='pagos_factura' AND xtype='U')
        CREATE TABLE pagos_factura (
            id uniqueidentifier PRIMARY KEY DEFAULT NEWID(),
            factura_id uniqueidentifier NOT NULL REFERENCES facturas_venta(id),
            monto decimal(12,2) NOT NULL,
            numero_documento nvarchar(100),
            notas nvarchar(500),
            usuario_id uniqueidentifier,
            created_at datetime2 DEFAULT GETDATE()
        );
        IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_pagos_factura_factura_id')
            CREATE INDEX IX_pagos_factura_factura_id ON pagos_factura(factura_id);
    """)
    _sqlcmd("DELETE FROM pagos_factura")
    _sqlcmd("DELETE FROM detalle_factura_proveedor")
    _sqlcmd("DELETE FROM detalle_factura_venta")
    _sqlcmd("DELETE FROM facturas_proveedor")
    _sqlcmd("DELETE FROM facturas_venta")
    _sqlcmd("DELETE FROM productos")
    _sqlcmd("DELETE FROM proveedores")
    _sqlcmd("DELETE FROM clientes")
    _sqlcmd("DELETE FROM usuarios")
    _sqlcmd("DELETE FROM roles; DBCC CHECKIDENT ('roles', RESEED, 0); SET IDENTITY_INSERT roles ON; INSERT INTO roles (id, nombre, descripcion) VALUES (1,'admin','Acceso total'), (2,'ventas','Modulo ventas'), (3,'gerencia','Reportes'); SET IDENTITY_INSERT roles OFF")

    for table in TABLES:
        if table == "roles":
            continue
        _migrate_table(table, cur)

    cur.close()
    conn.close()
    print("\nMigración completada.")


if __name__ == "__main__":
    main()
