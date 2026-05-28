import logging
import uuid
import secrets
import io
import time
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import pandas as pd

from app.auth.dependencies import require_role
from app.database import get_conn, get_mongo_db
from app.services.email import send_password_reset_email

router = APIRouter(prefix="/admin", tags=["admin"])
ROLE_ADMIN = ("admin",)
logger = logging.getLogger(__name__)
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
_SQL_DBS = ("sqlserver", "postgres")


class UsuarioIn(BaseModel):
    nombre: str
    apellido: str
    correo: EmailStr
    rol_id: int
    password: Optional[str] = None


class ProductoIn(BaseModel):
    codigo: Optional[str] = None
    nombre: str
    descripcion: Optional[str] = None
    tipo: str
    unidad_medida: str
    precio_venta: float = 0.0
    stock_minimo: Optional[float] = None


# ─── Usuarios — siempre SQL Server (fuente de verdad de auth) ─────────────────

@router.get("/usuarios")
def listar_usuarios(payload=Depends(require_role(*ROLE_ADMIN))):
    with get_conn("sqlserver") as db:
        cursor = db.cursor()
        cursor.execute("""
            SELECT u.id, u.nombre, u.apellido, u.correo, u.rol_id,
                   u.is_active, u.last_login, u.must_change_pwd, r.nombre as rol_nombre
            FROM usuarios u JOIN roles r ON r.id=u.rol_id
            ORDER BY u.nombre
        """)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


@router.post("/usuarios", status_code=201)
def crear_usuario(data: UsuarioIn, payload=Depends(require_role(*ROLE_ADMIN))):
    uid = str(uuid.uuid4())
    pwd = data.password or secrets.token_urlsafe(10)
    hashed = pwd_ctx.hash(pwd)
    must_change = 1 if not data.password else 0
    with get_conn("sqlserver") as db:
        cursor = db.cursor()
        cursor.execute("SELECT id FROM usuarios WHERE correo=?", (data.correo,))
        if cursor.fetchone():
            raise HTTPException(409, "El correo ya está registrado")
        cursor.execute("""
            INSERT INTO usuarios (id, nombre, apellido, correo, password_hash, rol_id,
                                  must_change_pwd, created_by)
            VALUES (?,?,?,?,?,?,?,?)
        """, (uid, data.nombre, data.apellido, data.correo, hashed,
              data.rol_id, must_change, payload["sub"]))
        db.commit()
    return {"id": uid, "correo": data.correo, "temp_password": pwd if must_change else None}


@router.patch("/usuarios/{uid}")
def editar_usuario(uid: str, data: UsuarioIn, payload=Depends(require_role(*ROLE_ADMIN))):
    with get_conn("sqlserver") as db:
        cursor = db.cursor()
        cursor.execute("""
            UPDATE usuarios SET nombre=?, apellido=?, correo=?, rol_id=?, updated_at=GETDATE()
            WHERE id=?
        """, (data.nombre, data.apellido, data.correo, data.rol_id, uid))
        if cursor.rowcount == 0:
            raise HTTPException(404, "Usuario no encontrado")
        db.commit()
    return {"message": "Usuario actualizado"}


@router.delete("/usuarios/{uid}")
def desactivar_usuario(uid: str, payload=Depends(require_role(*ROLE_ADMIN))):
    if uid == payload["sub"]:
        raise HTTPException(400, "No podés desactivar tu propia cuenta")
    with get_conn("sqlserver") as db:
        cursor = db.cursor()
        cursor.execute("UPDATE usuarios SET is_active=0 WHERE id=?", (uid,))
        if cursor.rowcount == 0:
            raise HTTPException(404, "Usuario no encontrado")
        db.commit()
    return {"message": "Usuario desactivado"}


@router.post("/usuarios/{uid}/reset-password")
async def reset_password(uid: str, payload=Depends(require_role(*ROLE_ADMIN))):
    temp_pwd = secrets.token_urlsafe(10)
    hashed = pwd_ctx.hash(temp_pwd)
    with get_conn("sqlserver") as db:
        cursor = db.cursor()
        cursor.execute("SELECT correo, nombre FROM usuarios WHERE id=?", (uid,))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(404, "Usuario no encontrado")
        cursor.execute(
            "UPDATE usuarios SET password_hash=?, must_change_pwd=1 WHERE id=?",
            (hashed, uid),
        )
        db.commit()
    await send_password_reset_email(user.correo, user.nombre, temp_pwd)
    return {"message": f"Contraseña temporal enviada a {user.correo}"}


# ─── Productos ────────────────────────────────────────────────────────────────

@router.get("/productos")
def listar_productos(payload=Depends(require_role(*ROLE_ADMIN))):
    db_choice = payload.get("db", "sqlserver")
    if db_choice == "mongo":
        mdb = get_mongo_db()
        docs = list(mdb.productos.find({}).sort("nombre", 1))
        for d in docs:
            d["id"] = str(d.pop("_id"))
            pv = d.get("precio_venta") or 0
            d["precio_costo"] = round(pv / 1.30, 2) if pv else 0.0
        return docs
    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, codigo, nombre, tipo, unidad_medida, precio_venta, "
            "stock_actual, stock_minimo, is_active FROM productos ORDER BY nombre"
        )
        cols = [c[0] for c in cursor.description]
        rows = []
        for row in cursor.fetchall():
            r = dict(zip(cols, row))
            r["precio_costo"] = round(float(r["precio_venta"]) / 1.30, 2) if r["precio_venta"] else 0.0
            r["stock_actual"] = float(r["stock_actual"]) if r["stock_actual"] is not None else None
            r["stock_minimo"] = float(r["stock_minimo"]) if r["stock_minimo"] is not None else None
            rows.append(r)
        return rows


@router.post("/productos", status_code=201)
def crear_producto(data: ProductoIn, payload=Depends(require_role(*ROLE_ADMIN))):
    pid = str(uuid.uuid4())
    now = datetime.utcnow()

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute("""
                    INSERT INTO productos (id, codigo, nombre, descripcion, tipo, unidad_medida, precio_venta, stock_minimo, created_by)
                    VALUES (?,?,?,?,?,?,?,?,?)
                """, (pid, data.codigo, data.nombre, data.descripcion, data.tipo,
                      data.unidad_medida, data.precio_venta, data.stock_minimo, payload["sub"]))
                db.commit()
        except Exception as e:
            logger.error(f"crear_producto [{target}]: {e}")

    try:
        get_mongo_db().productos.insert_one({
            "_id": pid, "codigo": data.codigo, "nombre": data.nombre,
            "descripcion": data.descripcion, "tipo": data.tipo,
            "unidad_medida": data.unidad_medida, "precio_venta": data.precio_venta,
            "stock_actual": None, "stock_minimo": data.stock_minimo,
            "created_by": payload["sub"], "created_at": now, "is_active": True,
        })
    except Exception as e:
        logger.error(f"crear_producto [mongo]: {e}")

    return {"id": pid, "nombre": data.nombre}


@router.patch("/productos/{pid}")
def editar_producto(pid: str, data: ProductoIn, payload=Depends(require_role(*ROLE_ADMIN))):
    now = datetime.utcnow()
    found = False

    for target in _SQL_DBS:
        try:
            with get_conn(target) as db:
                cursor = db.cursor()
                cursor.execute("""
                    UPDATE productos SET codigo=?, nombre=?, descripcion=?, tipo=?,
                      unidad_medida=?, precio_venta=?, stock_minimo=?, updated_at=GETDATE()
                    WHERE id=?
                """, (data.codigo, data.nombre, data.descripcion, data.tipo,
                      data.unidad_medida, data.precio_venta, data.stock_minimo, pid))
                if cursor.rowcount > 0:
                    found = True
                db.commit()
        except Exception as e:
            logger.error(f"editar_producto [{target}]: {e}")

    try:
        result = get_mongo_db().productos.update_one(
            {"_id": pid},
            {"$set": {"codigo": data.codigo, "nombre": data.nombre,
                      "descripcion": data.descripcion, "tipo": data.tipo,
                      "unidad_medida": data.unidad_medida, "precio_venta": data.precio_venta,
                      "stock_minimo": data.stock_minimo, "updated_at": now}},
        )
        if result.matched_count > 0:
            found = True
    except Exception as e:
        logger.error(f"editar_producto [mongo]: {e}")

    if not found:
        raise HTTPException(404, "Producto no encontrado")
    return {"message": "Producto actualizado"}


@router.post("/productos/importar-csv")
async def importar_csv(file: UploadFile = File(...), payload=Depends(require_role(*ROLE_ADMIN))):
    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception:
        raise HTTPException(400, "Archivo CSV inválido")

    required = {"codigo", "nombre", "tipo", "unidad_medida", "precio_venta"}
    if not required.issubset(df.columns):
        raise HTTPException(400, f"El CSV debe tener las columnas: {', '.join(required)}")

    imported, errors = 0, []
    now = datetime.utcnow()

    for _, row in df.iterrows():
        codigo = str(row["codigo"])
        nombre = row["nombre"]
        tipo = row["tipo"]
        unidad = row["unidad_medida"]
        precio = float(row["precio_venta"])

        row_ok = False
        for target in _SQL_DBS:
            try:
                with get_conn(target) as db:
                    cursor = db.cursor()
                    cursor.execute("SELECT id FROM productos WHERE codigo=?", (codigo,))
                    existing = cursor.fetchone()
                    if existing:
                        cursor.execute(
                            "UPDATE productos SET nombre=?, precio_venta=?, updated_at=GETDATE() WHERE codigo=?",
                            (nombre, precio, codigo),
                        )
                    else:
                        pid = str(uuid.uuid4())
                        cursor.execute("""
                            INSERT INTO productos (id, codigo, nombre, tipo, unidad_medida, precio_venta, created_by)
                            VALUES (?,?,?,?,?,?,?)
                        """, (pid, codigo, nombre, tipo, unidad, precio, payload["sub"]))
                    db.commit()
                    row_ok = True
            except Exception as e:
                logger.error(f"importar_csv [{target}] fila {codigo}: {e}")

        try:
            get_mongo_db().productos.update_one(
                {"codigo": codigo},
                {"$set": {"nombre": nombre, "tipo": tipo, "unidad_medida": unidad,
                           "precio_venta": precio, "updated_at": now},
                 "$setOnInsert": {
                    "_id": str(uuid.uuid4()), "codigo": codigo,
                    "descripcion": None, "stock_actual": None, "stock_minimo": None,
                    "is_active": True, "created_by": payload["sub"], "created_at": now,
                }},
                upsert=True,
            )
            row_ok = True
        except Exception as e:
            logger.error(f"importar_csv [mongo] fila {codigo}: {e}")

        if row_ok:
            imported += 1
        else:
            errors.append({"fila": codigo, "error": "Falló en todas las BDs"})

    return {"importados": imported, "errores": errors}


# ─── Configuración ────────────────────────────────────────────────────────────

@router.get("/configuracion")
def ver_configuracion(payload=Depends(require_role(*ROLE_ADMIN))):
    return {
        "tasa_impuesto": 0.05,
        "moneda": "GTQ",
        "formato_moneda": "Q #,##0.00",
        "formato_fecha": "DD/MM/YYYY",
    }


# ─── Estado de BDs ────────────────────────────────────────────────────────────

@router.get("/bd-status")
def bd_status(payload=Depends(require_role(*ROLE_ADMIN))):
    resultados = []

    try:
        t0 = time.monotonic()
        with get_conn("sqlserver") as db:
            db.cursor().execute("SELECT 1")
        ms = round((time.monotonic() - t0) * 1000)
        resultados.append({
            "nombre": "SQL Server", "tipo": "Relacional",
            "host": "Azure Brasil (on-premise)", "estado": "online", "ms": ms,
        })
    except Exception as e:
        resultados.append({
            "nombre": "SQL Server", "tipo": "Relacional",
            "host": "Azure Brasil (on-premise)", "estado": "offline", "ms": None, "error": str(e),
        })

    try:
        t0 = time.monotonic()
        with get_conn("postgres") as db:
            db.cursor().execute("SELECT 1")
        ms = round((time.monotonic() - t0) * 1000)
        resultados.append({
            "nombre": "Neon PostgreSQL", "tipo": "Relacional Cloud",
            "host": "AWS us-east-1 (Neon)", "estado": "online", "ms": ms,
        })
    except Exception as e:
        resultados.append({
            "nombre": "Neon PostgreSQL", "tipo": "Relacional Cloud",
            "host": "AWS us-east-1 (Neon)", "estado": "offline", "ms": None, "error": str(e),
        })

    try:
        t0 = time.monotonic()
        mdb = get_mongo_db()
        mdb.client.admin.command("ping")
        ms = round((time.monotonic() - t0) * 1000)
        resultados.append({
            "nombre": "MongoDB Atlas", "tipo": "NoSQL Cloud",
            "host": "MongoDB Atlas (cloud)", "estado": "online", "ms": ms,
        })
    except Exception as e:
        resultados.append({
            "nombre": "MongoDB Atlas", "tipo": "NoSQL Cloud",
            "host": "MongoDB Atlas (cloud)", "estado": "offline", "ms": None, "error": str(e),
        })

    return {"bases": resultados}
