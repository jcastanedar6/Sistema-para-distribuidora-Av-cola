import io
from datetime import datetime, date, timedelta
from typing import Optional

import pandas as pd
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.auth.dependencies import require_role
from app.database import get_conn, get_mongo_db

router = APIRouter(prefix="/gerencia", tags=["gerencia"])
ROLES = ("gerencia", "admin")

# Colores corporativos
_AMARILLO = "FFD700"
_ROJO     = "CC0000"
_BLANCO   = "FFFFFF"
_GRIS     = "F2F2F2"


def _estilizar_excel(ws, df: pd.DataFrame, titulo: str):
    """Aplica estilos corporativos a una hoja de Excel."""
    # Fila de título
    ws.insert_rows(1)
    ws.insert_rows(1)
    title_cell = ws.cell(row=1, column=1, value=titulo)
    title_cell.font      = Font(bold=True, size=14, color=_BLANCO)
    title_cell.fill      = PatternFill("solid", fgColor=_ROJO)
    title_cell.alignment = Alignment(horizontal="center")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(df.columns))

    subtitle_cell = ws.cell(row=2, column=1, value="Pollo al Mayoreo Tampiqueño")
    subtitle_cell.font      = Font(bold=True, size=11, color=_ROJO)
    subtitle_cell.fill      = PatternFill("solid", fgColor=_AMARILLO)
    subtitle_cell.alignment = Alignment(horizontal="center")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(df.columns))

    # Encabezados (fila 3)
    header_fill   = PatternFill("solid", fgColor=_ROJO)
    header_font   = Font(bold=True, color=_BLANCO)
    header_border = Border(
        bottom=Side(style="medium", color=_AMARILLO),
        right=Side(style="thin",   color=_BLANCO),
    )
    for col_idx, col_name in enumerate(df.columns, start=1):
        cell = ws.cell(row=3, column=col_idx)
        cell.font      = header_font
        cell.fill      = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border    = header_border

    # Filas de datos (alternas gris/blanco)
    for row_idx in range(4, ws.max_row + 1):
        fill_color = _GRIS if (row_idx % 2 == 0) else _BLANCO
        row_fill   = PatternFill("solid", fgColor=fill_color)
        for col_idx in range(1, len(df.columns) + 1):
            cell      = ws.cell(row=row_idx, column=col_idx)
            cell.fill = row_fill
            cell.border = Border(
                bottom=Side(style="hair", color="CCCCCC"),
                right=Side(style="hair",  color="CCCCCC"),
            )

    # Autoajuste de columnas
    for col_idx, col_name in enumerate(df.columns, start=1):
        max_len = max(len(str(col_name)), *(len(str(ws.cell(r, col_idx).value or "")) for r in range(3, ws.max_row + 1)))
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 40)

    ws.freeze_panes = "A4"


def _excel_response(dfs: dict, filename: str) -> StreamingResponse:
    """Genera StreamingResponse con múltiples hojas Excel."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for sheet_name, (df, titulo) in dfs.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=2)
            _estilizar_excel(writer.sheets[sheet_name], df, titulo)
    buf.seek(0)
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)


def _mes_rango(mes: Optional[str]) -> tuple:
    if mes:
        y, m = map(int, mes.split("-"))
        inicio = date(y, m, 1)
        fin = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
    else:
        hoy = date.today()
        inicio = date(hoy.year, hoy.month, 1)
        fin = date(hoy.year + 1, 1, 1) if hoy.month == 12 else date(hoy.year, hoy.month + 1, 1)
    return inicio, fin


def _to_dt(d: date) -> datetime:
    return datetime(d.year, d.month, d.day)


# ─── Alertas ──────────────────────────────────────────────────────────────────

@router.get("/alertas")
def alertas(payload=Depends(require_role(*ROLES))):
    db_choice = payload.get("db", "sqlserver")

    if db_choice == "mongo":
        mdb = get_mongo_db()
        now = datetime.utcnow()

        pipeline_clientes = [
            {"$match": {"tipo_pago": "credito", "estado": "pendiente", "is_active": True}},
            {"$lookup": {"from": "pagos_factura", "localField": "_id", "foreignField": "factura_id", "as": "pagos"}},
            {"$addFields": {
                "abonado_fac":      {"$ifNull": [{"$sum": "$pagos.monto"}, 0]},
                "tiene_vencida_fac": {"$cond": [{"$lt": ["$fecha_vence", now]}, 1, 0]},
            }},
            {"$group": {
                "_id": "$cliente_id",
                "total_facturas": {"$sum": "$total"},
                "total_abonado":  {"$sum": "$abonado_fac"},
                "proxima_vence":  {"$min": "$fecha_vence"},
                "tiene_vencida":  {"$max": "$tiene_vencida_fac"},
            }},
            {"$addFields": {"saldo_pendiente": {"$subtract": ["$total_facturas", "$total_abonado"]}}},
            {"$lookup": {"from": "clientes", "localField": "_id", "foreignField": "_id", "as": "c"}},
            {"$unwind": "$c"},
            {"$match": {"$or": [
                {"tiene_vencida": 1},
                {"$and": [
                    {"c.limite_credito": {"$gt": 0}},
                    {"$expr": {"$gte": ["$saldo_pendiente", "$c.limite_credito"]}},
                ]},
            ]}},
            {"$project": {
                "_id": 0, "id": "$_id",
                "nombre": "$c.nombre",
                "limite_credito": "$c.limite_credito",
                "dias_credito": "$c.dias_credito",
                "saldo_pendiente": 1, "proxima_vence": 1, "tiene_vencida": 1,
                "esta_topado": {"$cond": [
                    {"$and": [
                        {"$gt": ["$c.limite_credito", 0]},
                        {"$gte": ["$saldo_pendiente", "$c.limite_credito"]},
                    ]}, 1, 0,
                ]},
            }},
        ]
        clientes_criticos = list(mdb.facturas_venta.aggregate(pipeline_clientes))

        vence_limite = now + timedelta(days=5)
        pipeline_prov = [
            {"$match": {"tipo_pago": "credito", "estado": "pendiente",
                        "fecha_vence": {"$lte": vence_limite}, "is_active": True}},
            {"$lookup": {"from": "proveedores", "localField": "proveedor_id", "foreignField": "_id", "as": "p"}},
            {"$unwind": "$p"},
            {"$project": {
                "id": {"$toString": "$_id"}, "_id": 0,
                "numero_factura": 1, "total": 1, "fecha_vence": 1,
                "proveedor": "$p.nombre", "telefono": "$p.telefono",
            }},
            {"$sort": {"fecha_vence": 1}},
        ]
        proveedores_por_vencer = list(mdb.facturas_proveedor.aggregate(pipeline_prov))
        today = now.date()
        for r in proveedores_por_vencer:
            fv = r.get("fecha_vence")
            if isinstance(fv, datetime):
                fv = fv.date()
            r["dias_restantes"] = (fv - today).days if fv else None

        return {"clientes_criticos": clientes_criticos, "proveedores_por_vencer": proveedores_por_vencer}

    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT
                c.id, c.nombre, c.limite_credito, c.dias_credito,
                COALESCE(SUM(f.total), 0) - COALESCE(SUM(pf.total_abonado), 0) AS saldo_pendiente,
                MIN(f.fecha_vence) AS proxima_vence,
                MAX(CASE WHEN f.fecha_vence < CURRENT_TIMESTAMP THEN 1 ELSE 0 END) AS tiene_vencida,
                CASE
                  WHEN c.limite_credito > 0
                   AND COALESCE(SUM(f.total),0) - COALESCE(SUM(pf.total_abonado),0) >= c.limite_credito
                   THEN 1 ELSE 0
                END AS esta_topado
            FROM clientes c
            JOIN facturas_venta f
              ON f.cliente_id = c.id AND f.tipo_pago='credito'
              AND f.estado='pendiente' AND f.is_active=1
            LEFT JOIN (
                SELECT factura_id, SUM(monto) AS total_abonado
                FROM pagos_factura GROUP BY factura_id
            ) pf ON pf.factura_id = f.id
            WHERE c.is_active = 1
            GROUP BY c.id, c.nombre, c.limite_credito, c.dias_credito
            HAVING
                (c.limite_credito > 0
                 AND COALESCE(SUM(f.total),0) - COALESCE(SUM(pf.total_abonado),0) >= c.limite_credito)
                OR MAX(CASE WHEN f.fecha_vence < CURRENT_TIMESTAMP THEN 1 ELSE 0 END) = 1
        """)
        cols = [c[0] for c in cursor.description]
        clientes_criticos = [dict(zip(cols, r)) for r in cursor.fetchall()]

        vence_limite = (datetime.utcnow() + timedelta(days=5)).date()
        cursor.execute("""
            SELECT fp.id, fp.numero_factura, fp.total, fp.fecha_vence,
                   p.nombre as proveedor, p.telefono
            FROM facturas_proveedor fp
            JOIN proveedores p ON p.id = fp.proveedor_id
            WHERE fp.tipo_pago = 'credito' AND fp.estado = 'pendiente'
              AND fp.fecha_vence <= ? AND fp.is_active = 1
            ORDER BY fp.fecha_vence ASC
        """, (vence_limite,))
        cols2 = [c[0] for c in cursor.description]
        today = datetime.utcnow().date()
        proveedores_por_vencer = []
        for row in cursor.fetchall():
            r = dict(zip(cols2, row))
            fv = r["fecha_vence"]
            if isinstance(fv, datetime):
                fv = fv.date()
            r["dias_restantes"] = (fv - today).days
            proveedores_por_vencer.append(r)

    return {"clientes_criticos": clientes_criticos, "proveedores_por_vencer": proveedores_por_vencer}


# ─── Cuentas por cobrar ───────────────────────────────────────────────────────

@router.get("/cuentas-cobrar")
def cuentas_cobrar(payload=Depends(require_role(*ROLES))):
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        pipeline = [
            {"$match": {"tipo_pago": "credito", "estado": "pendiente", "is_active": True}},
            {"$lookup": {"from": "clientes", "localField": "cliente_id", "foreignField": "_id", "as": "c"}},
            {"$unwind": "$c"},
            {"$lookup": {"from": "pagos_factura", "localField": "_id", "foreignField": "factura_id", "as": "pagos"}},
            {"$project": {
                "id": {"$toString": "$_id"}, "_id": 0,
                "numero_factura": 1, "total": 1,
                "saldo_pendiente": {
                    "$subtract": ["$total", {"$ifNull": [{"$sum": "$pagos.monto"}, 0]}]
                },
                "fecha_emision": 1, "fecha_vence": 1,
                "cliente": "$c.nombre", "telefono": "$c.telefono",
            }},
            {"$sort": {"fecha_vence": 1}},
        ]
        return list(mdb.facturas_venta.aggregate(pipeline))
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT f.id, f.numero_factura, f.total,
                   f.total - COALESCE(pf.total_abonado, 0) AS saldo_pendiente,
                   f.fecha_emision, f.fecha_vence,
                   c.nombre as cliente, c.telefono
            FROM facturas_venta f
            JOIN clientes c ON c.id=f.cliente_id
            LEFT JOIN (
                SELECT factura_id, SUM(monto) AS total_abonado
                FROM pagos_factura GROUP BY factura_id
            ) pf ON pf.factura_id = f.id
            WHERE f.tipo_pago='credito' AND f.estado='pendiente' AND f.is_active=1
            ORDER BY f.fecha_vence ASC
        """)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


# ─── Cuentas por pagar ────────────────────────────────────────────────────────

@router.get("/cuentas-pagar")
def cuentas_pagar(payload=Depends(require_role(*ROLES))):
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        pipeline = [
            {"$match": {"tipo_pago": "credito", "estado": "pendiente", "is_active": True}},
            {"$lookup": {"from": "proveedores", "localField": "proveedor_id", "foreignField": "_id", "as": "p"}},
            {"$unwind": "$p"},
            {"$project": {
                "id": {"$toString": "$_id"}, "_id": 0,
                "numero_factura": 1, "total": 1,
                "fecha_emision": 1, "fecha_vence": 1,
                "proveedor": "$p.nombre", "telefono": "$p.telefono",
            }},
            {"$sort": {"fecha_vence": 1}},
        ]
        return list(mdb.facturas_proveedor.aggregate(pipeline))
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT fp.id, fp.numero_factura, fp.total, fp.fecha_emision, fp.fecha_vence,
                   p.nombre as proveedor, p.telefono
            FROM facturas_proveedor fp JOIN proveedores p ON p.id=fp.proveedor_id
            WHERE fp.tipo_pago='credito' AND fp.estado='pendiente' AND fp.is_active=1
            ORDER BY fp.fecha_vence ASC
        """)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


# ─── Impuestos ────────────────────────────────────────────────────────────────

@router.get("/impuestos")
def impuestos(mes: Optional[str] = Query(None), payload=Depends(require_role(*ROLES))):
    inicio, fin = _mes_rango(mes)
    db_choice = payload.get("db", "sqlserver")
    anio_inicio = date(inicio.year, 1, 1)
    anio_fin    = date(inicio.year + 1, 1, 1)
    if db_choice == "mongo":
        mdb = get_mongo_db()
        pipeline = [
            {"$match": {
                "estado": {"$ne": "anulada"}, "is_active": True,
                "fecha_emision": {"$gte": _to_dt(inicio), "$lt": _to_dt(fin)},
            }},
            {"$group": {
                "_id": None,
                "total_subtotal": {"$sum": "$subtotal"},
                "total_impuesto": {"$sum": "$impuesto_5pct"},
                "total_facturado": {"$sum": "$total"},
                "num_facturas": {"$sum": 1},
            }},
            {"$project": {"_id": 0}},
        ]
        result = list(mdb.facturas_venta.aggregate(pipeline))
        mes_data = result[0] if result else {"total_subtotal": 0, "total_impuesto": 0, "total_facturado": 0, "num_facturas": 0}
        anual = list(mdb.facturas_venta.aggregate([
            {"$match": {
                "estado": {"$ne": "anulada"}, "is_active": True,
                "fecha_emision": {"$gte": _to_dt(anio_inicio), "$lt": _to_dt(anio_fin)},
            }},
            {"$group": {"_id": None, "total_anual": {"$sum": "$total"}}},
            {"$project": {"_id": 0}},
        ]))
        mes_data["total_anual"] = anual[0]["total_anual"] if anual else 0
        return mes_data
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT SUM(subtotal) as total_subtotal, SUM(impuesto_5pct) as total_impuesto,
                   SUM(total) as total_facturado, COUNT(*) as num_facturas
            FROM facturas_venta
            WHERE estado != 'anulada' AND is_active=1
              AND CAST(fecha_emision AS DATE) >= ? AND CAST(fecha_emision AS DATE) < ?
        """, (inicio, fin))
        row = cursor.fetchone()
        result = dict(zip([c[0] for c in cursor.description], row))
        cursor.execute("""
            SELECT COALESCE(SUM(total), 0) as total_anual
            FROM facturas_venta
            WHERE estado != 'anulada' AND is_active=1
              AND CAST(fecha_emision AS DATE) >= ? AND CAST(fecha_emision AS DATE) < ?
        """, (anio_inicio, anio_fin))
        row2 = cursor.fetchone()
        result["total_anual"] = float(row2[0])
        return result


# ─── Ganancias del mes ────────────────────────────────────────────────────────

@router.get("/ganancias-mes")
def ganancias_mes(mes: Optional[str] = Query(None), payload=Depends(require_role(*ROLES))):
    inicio, fin = _mes_rango(mes)
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        pipeline = [
            {"$lookup": {"from": "facturas_venta", "localField": "factura_id", "foreignField": "_id", "as": "f"}},
            {"$unwind": "$f"},
            {"$match": {
                "f.estado": {"$ne": "anulada"}, "f.is_active": True,
                "f.fecha_emision": {"$gte": _to_dt(inicio), "$lt": _to_dt(fin)},
            }},
            {"$group": {
                "_id": None,
                "ganancia_total": {"$sum": {"$multiply": ["$margen", "$cantidad"]}},
                "ventas_total": {"$sum": "$subtotal_linea"},
                "ids_facturas": {"$addToSet": "$factura_id"},
            }},
            {"$project": {"_id": 0, "ganancia_total": 1, "ventas_total": 1,
                          "num_facturas": {"$size": "$ids_facturas"}}},
        ]
        result = list(mdb.detalle_factura_venta.aggregate(pipeline))
        return result[0] if result else {"ganancia_total": 0, "ventas_total": 0, "num_facturas": 0}
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT SUM(d.margen * d.cantidad) as ganancia_total,
                   SUM(d.subtotal_linea) as ventas_total,
                   COUNT(DISTINCT f.id) as num_facturas
            FROM detalle_factura_venta d JOIN facturas_venta f ON f.id=d.factura_id
            WHERE f.estado != 'anulada' AND f.is_active=1
              AND CAST(f.fecha_emision AS DATE) >= ? AND CAST(f.fecha_emision AS DATE) < ?
        """, (inicio, fin))
        row = cursor.fetchone()
        cols = [c[0] for c in cursor.description]
        return dict(zip(cols, row))


# ─── Productos más vendidos ───────────────────────────────────────────────────

@router.get("/producto-mas-vendido")
def producto_mas_vendido(mes: Optional[str] = Query(None), payload=Depends(require_role(*ROLES))):
    inicio, fin = _mes_rango(mes)
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        pipeline = [
            {"$lookup": {"from": "facturas_venta", "localField": "factura_id", "foreignField": "_id", "as": "f"}},
            {"$unwind": "$f"},
            {"$match": {"f.estado": {"$ne": "anulada"}, "f.is_active": True,
                        "f.fecha_emision": {"$gte": _to_dt(inicio), "$lt": _to_dt(fin)}}},
            {"$group": {"_id": "$producto_id", "cantidad_total": {"$sum": "$cantidad"},
                        "venta_total": {"$sum": "$subtotal_linea"}}},
            {"$sort": {"cantidad_total": -1}},
            {"$limit": 10},
            {"$lookup": {"from": "productos", "localField": "_id", "foreignField": "_id", "as": "p"}},
            {"$unwind": "$p"},
            {"$project": {"_id": 0, "id": "$_id", "nombre": "$p.nombre",
                          "unidad_medida": "$p.unidad_medida",
                          "cantidad_total": 1, "venta_total": 1}},
        ]
        return list(mdb.detalle_factura_venta.aggregate(pipeline))
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT TOP 10 p.id, p.nombre, p.unidad_medida,
                   SUM(d.cantidad) as cantidad_total, SUM(d.subtotal_linea) as venta_total
            FROM detalle_factura_venta d
            JOIN productos p ON p.id=d.producto_id
            JOIN facturas_venta f ON f.id=d.factura_id
            WHERE f.estado != 'anulada' AND f.is_active=1
              AND CAST(f.fecha_emision AS DATE) >= ? AND CAST(f.fecha_emision AS DATE) < ?
            GROUP BY p.id, p.nombre, p.unidad_medida
            ORDER BY cantidad_total DESC
        """, (inicio, fin))
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


# ─── Productos con más ganancia ───────────────────────────────────────────────

@router.get("/producto-mas-ganancia")
def producto_mas_ganancia(mes: Optional[str] = Query(None), payload=Depends(require_role(*ROLES))):
    inicio, fin = _mes_rango(mes)
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        pipeline = [
            {"$lookup": {"from": "facturas_venta", "localField": "factura_id", "foreignField": "_id", "as": "f"}},
            {"$unwind": "$f"},
            {"$match": {"f.estado": {"$ne": "anulada"}, "f.is_active": True,
                        "f.fecha_emision": {"$gte": _to_dt(inicio), "$lt": _to_dt(fin)}}},
            {"$group": {"_id": "$producto_id",
                        "ganancia_total": {"$sum": {"$multiply": ["$margen", "$cantidad"]}},
                        "cantidad_total": {"$sum": "$cantidad"}}},
            {"$sort": {"ganancia_total": -1}},
            {"$limit": 10},
            {"$lookup": {"from": "productos", "localField": "_id", "foreignField": "_id", "as": "p"}},
            {"$unwind": "$p"},
            {"$project": {"_id": 0, "id": "$_id", "nombre": "$p.nombre",
                          "unidad_medida": "$p.unidad_medida",
                          "ganancia_total": 1, "cantidad_total": 1}},
        ]
        return list(mdb.detalle_factura_venta.aggregate(pipeline))
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT TOP 10 p.id, p.nombre, p.unidad_medida,
                   SUM(d.margen * d.cantidad) as ganancia_total,
                   SUM(d.cantidad) as cantidad_total
            FROM detalle_factura_venta d
            JOIN productos p ON p.id=d.producto_id
            JOIN facturas_venta f ON f.id=d.factura_id
            WHERE f.estado != 'anulada' AND f.is_active=1
              AND CAST(f.fecha_emision AS DATE) >= ? AND CAST(f.fecha_emision AS DATE) < ?
            GROUP BY p.id, p.nombre, p.unidad_medida
            ORDER BY ganancia_total DESC
        """, (inicio, fin))
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


# ─── Ventas mensuales (últimos 6 meses) ──────────────────────────────────────

MESES_LABEL = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"]


def _seis_meses_inicio() -> date:
    hoy = date.today()
    m, y = hoy.month - 5, hoy.year
    if m <= 0:
        m += 12
        y -= 1
    return date(y, m, 1)


@router.get("/ventas-mensuales")
def ventas_mensuales(payload=Depends(require_role(*ROLES))):
    inicio    = _seis_meses_inicio()
    db_choice = payload.get("db", "sqlserver")

    if db_choice == "mongo":
        mdb  = get_mongo_db()
        rows = list(mdb.facturas_venta.find(
            {"estado": {"$ne": "anulada"}, "is_active": True,
             "fecha_emision": {"$gte": _to_dt(inicio)}},
            {"fecha_emision": 1, "total": 1},
        ))
        raw = [{"fecha": r["fecha_emision"], "total": float(r["total"])} for r in rows]
    else:
        with get_conn(db_choice) as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT fecha_emision, total FROM facturas_venta
                WHERE estado != 'anulada' AND is_active=1
                  AND CAST(fecha_emision AS DATE) >= ?
            """, (inicio,))
            raw = [{"fecha": r[0], "total": float(r[1])} for r in cursor.fetchall()]

    monthly: dict = {}
    for r in raw:
        f   = r["fecha"]
        key = f"{f.year}-{str(f.month).zfill(2)}"
        monthly[key] = monthly.get(key, 0) + r["total"]

    result = []
    for key in sorted(monthly):
        y, m = key.split("-")
        result.append({
            "mes":    key,
            "label":  f"{MESES_LABEL[int(m)-1]} {y[2:]}",
            "ventas": round(monthly[key], 2),
        })
    return result


# ─── Distribución tipo de pago ────────────────────────────────────────────────

@router.get("/distribucion-tipo-pago")
def distribucion_tipo_pago(payload=Depends(require_role(*ROLES))):
    db_choice = payload.get("db", "sqlserver")

    if db_choice == "mongo":
        mdb      = get_mongo_db()
        pipeline = [
            {"$match": {"estado": {"$ne": "anulada"}, "is_active": True}},
            {"$group": {"_id": "$tipo_pago",
                        "total":    {"$sum": "$total"},
                        "cantidad": {"$sum": 1}}},
            {"$project": {"_id": 0, "tipo": "$_id", "total": 1, "cantidad": 1}},
        ]
        rows = list(mdb.facturas_venta.aggregate(pipeline))
        return [{"tipo": r["tipo"], "label": "Contado" if r["tipo"] == "contado" else "Crédito",
                 "total": round(float(r["total"]), 2), "cantidad": int(r["cantidad"])} for r in rows]
    else:
        with get_conn(db_choice) as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT tipo_pago, SUM(total) as total, COUNT(*) as cantidad
                FROM facturas_venta
                WHERE estado != 'anulada' AND is_active=1
                GROUP BY tipo_pago
            """)
            cols = [c[0] for c in cursor.description]
            rows = [dict(zip(cols, r)) for r in cursor.fetchall()]
        LABELS = {"contado": "Contado", "credito": "Crédito"}
        return [{"tipo": r["tipo_pago"], "label": LABELS.get(r["tipo_pago"], r["tipo_pago"]),
                 "total": round(float(r["total"]), 2), "cantidad": int(r["cantidad"])} for r in rows]


# ─── Reportes Excel ───────────────────────────────────────────────────────────

@router.get("/reportes/ventas-excel")
def reporte_ventas_excel(mes: Optional[str] = Query(None), payload=Depends(require_role(*ROLES))):
    inicio, fin = _mes_rango(mes)
    db_choice = payload.get("db", "sqlserver")
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT fv.numero_factura, fv.tipo_pago, fv.estado,
                   CONVERT(DATE, fv.fecha_emision) AS fecha,
                   c.nombre AS cliente, c.nit,
                   u.nombre + ' ' + u.apellido AS vendedor,
                   fv.subtotal, fv.impuesto_5pct, fv.total
            FROM facturas_venta fv
            JOIN clientes c ON c.id = fv.cliente_id
            JOIN usuarios u ON u.id = fv.usuario_id
            WHERE fv.is_active = 1
              AND CAST(fv.fecha_emision AS DATE) >= ? AND CAST(fv.fecha_emision AS DATE) < ?
            ORDER BY fv.fecha_emision DESC
        """, (inicio, fin))
        cols = [c[0] for c in cursor.description]
        rows = [dict(zip(cols, r)) for r in cursor.fetchall()]
    df = pd.DataFrame(rows)
    if df.empty:
        df = pd.DataFrame(columns=cols)
    df.columns = ["No. Factura", "Tipo Pago", "Estado", "Fecha", "Cliente", "NIT", "Vendedor", "Subtotal Q", "Impuesto 5% Q", "Total Q"]
    label = mes or inicio.strftime("%Y-%m")
    return _excel_response(
        {f"Ventas {label}": (df, f"Reporte de Ventas — {label}")},
        f"reporte_ventas_{label}.xlsx"
    )


@router.get("/reportes/rentabilidad-excel")
def reporte_rentabilidad_excel(payload=Depends(require_role(*ROLES))):
    db_choice = payload.get("db", "sqlserver")
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT p.codigo, p.nombre, p.tipo, p.unidad_medida, p.precio_venta,
                   COALESCE(SUM(d.cantidad), 0)            AS unidades_vendidas,
                   COALESCE(SUM(d.subtotal_linea), 0)      AS ingresos_Q,
                   COALESCE(SUM(d.margen * d.cantidad), 0) AS ganancia_Q
            FROM productos p
            LEFT JOIN detalle_factura_venta d ON d.producto_id = p.id
            LEFT JOIN facturas_venta fv        ON fv.id = d.factura_id AND fv.is_active = 1
            WHERE p.is_active = 1
            GROUP BY p.id, p.codigo, p.nombre, p.tipo, p.unidad_medida, p.precio_venta
            ORDER BY ganancia_Q DESC
        """)
        cols = [c[0] for c in cursor.description]
        rows = [dict(zip(cols, r)) for r in cursor.fetchall()]
    df = pd.DataFrame(rows)
    if df.empty:
        df = pd.DataFrame(columns=cols)
    df.columns = ["Código", "Producto", "Tipo", "Unidad", "Precio Venta Q", "Unidades Vendidas", "Ingresos Q", "Ganancia Q"]
    return _excel_response(
        {"Rentabilidad": (df, "Reporte de Rentabilidad por Producto")},
        "reporte_rentabilidad.xlsx"
    )


@router.get("/reportes/cuentas-cobrar-excel")
def reporte_cuentas_cobrar_excel(payload=Depends(require_role(*ROLES))):
    db_choice = payload.get("db", "sqlserver")
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT c.nombre AS cliente, c.telefono, c.correo,
                   fv.numero_factura,
                   CONVERT(DATE, fv.fecha_emision) AS fecha_emision,
                   CONVERT(DATE, fv.fecha_vence)   AS vencimiento,
                   fv.total AS monto_Q,
                   DATEDIFF(DAY, GETDATE(), fv.fecha_vence) AS dias_para_vencer,
                   CASE
                     WHEN DATEDIFF(DAY, GETDATE(), fv.fecha_vence) < 0  THEN 'VENCIDA'
                     WHEN DATEDIFF(DAY, GETDATE(), fv.fecha_vence) <= 7 THEN 'POR VENCER'
                     ELSE 'VIGENTE'
                   END AS situacion
            FROM facturas_venta fv
            JOIN clientes c ON c.id = fv.cliente_id
            WHERE fv.tipo_pago='credito' AND fv.estado='pendiente' AND fv.is_active=1
            ORDER BY dias_para_vencer ASC
        """)
        cols = [c[0] for c in cursor.description]
        rows = [dict(zip(cols, r)) for r in cursor.fetchall()]
    df = pd.DataFrame(rows)
    if df.empty:
        df = pd.DataFrame(columns=cols)
    df.columns = ["Cliente", "Teléfono", "Correo", "No. Factura", "Emisión", "Vencimiento", "Monto Q", "Días p/Vencer", "Situación"]
    return _excel_response(
        {"Cuentas por Cobrar": (df, "Reporte de Cuentas por Cobrar")},
        "reporte_cuentas_cobrar.xlsx"
    )


@router.get("/reportes/cuentas-pagar-excel")
def reporte_cuentas_pagar_excel(payload=Depends(require_role(*ROLES))):
    db_choice = payload.get("db", "sqlserver")
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT pv.nombre AS proveedor, pv.telefono, pv.correo,
                   fp.numero_factura,
                   CONVERT(DATE, fp.fecha_emision) AS fecha_emision,
                   CONVERT(DATE, fp.fecha_vence)   AS vencimiento,
                   fp.total AS monto_Q,
                   DATEDIFF(DAY, GETDATE(), fp.fecha_vence) AS dias_para_vencer,
                   CASE
                     WHEN DATEDIFF(DAY, GETDATE(), fp.fecha_vence) < 0  THEN 'VENCIDA'
                     WHEN DATEDIFF(DAY, GETDATE(), fp.fecha_vence) <= 7 THEN 'POR VENCER'
                     ELSE 'VIGENTE'
                   END AS situacion
            FROM facturas_proveedor fp
            JOIN proveedores pv ON pv.id = fp.proveedor_id
            WHERE fp.tipo_pago='credito' AND fp.estado='pendiente' AND fp.is_active=1
            ORDER BY dias_para_vencer ASC
        """)
        cols = [c[0] for c in cursor.description]
        rows = [dict(zip(cols, r)) for r in cursor.fetchall()]
    df = pd.DataFrame(rows)
    if df.empty:
        df = pd.DataFrame(columns=cols)
    df.columns = ["Proveedor", "Teléfono", "Correo", "No. Factura", "Emisión", "Vencimiento", "Monto Q", "Días p/Vencer", "Situación"]
    return _excel_response(
        {"Cuentas por Pagar": (df, "Reporte de Cuentas por Pagar")},
        "reporte_cuentas_pagar.xlsx"
    )


@router.get("/reportes/impuestos-excel")
def reporte_impuestos_excel(payload=Depends(require_role(*ROLES))):
    db_choice = payload.get("db", "sqlserver")
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT YEAR(fecha_emision)            AS anio,
                   DATENAME(MONTH, fecha_emision) AS mes,
                   COUNT(*)                       AS facturas,
                   SUM(subtotal)                  AS base_imponible_Q,
                   SUM(impuesto_5pct)             AS impuesto_5pct_Q,
                   SUM(total)                     AS total_facturado_Q
            FROM facturas_venta
            WHERE is_active = 1
            GROUP BY YEAR(fecha_emision), MONTH(fecha_emision), DATENAME(MONTH, fecha_emision)
            ORDER BY YEAR(fecha_emision), MONTH(fecha_emision)
        """)
        cols = [c[0] for c in cursor.description]
        rows = [dict(zip(cols, r)) for r in cursor.fetchall()]
    df = pd.DataFrame(rows)
    if df.empty:
        df = pd.DataFrame(columns=cols)
    df.columns = ["Año", "Mes", "Facturas", "Base Imponible Q", "Impuesto 5% Q", "Total Facturado Q"]
    return _excel_response(
        {"Impuestos": (df, "Reporte Fiscal — Impuestos por Pagar (5%)")},
        "reporte_impuestos.xlsx"
    )


@router.get("/reportes/resumen-excel")
def reporte_resumen_excel(payload=Depends(require_role(*ROLES))):
    """Reporte ejecutivo con todas las hojas consolidadas."""
    db_choice = payload.get("db", "sqlserver")
    dfs = {}
    with get_conn(db_choice) as db:
        cursor = db.cursor()

        cursor.execute("""
            SELECT fv.numero_factura, CONVERT(DATE, fv.fecha_emision) AS fecha,
                   c.nombre AS cliente, fv.tipo_pago, fv.estado,
                   fv.subtotal, fv.impuesto_5pct, fv.total
            FROM facturas_venta fv JOIN clientes c ON c.id=fv.cliente_id
            WHERE fv.is_active=1 ORDER BY fv.fecha_emision DESC
        """)
        cols = [c[0] for c in cursor.description]
        df = pd.DataFrame([dict(zip(cols, r)) for r in cursor.fetchall()])
        df.columns = ["No. Factura", "Fecha", "Cliente", "Tipo Pago", "Estado", "Subtotal Q", "Impuesto Q", "Total Q"]
        dfs["Ventas"] = (df, "Ventas — Resumen Ejecutivo")

        cursor.execute("""
            SELECT p.codigo, p.nombre, p.tipo,
                   COALESCE(SUM(d.cantidad), 0)            AS vendido,
                   COALESCE(SUM(d.margen * d.cantidad), 0) AS ganancia_Q
            FROM productos p
            LEFT JOIN detalle_factura_venta d ON d.producto_id=p.id
            LEFT JOIN facturas_venta fv        ON fv.id=d.factura_id AND fv.is_active=1
            WHERE p.is_active=1
            GROUP BY p.id, p.codigo, p.nombre, p.tipo
            ORDER BY ganancia_Q DESC
        """)
        cols = [c[0] for c in cursor.description]
        df2 = pd.DataFrame([dict(zip(cols, r)) for r in cursor.fetchall()])
        df2.columns = ["Código", "Producto", "Tipo", "Unidades Vendidas", "Ganancia Q"]
        dfs["Rentabilidad"] = (df2, "Rentabilidad por Producto")

        cursor.execute("""
            SELECT c.nombre, fv.numero_factura, CONVERT(DATE, fv.fecha_vence) AS vencimiento,
                   fv.total AS monto_Q,
                   CASE WHEN DATEDIFF(DAY,GETDATE(),fv.fecha_vence)<0 THEN 'VENCIDA'
                        WHEN DATEDIFF(DAY,GETDATE(),fv.fecha_vence)<=7 THEN 'POR VENCER'
                        ELSE 'VIGENTE' END AS situacion
            FROM facturas_venta fv JOIN clientes c ON c.id=fv.cliente_id
            WHERE fv.tipo_pago='credito' AND fv.estado='pendiente' AND fv.is_active=1
            ORDER BY fv.fecha_vence ASC
        """)
        cols = [c[0] for c in cursor.description]
        df3 = pd.DataFrame([dict(zip(cols, r)) for r in cursor.fetchall()])
        df3.columns = ["Cliente", "No. Factura", "Vencimiento", "Monto Q", "Situación"]
        dfs["Ctas. por Cobrar"] = (df3, "Cuentas por Cobrar")

        cursor.execute("""
            SELECT DATENAME(MONTH,fecha_emision) AS mes, YEAR(fecha_emision) AS anio,
                   SUM(impuesto_5pct) AS impuesto_Q
            FROM facturas_venta WHERE is_active=1
            GROUP BY YEAR(fecha_emision), MONTH(fecha_emision), DATENAME(MONTH,fecha_emision)
            ORDER BY YEAR(fecha_emision), MONTH(fecha_emision)
        """)
        cols = [c[0] for c in cursor.description]
        df4 = pd.DataFrame([dict(zip(cols, r)) for r in cursor.fetchall()])
        df4.columns = ["Mes", "Año", "Impuesto 5% Q"]
        dfs["Impuestos"] = (df4, "Impuestos por Pagar")

    return _excel_response(dfs, "resumen_ejecutivo_pollo_mayoreo.xlsx")
