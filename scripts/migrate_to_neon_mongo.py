"""
migrate_to_neon_mongo.py
Lee TODO de SQL Server y replica en Neon y MongoDB.

Correr DENTRO del contenedor backend:
  docker exec pollo-mayoreo-backend-1 python /tmp/migrate_to_neon_mongo.py
"""

import os
from decimal import Decimal
from datetime import datetime

import pyodbc
import psycopg2
from pymongo import MongoClient

SQLSERVER_DSN = os.environ["SQLSERVER_DSN"]
NEON_URL      = os.environ["NEON_URL"]
MONGO_URL     = os.environ["MONGO_URL"]
MONGO_DB_NAME = os.environ.get("MONGO_DB", "pollo_mayoreo")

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
]

UUID_FK_FIELDS = {"cliente_id", "proveedor_id", "factura_id", "producto_id", "created_by"}


def to_py(val):
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, (bytearray, bytes)):
        return str(val)
    return val


def read_sql_server():
    print("=== SQL Server → leyendo datos ===")
    conn = pyodbc.connect(SQLSERVER_DSN)
    cur  = conn.cursor()
    data = {}
    for table in TABLES:
        cur.execute(f"SELECT * FROM {table}")
        cols = [c[0] for c in cur.description]
        rows = [{c: to_py(v) for c, v in zip(cols, row)} for row in cur.fetchall()]
        data[table] = rows
        print(f"  {table}: {len(rows)} filas")
    conn.close()
    print()
    return data


def migrate_neon(data):
    print("=== Neon (PostgreSQL) → migrando ===")
    conn = psycopg2.connect(NEON_URL)
    conn.autocommit = False
    cur  = conn.cursor()

    cur.execute("""
        TRUNCATE TABLE
            detalle_factura_proveedor,
            detalle_factura_venta,
            facturas_proveedor,
            facturas_venta,
            productos,
            proveedores,
            clientes,
            usuarios,
            roles
        RESTART IDENTITY CASCADE
    """)
    print("  Tablas truncadas.")

    for table in TABLES:
        rows = data[table]
        if not rows:
            print(f"  {table}: vacío, skip")
            continue
        cols    = list(rows[0].keys())
        col_str = ", ".join(cols)
        ph      = ", ".join(["%s"] * len(cols))
        sql     = f"INSERT INTO {table} ({col_str}) VALUES ({ph}) ON CONFLICT DO NOTHING"
        for row in rows:
            cur.execute(sql, [row[c] for c in cols])
        print(f"  {table}: {len(rows)} filas insertadas")

    # Resincronizar secuencia de roles (SERIAL)
    cur.execute("SELECT setval('roles_id_seq', (SELECT MAX(id) FROM roles))")

    conn.commit()
    conn.close()
    print()


def migrate_mongo(data):
    print("=== MongoDB → migrando ===")
    client = MongoClient(MONGO_URL)
    mdb    = client[MONGO_DB_NAME]

    for table in TABLES:
        rows = data[table]
        col  = mdb[table]
        col.drop()
        if not rows:
            print(f"  {table}: vacío, skip")
            continue
        docs = []
        for row in rows:
            doc = dict(row)
            if "id" in doc:
                doc["_id"] = str(doc.pop("id"))
            for fk in UUID_FK_FIELDS:
                if fk in doc and doc[fk] is not None:
                    doc[fk] = str(doc[fk])
            docs.append(doc)
        col.insert_many(docs, ordered=False)
        print(f"  {table}: {len(docs)} documentos insertados")

    client.close()
    print()


if __name__ == "__main__":
    data = read_sql_server()
    migrate_neon(data)
    migrate_mongo(data)
    print("Migración completa.")
