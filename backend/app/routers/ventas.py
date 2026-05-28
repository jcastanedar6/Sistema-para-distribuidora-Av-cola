import logging
import uuid
from datetime import datetime, date, timedelta
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from app.auth.dependencies import require_role
from app.database import get_conn, get_mongo_db

router = APIRouter(prefix="/ventas", tags=["ventas"])
ROLES_VENTAS = ("ventas", "admin")
logger = logging.getLogger(__name__)
_SQL_DBS = ("sqlserver", "postgres")


# ─── Schemas ──────────────────────────────────────────────────────────────────

class PagoIn(BaseModel):
    numero_documento: Optional[str] = None


class AbonoIn(BaseModel):
    monto: float
    numero_documento: Optional[str] = None
    notas: Optional[str] = None


class LineaFacturaIn(BaseModel):
    producto_id: str
    cantidad: float
    precio_unitario: float


class FacturaVentaIn(BaseModel):
    tipo_pago: str
    cliente_id: str
    fecha_vence: Optional[date] = None
    notas: Optional[str] = None
    lineas: List[LineaFacturaIn]
    margen_porcentaje: float = 35.0


class ClienteIn(BaseModel):
    nombre: str
    nit: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None
    limite_credito: float = 0.0
    dias_credito: int = 30


class CreditoClienteIn(BaseModel):
    limite_credito: float
    dias_credito: int = 30


class ProveedorIn(BaseModel):
    nombre: str
    nit: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None


class LineaFacturaProveedorIn(BaseModel):
    producto_id: str
    cantidad: float
    precio_unitario: float
    descripcion: Optional[str] = None


class FacturaProveedorIn(BaseModel):
    numero_factura: str
    tipo_pago: str
    proveedor_id: str
    fecha_vence: Optional[date] = None
    impuesto: float = 0.0
    notas: Optional[str] = None
    lineas: List[LineaFacturaProveedorIn]


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _m(doc: dict) -> dict:
    if doc and "_id" in doc:
        doc["id"] = str(doc.pop("_id"))
    return doc


def _calcular_linea(precio_unitario: float, cantidad: float, margen_pct: float = 35.0) -> dict:
    divisor        = 1 + margen_pct / 100
    precio_costo   = round(precio_unitario / divisor, 2)
    margen         = round(precio_unitario - precio_costo, 2)
    subtotal_linea = round(precio_unitario * cantidad, 2)
    return {"precio_costo": precio_costo, "margen": margen, "subtotal_linea": subtotal_linea}


def _calcular_factura(subtotal: float) -> dict:
    impuesto = round(subtotal * 0.05, 2)
    total    = round(subtotal + impuesto, 2)
    return {"impuesto_5pct": impuesto, "total": total}


def _numero_sql(tipo_pago: str, cursor) -> str:
    prefix = "CRE" if tipo_pago == "credito" else "CON"
    ym = datetime.utcnow().strftime("%Y%m")
    cursor.execute(
        "SELECT COUNT(*) as cnt FROM facturas_venta WHERE numero_factura LIKE ?",
        (f"{prefix}-{ym}-%",),
    )
    row = cursor.fetchone()
    seq = (row.cnt if row else 0) + 1
    return f"{prefix}-{ym}-{seq:05d}"


def _to_dt(d: date) -> datetime:
    return datetime(d.year, d.month, d.day)


def _saldo_mongo(mdb, cliente_id: str) -> float:
    """Saldo real del cliente en MongoDB (facturas crédito pendientes - abonos)."""
    pendientes = list(mdb.facturas_venta.find({
        "cliente_id": cliente_id, "tipo_pago": "credito",
        "estado": "pendiente", "is_active": True,
    }))
    total_facturas = sum(float(f.get("total", 0)) for f in pendientes)
    factura_ids = [str(f.get("_id", "")) for f in pendientes]
    total_abonado = 0.0
    if factura_ids:
        total_abonado = sum(
            float(a.get("monto", 0))
            for a in mdb.pagos_factura.find({"factura_id": {"$in": factura_ids}})
        )
    return round(total_facturas - total_abonado, 2)


# ─── Proveedores ──────────────────────────────────────────────────────────────

@router.get("/proveedores")
def listar_proveedores(payload=Depends(require_role(*ROLES_VENTAS))):
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        return [_m(d) for d in mdb.proveedores.find({"is_active": True}).sort("nombre", 1)]
    with get_conn(db_choice) as db:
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
    now = datetime.utcnow()

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute(
                    "INSERT INTO proveedores (id, nombre, nit, direccion, telefono, correo, created_by) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (pid, data.nombre, data.nit, data.direccion, data.telefono,
                     data.correo, payload["sub"]),
                )
                db.commit()
        except Exception as e:
            logger.error(f"crear_proveedor [{target}]: {e}")

    try:
        get_mongo_db().proveedores.insert_one({
            "_id": pid, "nombre": data.nombre, "nit": data.nit,
            "direccion": data.direccion, "telefono": data.telefono,
            "correo": data.correo, "created_by": payload["sub"],
            "created_at": now, "is_active": True,
        })
    except Exception as e:
        logger.error(f"crear_proveedor [mongo]: {e}")

    return {"id": pid, "nombre": data.nombre}


# ─── Clientes ─────────────────────────────────────────────────────────────────

@router.get("/clientes")
def listar_clientes(payload=Depends(require_role(*ROLES_VENTAS))):
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        return [_m(d) for d in mdb.clientes.find({"is_active": True}).sort("nombre", 1)]
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, nombre, nit, direccion, telefono, correo, limite_credito, dias_credito "
            "FROM clientes WHERE is_active=1 ORDER BY nombre"
        )
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.post("/clientes", status_code=201)
def crear_cliente(data: ClienteIn, payload=Depends(require_role(*ROLES_VENTAS))):
    cid = str(uuid.uuid4())
    now = datetime.utcnow()

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute(
                    "INSERT INTO clientes (id, nombre, nit, direccion, telefono, correo, "
                    "limite_credito, dias_credito, created_by) VALUES (?,?,?,?,?,?,?,?,?)",
                    (cid, data.nombre, data.nit, data.direccion, data.telefono,
                     data.correo, data.limite_credito, data.dias_credito, payload["sub"]),
                )
                db.commit()
        except Exception as e:
            logger.error(f"crear_cliente [{target}]: {e}")

    try:
        get_mongo_db().clientes.insert_one({
            "_id": cid, "nombre": data.nombre, "nit": data.nit,
            "direccion": data.direccion, "telefono": data.telefono,
            "correo": data.correo, "limite_credito": data.limite_credito,
            "dias_credito": data.dias_credito, "created_by": payload["sub"],
            "created_at": now, "is_active": True,
        })
    except Exception as e:
        logger.error(f"crear_cliente [mongo]: {e}")

    return {"id": cid, "nombre": data.nombre}


@router.patch("/clientes/{cid}/credito")
def ajustar_credito(cid: str, data: CreditoClienteIn, payload=Depends(require_role("admin"))):
    now = datetime.utcnow()
    found = False

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute(
                    "UPDATE clientes SET limite_credito=?, dias_credito=?, updated_at=GETDATE() WHERE id=?",
                    (data.limite_credito, data.dias_credito, cid),
                )
                if cursor.rowcount > 0:
                    found = True
                db.commit()
        except Exception as e:
            logger.error(f"ajustar_credito [{target}]: {e}")

    try:
        result = get_mongo_db().clientes.update_one(
            {"_id": cid},
            {"$set": {"limite_credito": data.limite_credito,
                      "dias_credito": data.dias_credito, "updated_at": now}},
        )
        if result.matched_count > 0:
            found = True
    except Exception as e:
        logger.error(f"ajustar_credito [mongo]: {e}")

    if not found:
        raise HTTPException(404, "Cliente no encontrado")
    return {"message": "Crédito actualizado"}


@router.get("/clientes/{cid}/saldo")
def saldo_cliente(cid: str, payload=Depends(require_role(*ROLES_VENTAS))):
    """Retorna el estado de crédito actual del cliente."""
    db_choice = payload.get("db", "sqlserver")

    if db_choice == "mongo":
        mdb = get_mongo_db()
        cliente = mdb.clientes.find_one({"_id": cid, "is_active": True})
        if not cliente:
            raise HTTPException(404, "Cliente no encontrado")
        saldo = _saldo_mongo(mdb, cid)
        limite = float(cliente.get("limite_credito") or 0)
        return {
            "limite_credito": limite,
            "saldo_pendiente": saldo,
            "disponible": round(max(limite - saldo, 0), 2),
            "topado": limite > 0 and saldo >= limite,
        }

    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT c.limite_credito,
                   ISNULL(SUM(f.total), 0) - ISNULL(SUM(pf.total_abonado), 0) AS saldo_pendiente
            FROM clientes c
            LEFT JOIN facturas_venta f
              ON f.cliente_id = c.id AND f.tipo_pago='credito'
              AND f.estado='pendiente' AND f.is_active=1
            LEFT JOIN (
                SELECT factura_id, SUM(monto) AS total_abonado
                FROM pagos_factura GROUP BY factura_id
            ) pf ON pf.factura_id = f.id
            WHERE c.id = ? AND c.is_active = 1
            GROUP BY c.limite_credito
        """, (cid,))
        row = cursor.fetchone()

    if not row:
        raise HTTPException(404, "Cliente no encontrado")
    limite = float(row.limite_credito or 0)
    saldo  = float(row.saldo_pendiente or 0)
    return {
        "limite_credito": limite,
        "saldo_pendiente": round(saldo, 2),
        "disponible": round(max(limite - saldo, 0), 2),
        "topado": limite > 0 and saldo >= limite,
    }


# ─── Productos ────────────────────────────────────────────────────────────────

@router.get("/productos")
def listar_productos(payload=Depends(require_role(*ROLES_VENTAS))):
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        docs = [_m(d) for d in mdb.productos.find({"is_active": True}).sort("nombre", 1)]
        for d in docs:
            costo = float(d.get("precio_venta") or 0)
            d["precio_costo"]    = costo
            d["precio_sugerido"] = round(costo * 1.35, 2)
        return docs
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, codigo, nombre, tipo, unidad_medida, precio_venta, stock_actual "
            "FROM productos WHERE is_active=1 ORDER BY nombre"
        )
        cols = [c[0] for c in cursor.description]
        rows = []
        for row in cursor.fetchall():
            r = dict(zip(cols, row))
            costo = float(r["precio_venta"]) if r["precio_venta"] else 0.0
            r["precio_costo"]    = costo
            r["precio_sugerido"] = round(costo * 1.35, 2)
            r["stock_actual"]    = float(r["stock_actual"]) if r["stock_actual"] is not None else None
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

    db_choice = payload.get("db", "sqlserver")
    factura_id = str(uuid.uuid4())
    now = datetime.utcnow()
    subtotal = 0.0
    lineas_resultado = []

    for linea in data.lineas:
        calc = _calcular_linea(linea.precio_unitario, linea.cantidad, data.margen_porcentaje)
        subtotal += calc["subtotal_linea"]
        lineas_resultado.append({
            "producto_id": linea.producto_id,
            "cantidad": linea.cantidad,
            "precio_unitario": linea.precio_unitario,
            **calc,
        })

    calc_fac = _calcular_factura(subtotal)

    # Validar stock y crédito en la BD seleccionada
    if db_choice == "mongo":
        mdb = get_mongo_db()
        for linea in data.lineas:
            prod = mdb.productos.find_one({"_id": linea.producto_id, "is_active": True})
            if not prod:
                raise HTTPException(400, f"Producto no encontrado: {linea.producto_id}")
            stock = prod.get("stock_actual")
            if stock is None or float(stock) < linea.cantidad:
                disp = f"{float(stock):.3f}" if stock is not None else "sin existencia"
                raise HTTPException(400, f"Stock insuficiente para '{prod.get('nombre')}'. Disponible: {disp}")
        if data.tipo_pago == "credito":
            cliente = mdb.clientes.find_one({"_id": data.cliente_id})
            if cliente:
                pendientes = list(mdb.facturas_venta.find({
                    "cliente_id": data.cliente_id, "tipo_pago": "credito",
                    "estado": "pendiente", "is_active": True,
                }))
                tiene_vencida = any(
                    f.get("fecha_vence") and f["fecha_vence"] < now for f in pendientes
                )
                if tiene_vencida:
                    raise HTTPException(400, "Este cliente tiene facturas a crédito vencidas.")
                factura_ids = [str(f.get("_id", "")) for f in pendientes]
                total_abonado = 0.0
                if factura_ids:
                    total_abonado = sum(
                        float(a.get("monto", 0))
                        for a in mdb.pagos_factura.find({"factura_id": {"$in": factura_ids}})
                    )
                saldo = round(sum(float(f.get("total", 0)) for f in pendientes) - total_abonado, 2)
                lim   = float(cliente.get("limite_credito") or 0)
                if lim > 0:
                    if saldo >= lim:
                        minimo_50 = round(saldo * 0.50, 2)
                        raise HTTPException(400,
                            f"Crédito agotado. Saldo pendiente: Q {saldo:.2f} / Límite: Q {lim:.2f}. "
                            f"El cliente debe abonar al menos Q {minimo_50:.2f} para poder facturar nuevamente.")
                    if saldo + calc_fac["total"] > lim:
                        disponible = round(lim - saldo, 2)
                        raise HTTPException(400,
                            f"La factura (Q {calc_fac['total']:.2f}) excede el crédito disponible. "
                            f"Disponible: Q {disponible:.2f} / Límite: Q {lim:.2f}.")
    else:
        if data.tipo_pago == "credito":
            with get_conn(db_choice) as db:
                cursor = db.cursor()
                cursor.execute("""
                    SELECT c.limite_credito,
                           ISNULL(SUM(f.total), 0) - ISNULL(SUM(pf.total_abonado), 0) AS saldo_pendiente,
                           MAX(CASE WHEN f.fecha_vence < GETDATE() THEN 1 ELSE 0 END) AS tiene_vencida
                    FROM clientes c
                    LEFT JOIN facturas_venta f
                      ON f.cliente_id = c.id AND f.tipo_pago='credito'
                      AND f.estado='pendiente' AND f.is_active=1
                    LEFT JOIN (
                        SELECT factura_id, SUM(monto) AS total_abonado
                        FROM pagos_factura GROUP BY factura_id
                    ) pf ON pf.factura_id = f.id
                    WHERE c.id = ?
                    GROUP BY c.limite_credito
                """, (data.cliente_id,))
                row = cursor.fetchone()
            if row:
                if row.tiene_vencida:
                    raise HTTPException(400, "Este cliente tiene facturas a crédito vencidas.")
                if row.limite_credito and float(row.limite_credito) > 0:
                    saldo  = float(row.saldo_pendiente or 0)
                    limite = float(row.limite_credito)
                    if saldo >= limite:
                        minimo_50 = round(saldo * 0.50, 2)
                        raise HTTPException(400,
                            f"Crédito agotado. Saldo pendiente: Q {saldo:.2f} / Límite: Q {limite:.2f}. "
                            f"El cliente debe abonar al menos Q {minimo_50:.2f} para poder facturar nuevamente.")
                    if saldo + calc_fac["total"] > limite:
                        disponible = round(limite - saldo, 2)
                        raise HTTPException(400,
                            f"La factura (Q {calc_fac['total']:.2f}) excede el crédito disponible. "
                            f"Disponible: Q {disponible:.2f} / Límite: Q {limite:.2f}.")

        with get_conn(db_choice) as db:
            cursor = db.cursor()
            for linea in data.lineas:
                cursor.execute(
                    "SELECT nombre, stock_actual FROM productos WHERE id=? AND is_active=1",
                    (linea.producto_id,),
                )
                prod = cursor.fetchone()
                if not prod:
                    raise HTTPException(400, f"Producto no encontrado: {linea.producto_id}")
                stock = float(prod.stock_actual) if prod.stock_actual is not None else None
                if stock is None or stock < linea.cantidad:
                    disp = f"{stock:.3f}" if stock is not None else "sin existencia"
                    raise HTTPException(400, f"Stock insuficiente para '{prod.nombre}'. Disponible: {disp}")

    # Número de factura desde SQL Server (autoridad única de secuencia)
    numero = None
    try:
        with get_conn("sqlserver") as db:
            numero = _numero_sql(data.tipo_pago, db.cursor())
    except Exception as e:
        logger.error(f"crear_factura [número]: {e}")
        prefix = "CRE" if data.tipo_pago == "credito" else "CON"
        numero = f"{prefix}-{now.strftime('%Y%m')}-{factura_id[:5].upper()}"

    # Escritura en SQL Server y Neon
    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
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
                    cursor.execute("""
                        INSERT INTO detalle_factura_venta
                          (id, factura_id, producto_id, cantidad, precio_unitario,
                           precio_costo, margen, subtotal_linea)
                        VALUES (?,?,?,?,?,?,?,?)
                    """, (str(uuid.uuid4()), factura_id, linea["producto_id"],
                          linea["cantidad"], linea["precio_unitario"],
                          linea["precio_costo"], linea["margen"], linea["subtotal_linea"]))
                    cursor.execute(
                        "UPDATE productos SET stock_actual = stock_actual - ?, updated_at = GETDATE() WHERE id = ?",
                        (linea["cantidad"], linea["producto_id"]),
                    )
                db.commit()
        except Exception as e:
            logger.error(f"crear_factura [{target}]: {e}")

    # Escritura en MongoDB
    try:
        mdb = get_mongo_db()
        mdb.facturas_venta.insert_one({
            "_id": factura_id, "numero_factura": numero,
            "tipo_pago": data.tipo_pago, "cliente_id": data.cliente_id,
            "fecha_vence": _to_dt(data.fecha_vence) if data.fecha_vence else None,
            "subtotal": round(subtotal, 2), "impuesto_5pct": calc_fac["impuesto_5pct"],
            "total": calc_fac["total"], "notas": data.notas,
            "estado": "pendiente", "created_by": payload["sub"],
            "created_at": now, "is_active": True,
        })
        for linea in lineas_resultado:
            mdb.detalle_factura_venta.insert_one({
                "_id": str(uuid.uuid4()), "factura_id": factura_id,
                "producto_id": linea["producto_id"], "cantidad": linea["cantidad"],
                "precio_unitario": linea["precio_unitario"], "precio_costo": linea["precio_costo"],
                "margen": linea["margen"], "subtotal_linea": linea["subtotal_linea"],
                "created_at": now,
            })
            mdb.productos.update_one(
                {"_id": linea["producto_id"]},
                {"$inc": {"stock_actual": -linea["cantidad"]}, "$set": {"updated_at": now}},
            )
    except Exception as e:
        logger.error(f"crear_factura [mongo]: {e}")

    return {
        "id": factura_id, "numero_factura": numero,
        "subtotal": round(subtotal, 2), **calc_fac, "lineas": lineas_resultado,
    }


@router.get("/facturas")
def listar_facturas(
    estado: Optional[str] = Query(None),
    tipo_pago: Optional[str] = Query(None),
    desde: Optional[date] = Query(None),
    hasta: Optional[date] = Query(None),
    payload=Depends(require_role(*ROLES_VENTAS)),
):
    db_choice = payload.get("db", "sqlserver")

    if db_choice == "mongo":
        mdb = get_mongo_db()
        match = {"is_active": True}
        if estado:
            match["estado"] = estado
        if tipo_pago:
            match["tipo_pago"] = tipo_pago
        date_filter = {}
        if desde:
            date_filter["$gte"] = _to_dt(desde)
        if hasta:
            date_filter["$lt"] = _to_dt(hasta) + timedelta(days=1)
        if date_filter:
            match["fecha_emision"] = date_filter
        pipeline = [
            {"$match": match},
            {"$lookup": {"from": "clientes", "localField": "cliente_id", "foreignField": "_id", "as": "c"}},
            {"$unwind": "$c"},
            {"$lookup": {"from": "pagos_factura", "localField": "_id", "foreignField": "factura_id", "as": "pagos"}},
            {"$project": {
                "id": {"$toString": "$_id"}, "_id": 0,
                "numero_factura": 1, "tipo_pago": 1, "estado": 1,
                "subtotal": 1, "impuesto_5pct": 1, "total": 1,
                "saldo_pendiente": {
                    "$subtract": ["$total", {"$ifNull": [{"$sum": "$pagos.monto"}, 0]}]
                },
                "fecha_emision": 1, "fecha_vence": 1, "fecha_pago": 1,
                "cliente_nombre": "$c.nombre",
            }},
            {"$sort": {"fecha_emision": -1}},
        ]
        return list(mdb.facturas_venta.aggregate(pipeline))

    query = """
        SELECT f.id, f.numero_factura, f.tipo_pago, f.estado,
               f.subtotal, f.impuesto_5pct, f.total,
               f.total - ISNULL(pf.total_abonado, 0) AS saldo_pendiente,
               f.fecha_emision, f.fecha_vence, f.fecha_pago,
               c.nombre as cliente_nombre
        FROM facturas_venta f
        JOIN clientes c ON c.id = f.cliente_id
        LEFT JOIN (
            SELECT factura_id, SUM(monto) AS total_abonado
            FROM pagos_factura GROUP BY factura_id
        ) pf ON pf.factura_id = f.id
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
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(query, params)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.get("/facturas/{factura_id}")
def detalle_factura(factura_id: str, payload=Depends(require_role(*ROLES_VENTAS))):
    db_choice = payload.get("db", "sqlserver")

    if db_choice == "mongo":
        mdb = get_mongo_db()
        fac = mdb.facturas_venta.find_one({"_id": factura_id, "is_active": True})
        if not fac:
            raise HTTPException(404, "Factura no encontrada")
        cliente = mdb.clientes.find_one({"_id": fac["cliente_id"]}) or {}
        fac["cliente_nombre"] = cliente.get("nombre")
        fac["cliente_nit"]    = cliente.get("nit")
        lineas = list(mdb.detalle_factura_venta.find({"factura_id": factura_id}))
        for l in lineas:
            prod = mdb.productos.find_one({"_id": l.get("producto_id")}) or {}
            l["producto_nombre"] = prod.get("nombre")
            l["unidad_medida"]   = prod.get("unidad_medida")
            _m(l)
        fac["lineas"] = lineas
        abonos = list(mdb.pagos_factura.find({"factura_id": factura_id}).sort("created_at", 1))
        fac["saldo_pendiente"] = round(float(fac.get("total", 0)) - sum(float(a.get("monto", 0)) for a in abonos), 2)
        fac["abonos"] = [_m(a) for a in abonos]
        return _m(fac)

    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT f.id, f.numero_factura, f.tipo_pago, f.estado,
                   f.subtotal, f.impuesto_5pct, f.total,
                   f.total - ISNULL(pf.total_abonado, 0) AS saldo_pendiente,
                   f.fecha_emision, f.fecha_vence, f.fecha_pago,
                   f.notas, f.created_at, f.updated_at,
                   c.nombre AS cliente_nombre, c.nit AS cliente_nit
            FROM facturas_venta f
            JOIN clientes c ON c.id = f.cliente_id
            LEFT JOIN (
                SELECT factura_id, SUM(monto) AS total_abonado
                FROM pagos_factura GROUP BY factura_id
            ) pf ON pf.factura_id = f.id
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
        cursor.execute("""
            SELECT id, monto, numero_documento, notas, created_at
            FROM pagos_factura WHERE factura_id=? ORDER BY created_at ASC
        """, (factura_id,))
        cols_a = [c[0] for c in cursor.description]
        factura["abonos"] = [dict(zip(cols_a, r)) for r in cursor.fetchall()]
    return factura


@router.patch("/facturas/{factura_id}/pagar")
def marcar_pagada(factura_id: str, data: PagoIn, payload=Depends(require_role(*ROLES_VENTAS))):
    now = datetime.utcnow()
    found = False

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute(
                    "UPDATE facturas_venta SET estado='pagada', fecha_pago=?, "
                    "numero_documento_pago=?, updated_at=? WHERE id=?",
                    (now, data.numero_documento, now, factura_id),
                )
                if cursor.rowcount > 0:
                    found = True
                db.commit()
        except Exception as e:
            logger.error(f"marcar_pagada [{target}]: {e}")

    try:
        result = get_mongo_db().facturas_venta.update_one(
            {"_id": factura_id},
            {"$set": {"estado": "pagada", "fecha_pago": now,
                      "numero_documento_pago": data.numero_documento, "updated_at": now}},
        )
        if result.matched_count > 0:
            found = True
    except Exception as e:
        logger.error(f"marcar_pagada [mongo]: {e}")

    if not found:
        raise HTTPException(404, "Factura no encontrada")
    return {"message": "Factura marcada como pagada"}


@router.post("/facturas/{factura_id}/abono", status_code=201)
def registrar_abono(factura_id: str, data: AbonoIn, payload=Depends(require_role(*ROLES_VENTAS))):
    if data.monto <= 0:
        raise HTTPException(400, "El monto del abono debe ser mayor a cero")

    now      = datetime.utcnow()
    abono_id = str(uuid.uuid4())

    # Lectura desde SQL Server como fuente de verdad
    with get_conn("sqlserver") as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT f.total, f.estado,
                   ISNULL(SUM(p.monto), 0) AS total_abonado
            FROM facturas_venta f
            LEFT JOIN pagos_factura p ON p.factura_id = f.id
            WHERE f.id = ? AND f.is_active = 1
            GROUP BY f.total, f.estado
        """, (factura_id,))
        row = cursor.fetchone()

    if not row:
        raise HTTPException(404, "Factura no encontrada")
    if row.estado != "pendiente":
        raise HTTPException(400, f"La factura ya está {row.estado}")

    total         = float(row.total)
    total_abonado = float(row.total_abonado)
    saldo_actual  = round(total - total_abonado, 2)

    if round(data.monto, 2) > saldo_actual:
        raise HTTPException(400,
            f"El abono (Q {data.monto:.2f}) supera el saldo pendiente (Q {saldo_actual:.2f})")

    saldo_nuevo  = round(saldo_actual - data.monto, 2)
    nuevo_estado = "pagada" if saldo_nuevo <= 0.005 else "pendiente"

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute("""
                    INSERT INTO pagos_factura
                      (id, factura_id, monto, numero_documento, notas, usuario_id)
                    VALUES (?,?,?,?,?,?)
                """, (abono_id, factura_id, round(data.monto, 2),
                      data.numero_documento, data.notas, payload["sub"]))
                if nuevo_estado == "pagada":
                    cursor.execute(
                        "UPDATE facturas_venta SET estado='pagada', fecha_pago=?, updated_at=? WHERE id=?",
                        (now, now, factura_id),
                    )
                db.commit()
        except Exception as e:
            logger.error(f"registrar_abono [{target}]: {e}")

    try:
        mdb = get_mongo_db()
        mdb.pagos_factura.insert_one({
            "_id": abono_id, "factura_id": factura_id,
            "monto": round(data.monto, 2), "numero_documento": data.numero_documento,
            "notas": data.notas, "usuario_id": payload["sub"],
            "created_at": now,
        })
        if nuevo_estado == "pagada":
            mdb.facturas_venta.update_one(
                {"_id": factura_id},
                {"$set": {"estado": "pagada", "fecha_pago": now, "updated_at": now}},
            )
    except Exception as e:
        logger.error(f"registrar_abono [mongo]: {e}")

    return {
        "id": abono_id,
        "factura_id": factura_id,
        "monto": round(data.monto, 2),
        "saldo_anterior": saldo_actual,
        "saldo_nuevo": saldo_nuevo,
        "estado_factura": nuevo_estado,
    }


@router.get("/facturas/{factura_id}/abonos")
def listar_abonos(factura_id: str, payload=Depends(require_role(*ROLES_VENTAS))):
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        docs = list(mdb.pagos_factura.find({"factura_id": factura_id}).sort("created_at", 1))
        return [_m(d) for d in docs]
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT id, monto, numero_documento, notas, created_at
            FROM pagos_factura WHERE factura_id=? ORDER BY created_at ASC
        """, (factura_id,))
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


# ─── Facturas proveedor ───────────────────────────────────────────────────────

@router.post("/facturas-proveedor", status_code=201)
def crear_factura_proveedor(data: FacturaProveedorIn, payload=Depends(require_role(*ROLES_VENTAS))):
    if not data.lineas:
        raise HTTPException(400, "La factura debe tener al menos una línea de producto")
    fid      = str(uuid.uuid4())
    now      = datetime.utcnow()
    subtotal = round(sum(l.cantidad * l.precio_unitario for l in data.lineas), 2)
    total    = round(subtotal + data.impuesto, 2)

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute("""
                    INSERT INTO facturas_proveedor
                      (id, numero_factura, tipo_pago, proveedor_id, fecha_vence,
                       subtotal, impuesto, total, notas, created_by)
                    VALUES (?,?,?,?,?,?,?,?,?,?)
                """, (fid, data.numero_factura, data.tipo_pago, data.proveedor_id,
                      data.fecha_vence, subtotal, data.impuesto, total,
                      data.notas, payload["sub"]))
                for linea in data.lineas:
                    subtotal_linea = round(linea.cantidad * linea.precio_unitario, 2)
                    cursor.execute("""
                        INSERT INTO detalle_factura_proveedor
                          (id, factura_id, producto_id, descripcion, cantidad, precio_unitario, subtotal_linea)
                        VALUES (?,?,?,?,?,?,?)
                    """, (str(uuid.uuid4()), fid, linea.producto_id, linea.descripcion,
                          linea.cantidad, linea.precio_unitario, subtotal_linea))
                    cursor.execute(
                        "UPDATE productos SET stock_actual = ISNULL(stock_actual, 0) + ?, "
                        "precio_venta = ?, updated_at = GETDATE() WHERE id = ?",
                        (linea.cantidad, linea.precio_unitario, linea.producto_id),
                    )
                db.commit()
        except Exception as e:
            logger.error(f"crear_factura_proveedor [{target}]: {e}")

    try:
        mdb = get_mongo_db()
        mdb.facturas_proveedor.insert_one({
            "_id": fid, "numero_factura": data.numero_factura,
            "tipo_pago": data.tipo_pago, "proveedor_id": data.proveedor_id,
            "fecha_vence": _to_dt(data.fecha_vence) if data.fecha_vence else None,
            "subtotal": subtotal, "impuesto": data.impuesto, "total": total,
            "notas": data.notas, "estado": "pendiente",
            "created_by": payload["sub"], "created_at": now, "is_active": True,
        })
        for linea in data.lineas:
            subtotal_linea = round(linea.cantidad * linea.precio_unitario, 2)
            mdb.detalle_factura_proveedor.insert_one({
                "_id": str(uuid.uuid4()), "factura_id": fid,
                "producto_id": linea.producto_id, "descripcion": linea.descripcion,
                "cantidad": linea.cantidad, "precio_unitario": linea.precio_unitario,
                "subtotal_linea": subtotal_linea, "created_at": now,
            })
            mdb.productos.update_one(
                {"_id": linea.producto_id},
                {"$inc": {"stock_actual": linea.cantidad},
                 "$set": {"precio_venta": linea.precio_unitario, "updated_at": now}},
            )
    except Exception as e:
        logger.error(f"crear_factura_proveedor [mongo]: {e}")

    return {"id": fid, "numero_factura": data.numero_factura, "subtotal": subtotal, "total": total}


@router.get("/facturas-proveedor")
def listar_facturas_proveedor(
    estado: Optional[str] = Query(None),
    payload=Depends(require_role(*ROLES_VENTAS)),
):
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        match = {"is_active": True}
        if estado:
            match["estado"] = estado
        pipeline = [
            {"$match": match},
            {"$lookup": {"from": "proveedores", "localField": "proveedor_id", "foreignField": "_id", "as": "p"}},
            {"$unwind": "$p"},
            {"$project": {
                "id": {"$toString": "$_id"}, "_id": 0,
                "numero_factura": 1, "tipo_pago": 1, "estado": 1,
                "subtotal": 1, "impuesto": 1, "total": 1,
                "fecha_emision": 1, "fecha_vence": 1, "fecha_pago": 1,
                "proveedor_nombre": "$p.nombre",
            }},
            {"$sort": {"fecha_emision": -1}},
        ]
        return list(mdb.facturas_proveedor.aggregate(pipeline))
    query = """
        SELECT fp.id, fp.numero_factura, fp.tipo_pago, fp.estado,
               fp.subtotal, fp.impuesto, fp.total,
               fp.fecha_emision, fp.fecha_vence, fp.fecha_pago,
               p.nombre as proveedor_nombre
        FROM facturas_proveedor fp JOIN proveedores p ON p.id=fp.proveedor_id
        WHERE fp.is_active=1
    """
    params = []
    if estado:
        query += " AND fp.estado=?"
        params.append(estado)
    query += " ORDER BY fp.fecha_emision DESC"
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(query, params)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.patch("/facturas-proveedor/{fid}/pagar")
def pagar_factura_proveedor(fid: str, data: PagoIn, payload=Depends(require_role(*ROLES_VENTAS))):
    now   = datetime.utcnow()
    found = False

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute(
                    "UPDATE facturas_proveedor SET estado='pagada', fecha_pago=?, "
                    "numero_documento_pago=?, updated_at=? WHERE id=?",
                    (now, data.numero_documento, now, fid),
                )
                if cursor.rowcount > 0:
                    found = True
                db.commit()
        except Exception as e:
            logger.error(f"pagar_factura_proveedor [{target}]: {e}")

    try:
        result = get_mongo_db().facturas_proveedor.update_one(
            {"_id": fid},
            {"$set": {"estado": "pagada", "fecha_pago": now,
                      "numero_documento_pago": data.numero_documento, "updated_at": now}},
        )
        if result.matched_count > 0:
            found = True
    except Exception as e:
        logger.error(f"pagar_factura_proveedor [mongo]: {e}")

    if not found:
        raise HTTPException(404, "Factura no encontrada")
    return {"message": "Factura de proveedor marcada como pagada"}
