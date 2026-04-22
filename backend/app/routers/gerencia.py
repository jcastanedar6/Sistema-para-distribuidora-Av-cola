from datetime import datetime, date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from app.auth.dependencies import require_role
from app.database import get_sqlserver_conn

router = APIRouter(prefix="/gerencia", tags=["gerencia"])
ROLES = ("gerencia", "admin")


def _mes_rango(mes: Optional[str]) -> tuple:
    if mes:
        y, m = map(int, mes.split("-"))
        inicio = date(y, m, 1)
        if m == 12:
            fin = date(y + 1, 1, 1)
        else:
            fin = date(y, m + 1, 1)
    else:
        hoy = date.today()
        inicio = date(hoy.year, hoy.month, 1)
        if hoy.month == 12:
            fin = date(hoy.year + 1, 1, 1)
        else:
            fin = date(hoy.year, hoy.month + 1, 1)
    return inicio, fin


@router.get("/alertas")
def alertas(payload=Depends(require_role(*ROLES))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()

        # Clientes topados o con crédito vencido
        cursor.execute("""
            SELECT
                c.id, c.nombre, c.limite_credito, c.dias_credito,
                ISNULL(SUM(f.total), 0) as saldo_pendiente,
                MIN(f.fecha_vence) as proxima_vence,
                MAX(CASE WHEN f.fecha_vence < GETDATE() THEN 1 ELSE 0 END) as tiene_vencida,
                CASE
                  WHEN c.limite_credito > 0 AND ISNULL(SUM(f.total),0) >= c.limite_credito THEN 1
                  ELSE 0
                END as esta_topado
            FROM clientes c
            JOIN facturas_venta f
              ON f.cliente_id = c.id AND f.tipo_pago='credito' AND f.estado='pendiente'
            WHERE c.is_active = 1
            GROUP BY c.id, c.nombre, c.limite_credito, c.dias_credito
            HAVING
                (c.limite_credito > 0 AND ISNULL(SUM(f.total),0) >= c.limite_credito)
                OR MAX(CASE WHEN f.fecha_vence < GETDATE() THEN 1 ELSE 0 END) = 1
        """)
        cols = [c[0] for c in cursor.description]
        clientes_criticos = [dict(zip(cols, r)) for r in cursor.fetchall()]

        # Facturas proveedor que vencen en 5 días o menos
        cursor.execute("""
            SELECT
                fp.id, fp.numero_factura, fp.total, fp.fecha_vence,
                p.nombre as proveedor, p.telefono,
                DATEDIFF(day, GETDATE(), fp.fecha_vence) as dias_restantes
            FROM facturas_proveedor fp
            JOIN proveedores p ON p.id = fp.proveedor_id
            WHERE fp.tipo_pago = 'credito'
              AND fp.estado = 'pendiente'
              AND fp.fecha_vence <= DATEADD(day, 5, GETDATE())
              AND fp.is_active = 1
            ORDER BY fp.fecha_vence ASC
        """)
        cols2 = [c[0] for c in cursor.description]
        proveedores_por_vencer = [dict(zip(cols2, r)) for r in cursor.fetchall()]

    return {
        "clientes_criticos": clientes_criticos,
        "proveedores_por_vencer": proveedores_por_vencer,
    }


@router.get("/cuentas-cobrar")
def cuentas_cobrar(payload=Depends(require_role(*ROLES))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT f.id, f.numero_factura, f.total, f.fecha_emision, f.fecha_vence,
                   c.nombre as cliente, c.telefono
            FROM facturas_venta f
            JOIN clientes c ON c.id=f.cliente_id
            WHERE f.tipo_pago='credito' AND f.estado='pendiente' AND f.is_active=1
            ORDER BY f.fecha_vence ASC
        """)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.get("/cuentas-pagar")
def cuentas_pagar(payload=Depends(require_role(*ROLES))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT fp.id, fp.numero_factura, fp.total, fp.fecha_emision, fp.fecha_vence,
                   p.nombre as proveedor, p.telefono
            FROM facturas_proveedor fp
            JOIN proveedores p ON p.id=fp.proveedor_id
            WHERE fp.tipo_pago='credito' AND fp.estado='pendiente' AND fp.is_active=1
            ORDER BY fp.fecha_vence ASC
        """)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.get("/impuestos")
def impuestos(mes: Optional[str] = Query(None), payload=Depends(require_role(*ROLES))):
    inicio, fin = _mes_rango(mes)
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT
                SUM(subtotal) as total_subtotal,
                SUM(impuesto_5pct) as total_impuesto,
                SUM(total) as total_facturado,
                COUNT(*) as num_facturas
            FROM facturas_venta
            WHERE estado != 'anulada' AND is_active=1
              AND CAST(fecha_emision AS DATE) >= ? AND CAST(fecha_emision AS DATE) < ?
        """, (inicio, fin))
        row = cursor.fetchone()
        cols = [c[0] for c in cursor.description]
        return dict(zip(cols, row))


@router.get("/ganancias-mes")
def ganancias_mes(mes: Optional[str] = Query(None), payload=Depends(require_role(*ROLES))):
    inicio, fin = _mes_rango(mes)
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT
                SUM(d.margen * d.cantidad) as ganancia_total,
                SUM(d.subtotal_linea) as ventas_total,
                COUNT(DISTINCT f.id) as num_facturas
            FROM detalle_factura_venta d
            JOIN facturas_venta f ON f.id=d.factura_id
            WHERE f.estado != 'anulada' AND f.is_active=1
              AND CAST(f.fecha_emision AS DATE) >= ? AND CAST(f.fecha_emision AS DATE) < ?
        """, (inicio, fin))
        row = cursor.fetchone()
        cols = [c[0] for c in cursor.description]
        return dict(zip(cols, row))


@router.get("/producto-mas-vendido")
def producto_mas_vendido(
    mes: Optional[str] = Query(None),
    payload=Depends(require_role(*ROLES)),
):
    inicio, fin = _mes_rango(mes)
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT TOP 10
                p.id, p.nombre, p.unidad_medida,
                SUM(d.cantidad) as cantidad_total,
                SUM(d.subtotal_linea) as venta_total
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


@router.get("/producto-mas-ganancia")
def producto_mas_ganancia(
    mes: Optional[str] = Query(None),
    payload=Depends(require_role(*ROLES)),
):
    inicio, fin = _mes_rango(mes)
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT TOP 10
                p.id, p.nombre, p.unidad_medida,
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
