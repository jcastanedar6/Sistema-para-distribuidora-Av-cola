"""
Setup MongoDB Atlas — Pollo al Mayoreo Tampiqueño
Crea colecciones e índices. Ejecutar una sola vez.

Uso:
  MONGO_URL="mongodb+srv://..." python scripts/setup_mongo.py
"""

import os
import sys

import pymongo

MONGO_URL = os.environ.get("MONGO_URL")
MONGO_DB  = os.environ.get("MONGO_DB", "pollo_mayoreo")

if not MONGO_URL:
    print("ERROR: MONGO_URL no definida")
    sys.exit(1)

client = pymongo.MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
db = client[MONGO_DB]

# Verificar conexión
client.admin.command("ping")
print(f"Conectado a MongoDB Atlas — base: {MONGO_DB}")

# ── Colecciones e índices ──────────────────────────────────────────────────────

db.roles.drop()
db.roles.insert_many([
    {"_id": 1, "nombre": "admin",    "descripcion": "Acceso total al sistema",       "is_active": True},
    {"_id": 2, "nombre": "ventas",   "descripcion": "Módulo de ventas y facturas",    "is_active": True},
    {"_id": 3, "nombre": "gerencia", "descripcion": "Reportes y dashboards",          "is_active": True},
])
print("✓ roles")

db.usuarios.create_index("correo", unique=True)
db.usuarios.create_index("rol_id")
print("✓ usuarios — índices creados")

db.clientes.create_index("nit")
db.clientes.create_index([("nombre", pymongo.ASCENDING)])
db.clientes.create_index("is_active")
print("✓ clientes — índices creados")

db.proveedores.create_index("nit")
db.proveedores.create_index("is_active")
print("✓ proveedores — índices creados")

db.productos.create_index("codigo", unique=True, sparse=True)
db.productos.create_index("tipo")
db.productos.create_index("is_active")
print("✓ productos — índices creados")

db.facturas_venta.create_index("numero_factura", unique=True)
db.facturas_venta.create_index([("cliente_id", pymongo.ASCENDING), ("estado", pymongo.ASCENDING)])
db.facturas_venta.create_index("fecha_emision")
db.facturas_venta.create_index("is_active")
print("✓ facturas_venta — índices creados")

db.detalle_factura_venta.create_index("factura_id")
db.detalle_factura_venta.create_index("producto_id")
print("✓ detalle_factura_venta — índices creados")

db.facturas_proveedor.create_index("numero_factura")
db.facturas_proveedor.create_index([("proveedor_id", pymongo.ASCENDING), ("estado", pymongo.ASCENDING)])
db.facturas_proveedor.create_index("is_active")
print("✓ facturas_proveedor — índices creados")

db.detalle_factura_proveedor.create_index("factura_id")
print("✓ detalle_factura_proveedor — índices creados")

print("\nSetup completo. Colecciones listas en MongoDB Atlas.")
client.close()
