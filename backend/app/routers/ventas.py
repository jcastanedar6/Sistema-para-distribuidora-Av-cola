import uuid
from datetime import datetime, date
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from app.auth.dependencies import require_role
from app.database import get_sqlserver_conn

router = APIRouter(prefix="/ventas", tags=["ventas"])

ROLES_VENTAS = ("ventas", "admin")


# ─── Schemas ─────────────────────────────────────────────────────────────────

class LineaFacturaIn(BaseModel):
    producto_id: str
    cantidad: float
    precio_unitario: float


class FacturaVentaIn(BaseModel):
    tipo_pago: str  # 'credito' | 'contado'
    cliente_id: str
    fecha_vence: Optional[date] = None
    notas: Optional[str] = None
    lineas: List[LineaFacturaIn]


class ClienteIn(BaseModel):
    nombre: str
    nit: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None
    limite_credito: float = 0.0
    dias_credito: int = 30


class ProveedorIn(BaseModel):
    nombre: str
    nit: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None


class FacturaProveedorIn(BaseModel):
    numero_factura: str
    tipo_pago: str
    proveedor_id: str
    fecha_vence: Optional[date] = None
    subtotal: float
    impuesto: float = 0.0
    notas: Optional[str] = None


# ─── Proveedores ─────────────────────────────────────────────────────────────

@router.get("/proveedores")
def listar_proveedores(payload=Depends(require_role(*ROLES_VENTAS))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, nombre, nit, direccion, telefono, correo "
            "FROM proveedores WHERE is_active=1 ORDER BY nombre"
        )
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.post("/proveedores", status_code=201)
def crear_proveedor(data: ProveedorIn, payload=Depends(require_role(*ROLES_VENTAS))):
    pid = str(uuid.uuid4())
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO proveedores (id, nombre, nit, direccion, telefono, correo, created_by) "
            "VALUES (?,?,?,?,?,?,?)",
            (pid, data.nombre, data.nit, data.direccion, data.telefono, data.correo, payload["sub"]),
        )
        db.commit()
    return {"id": pid, "nombre": data.nombre}


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _calcular_linea(precio_unitario: float, cantidad: float) -> dict:
    precio_costo = round(precio_unitario * 0.85, 2)
    margen = round(precio_unitario - precio_costo, 2)
    subtotal_linea = round(precio_unitario * cantidad, 2)
    return {"precio_costo": precio_costo, "margen": margen, "subtotal_linea": subtotal_linea}


def _calcular_factura(subtotal: float) -> dict:
    impuesto = round(subtotal * 0.05, 2)
    total = round(subtotal + impuesto, 2)
    return {"impuesto_5pct": impuesto, "total": total}


def _generar_numero_factura(tipo_pago: str, cursor) -> str:
    prefix = "CRE" if tipo_pago == "credito" else "CON"
    ym = datetime.utcnow().strftime("%Y%m")
    cursor.execute(
        "SELECT COUNT(*) as cnt FROM facturas_venta "
        "WHERE numero_factura LIKE ?",
        (f"{prefix}-{ym}-%",),
    )
    row = cursor.fetchone()
    seq = (row.cnt if row else 0) + 1
    return f"{prefix}-{ym}-{seq:05d}"


# ─── Clientes ─────────────────────────────────────────────────────────────────

@router.get("/clientes")
def listar_clientes(payload=Depends(require_role(*ROLES_VENTAS))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, nombre, nit, direccion, telefono, correo, limite_credito, dias_credito "
            "FROM clientes WHERE is_active=1 ORDER BY nombre"
        )
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.post("/clientes", status_code=201)
def crear_cliente(data: ClienteIn, payload=Depends(require_role(*ROLES_VENTAS))):
    cliente_id = str(uuid.uuid4())
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO clientes (id, nombre, nit, direccion, telefono, correo, limite_credito, dias_credito, created_by) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (cliente_id, data.nombre, data.nit, data.direccion, data.telefono,
             data.correo, data.limite_credito, data.dias_credito, payload["sub"]),
        )
        db.commit()
    return {"id": cliente_id, "nombre": data.nombre}


# ─── Productos ────────────────────────────────────────────────────────────────

@router.get("/productos")
def listar_productos(payload=Depends(require_role(*ROLES_VENTAS))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, codigo, nombre, tipo, unidad_medida, precio_venta "
            "FROM productos WHERE is_active=1 ORDER BY nombre"
        )
        cols = [c[0] for c in cursor.description]
        rows = []
        for row in cursor.fetchall():
            r = dict(zip(cols, row))
            r["precio_costo"] = round(r["precio_venta"] * 0.85, 2)
            rows.append(r)
        return rows


# ─── Facturas venta ───────────────────────────────────────────────────────────

@router.post("/facturas", status_code=201)
def crear_factura(data: FacturaVentaIn, payload=Depends(require_role(*ROLES_VENTAS))):
    if data.tipo_pago not in ("credito", "contado"):
        raise HTTPException(400, "tipo_pago debe ser 'credito' o 'contado'")
    if data.tipo_pago == "credito" and not data.fecha_vence:
        raise HTTPException(400, "fecha_vence requerida para facturas a crédito")
    if not data.lineas:
        raise HTTPException(400, "La factura debe tener al menos una línea")

    # Validar crédito disponible si es factura a crédito
    if data.tipo_pago == "credito":
        with get_sqlserver_conn() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT c.limite_credito, c.dias_credito,
                       ISNULL(SUM(f.total), 0) as saldo_pendiente,
                       MAX(CASE WHEN f.fecha_vence < GETDATE() THEN 1 ELSE 0 END) as tiene_vencida
                FROM clientes c
                LEFT JOIN facturas_venta f
                  ON f.cliente_id = c.id AND f.tipo_pago='credito' AND f.estado='pendiente'
                WHERE c.id = ?
                GROUP BY c.limite_credito, c.dias_credito
            """, (data.cliente_id,))
            row = cursor.fetchone()

        if row:
            if row.tiene_vencida:
                raise HTTPException(
                    400,
                    "Este cliente tiene facturas a crédito vencidas. Regularice el saldo antes de facturar."
                )
            if row.limite_credito > 0 and row.saldo_pendiente >= row.limite_credito:
                raise HTTPException(
                    400,
                    f"Cliente topado: saldo pendiente Q {row.saldo_pendiente:.2f} alcanza el límite de Q {row.limite_credito:.2f}."
                )

    factura_id = str(uuid.uuid4())
    subtotal = 0.0
    lineas_resultado = []

    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        numero = _generar_numero_factura(data.tipo_pago, cursor)

        for linea in data.lineas:
            calc = _calcular_linea(linea.precio_unitario, linea.cantidad)
            subtotal += calc["subtotal_linea"]
            lineas_resultado.append({
                "producto_id": linea.producto_id,
                "cantidad": linea.cantidad,
                "precio_unitario": linea.precio_unitario,
                **calc,
            })

        calc_fac = _calcular_factura(subtotal)

        cursor.execute("""
            INSERT INTO facturas_venta
              (id, numero_factura, tipo_pago, cliente_id, fecha_vence,
               subtotal, impuesto_5pct, total, notas, created_by)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (factura_id, numero, data.tipo_pago, data.cliente_id,
              data.fecha_vence, round(subtotal, 2),
              calc_fac["impuesto_5pct"], calc_fac["total"],
              data.notas, payload["sub"]))

        for linea in lineas_resultado:
            detalle_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO detalle_factura_venta
                  (id, factura_id, producto_id, cantidad, precio_unitario,
                   precio_costo, margen, subtotal_linea)
                VALUES (?,?,?,?,?,?,?,?)
            """, (detalle_id, factura_id, linea["producto_id"], linea["cantidad"],
                  linea["precio_unitario"], linea["precio_costo"],
                  linea["margen"], linea["subtotal_linea"]))

        db.commit()

    return {
        "id": factura_id,
        "numero_factura": numero,
        "subtotal": round(subtotal, 2),
        **calc_fac,
        "lineas": lineas_resultado,
    }


@router.get("/facturas")
def listar_facturas(
    estado: Optional[str] = Query(None),
    tipo_pago: Optional[str] = Query(None),
    desde: Optional[date] = Query(None),
    hasta: Optional[date] = Query(None),
    payload=Depends(require_role(*ROLES_VENTAS)),
):
    query = """
        SELECT f.id, f.numero_factura, f.tipo_pago, f.estado,
               f.subtotal, f.impuesto_5pct, f.total,
               f.fecha_emision, f.fecha_vence, f.fecha_pago,
               c.nombre as cliente_nombre
        FROM facturas_venta f
        JOIN clientes c ON c.id = f.cliente_id
        WHERE f.is_active=1
    """
    params = []
    if estado:
        query += " AND f.estado=?"
        params.append(estado)
    if tipo_pago:
        query += " AND f.tipo_pago=?"
        params.append(tipo_pago)
    if desde:
        query += " AND CAST(f.fecha_emision AS DATE) >= ?"
        params.append(desde)
    if hasta:
        query += " AND CAST(f.fecha_emision AS DATE) <= ?"
        params.append(hasta)
    query += " ORDER BY f.fecha_emision DESC"

    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(query, params)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.get("/facturas/{factura_id}")
def detalle_factura(factura_id: str, payload=Depends(require_role(*ROLES_VENTAS))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT f.*, c.nombre as cliente_nombre, c.nit as cliente_nit
            FROM facturas_venta f JOIN clientes c ON c.id=f.cliente_id
            WHERE f.id=? AND f.is_active=1
        """, (factura_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(404, "Factura no encontrada")
        cols = [c[0] for c in cursor.description]
        factura = dict(zip(cols, row))

        cursor.execute("""
            SELECT d.*, p.nombre as producto_nombre, p.unidad_medida
            FROM detalle_factura_venta d JOIN productos p ON p.id=d.producto_id
            WHERE d.factura_id=?
        """, (factura_id,))
        cols_d = [c[0] for c in cursor.description]
        factura["lineas"] = [dict(zip(cols_d, r)) for r in cursor.fetchall()]

    return factura


@router.patch("/facturas/{factura_id}/pagar")
def marcar_pagada(factura_id: str, payload=Depends(require_role(*ROLES_VENTAS))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "UPDATE facturas_venta SET estado='pagada', fecha_pago=?, updated_at=? WHERE id=?",
            (datetime.utcnow(), datetime.utcnow(), factura_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(404, "Factura no encontrada")
        db.commit()
    return {"message": "Factura marcada como pagada"}


# ─── Facturas proveedor ───────────────────────────────────────────────────────

@router.post("/facturas-proveedor", status_code=201)
def crear_factura_proveedor(data: FacturaProveedorIn, payload=Depends(require_role(*ROLES_VENTAS))):
    fid = str(uuid.uuid4())
    total = round(data.subtotal + data.impuesto, 2)
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO facturas_proveedor
              (id, numero_factura, tipo_pago, proveedor_id, fecha_vence,
               subtotal, impuesto, total, notas, created_by)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (fid, data.numero_factura, data.tipo_pago, data.proveedor_id,
              data.fecha_vence, data.subtotal, data.impuesto, total,
              data.notas, payload["sub"]))
        db.commit()
    return {"id": fid, "numero_factura": data.numero_factura, "total": total}


@router.get("/facturas-proveedor")
def listar_facturas_proveedor(
    estado: Optional[str] = Query(None),
    payload=Depends(require_role(*ROLES_VENTAS)),
):
    query = """
        SELECT fp.id, fp.numero_factura, fp.tipo_pago, fp.estado,
               fp.subtotal, fp.impuesto, fp.total,
               fp.fecha_emision, fp.fecha_vence, fp.fecha_pago,
               p.nombre as proveedor_nombre
        FROM facturas_proveedor fp
        JOIN proveedores p ON p.id=fp.proveedor_id
        WHERE fp.is_active=1
    """
    params = []
    if estado:
        query += " AND fp.estado=?"
        params.append(estado)
    query += " ORDER BY fp.fecha_emision DESC"

    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(query, params)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.patch("/facturas-proveedor/{fid}/pagar")
def pagar_factura_proveedor(fid: str, payload=Depends(require_role(*ROLES_VENTAS))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "UPDATE facturas_proveedor SET estado='pagada', fecha_pago=?, updated_at=? WHERE id=?",
            (datetime.utcnow(), datetime.utcnow(), fid),
        )
        if cursor.rowcount == 0:
            raise HTTPException(404, "Factura no encontrada")
        db.commit()
    return {"message": "Factura de proveedor marcada como pagada"}
