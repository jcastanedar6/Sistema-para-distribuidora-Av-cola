import asyncio
import json
import logging
from datetime import datetime

from app.database import get_sqlserver_conn, get_mysql_conn, get_postgres_conn

logger = logging.getLogger(__name__)
POLL_INTERVAL = 0.5


async def replication_worker():
    logger.info("Replication worker started")
    while True:
        try:
            await _process_pending()
        except Exception as e:
            logger.error(f"Replication error: {e}")
        await asyncio.sleep(POLL_INTERVAL)


async def _process_pending():
    with get_sqlserver_conn() as ss:
        cursor = ss.cursor()
        cursor.execute("""
            SELECT TOP 100 id, tabla, operacion, registro_id, payload
            FROM replicacion_log
            WHERE replicado_mysql = 0 OR replicado_pg = 0
            ORDER BY created_at ASC
        """)
        rows = cursor.fetchall()

        for row in rows:
            event = {
                "id": row.id,
                "tabla": row.tabla,
                "operacion": row.operacion,
                "registro_id": row.registro_id,
                "payload": row.payload,
            }
            mysql_ok = await _replicate_mysql(event)
            pg_ok = await _replicate_postgres(event)

            cursor.execute("""
                UPDATE replicacion_log
                SET replicado_mysql=?, replicado_pg=?, replicado_at=?
                WHERE id=?
            """, (int(mysql_ok), int(pg_ok), datetime.utcnow(), event["id"]))
            ss.commit()


async def _replicate_mysql(event: dict) -> bool:
    try:
        with get_mysql_conn() as conn:
            _apply_event(conn.cursor(), event, dialect="mysql")
            conn.commit()
        return True
    except Exception as e:
        logger.error(f"MySQL replication failed [{event['id']}]: {e}")
        return False


async def _replicate_postgres(event: dict) -> bool:
    try:
        with get_postgres_conn() as conn:
            _apply_event(conn.cursor(), event, dialect="postgres")
            conn.commit()
        return True
    except Exception as e:
        logger.error(f"PostgreSQL replication failed [{event['id']}]: {e}")
        return False


def _apply_event(cursor, event: dict, dialect: str):
    tabla = event["tabla"]
    operacion = event["operacion"]
    payload = json.loads(event["payload"]) if event["payload"] else {}

    if operacion == "DELETE":
        cursor.execute(f"DELETE FROM {tabla} WHERE id = %s", (event["registro_id"],))
        return

    cols = ", ".join(payload.keys())
    vals = tuple(payload.values())
    placeholders = ", ".join(["%s"] * len(vals))

    if dialect == "mysql":
        updates = ", ".join([f"{k}=VALUES({k})" for k in payload.keys()])
        cursor.execute(
            f"INSERT INTO {tabla} ({cols}) VALUES ({placeholders}) "
            f"ON DUPLICATE KEY UPDATE {updates}",
            vals,
        )
    else:
        updates = ", ".join([f"{k}=EXCLUDED.{k}" for k in payload.keys()])
        cursor.execute(
            f"INSERT INTO {tabla} ({cols}) VALUES ({placeholders}) "
            f"ON CONFLICT (id) DO UPDATE SET {updates}",
            vals,
        )
