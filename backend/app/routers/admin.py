import uuid
import secrets
import io
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import pandas as pd

from app.auth.dependencies import require_role
from app.database import get_sqlserver_conn, get_mysql_conn
from app.services.email import send_password_reset_email

router = APIRouter(prefix="/admin", tags=["admin"])
ROLE_ADMIN = ("admin",)
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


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
    precio_venta: float


# ─── Usuarios ─────────────────────────────────────────────────────────────────

@router.get("/usuarios")
def listar_usuarios(payload=Depends(require_role(*ROLE_ADMIN))):
    with get_sqlserver_conn() as db:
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

    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id FROM usuarios WHERE correo=?", (data.correo,)
        )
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
    with get_sqlserver_conn() as db:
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
    with get_sqlserver_conn() as db:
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

    with get_sqlserver_conn() as db:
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
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, codigo, nombre, tipo, unidad_medida, precio_venta, is_active "
            "FROM productos ORDER BY nombre"
        )
        cols = [c[0] for c in cursor.description]
        rows = []
        for row in cursor.fetchall():
            r = dict(zip(cols, row))
            r["precio_costo"] = round(r["precio_venta"] * 0.85, 2)
            rows.append(r)
        return rows


@router.post("/productos", status_code=201)
def crear_producto(data: ProductoIn, payload=Depends(require_role(*ROLE_ADMIN))):
    pid = str(uuid.uuid4())
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO productos (id, codigo, nombre, descripcion, tipo, unidad_medida, precio_venta, created_by)
            VALUES (?,?,?,?,?,?,?,?)
        """, (pid, data.codigo, data.nombre, data.descripcion, data.tipo,
              data.unidad_medida, data.precio_venta, payload["sub"]))
        db.commit()
    return {"id": pid, "nombre": data.nombre}


@router.patch("/productos/{pid}")
def editar_producto(pid: str, data: ProductoIn, payload=Depends(require_role(*ROLE_ADMIN))):
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        cursor.execute("""
            UPDATE productos SET codigo=?, nombre=?, descripcion=?, tipo=?,
              unidad_medida=?, precio_venta=?, updated_at=GETDATE()
            WHERE id=?
        """, (data.codigo, data.nombre, data.descripcion, data.tipo,
              data.unidad_medida, data.precio_venta, pid))
        if cursor.rowcount == 0:
            raise HTTPException(404, "Producto no encontrado")
        db.commit()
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

    imported = 0
    errors = []

    with get_mysql_conn() as conn:
        cursor = conn.cursor()
        for _, row in df.iterrows():
            try:
                pid = str(uuid.uuid4())
                cursor.execute("""
                    INSERT INTO productos (id, codigo, nombre, tipo, unidad_medida, precio_venta, is_active)
                    VALUES (%s,%s,%s,%s,%s,%s,1)
                    ON DUPLICATE KEY UPDATE
                      nombre=VALUES(nombre), precio_venta=VALUES(precio_venta)
                """, (pid, row["codigo"], row["nombre"], row["tipo"],
                      row["unidad_medida"], float(row["precio_venta"])))
                imported += 1
            except Exception as e:
                errors.append({"fila": row.get("codigo", "?"), "error": str(e)})
        conn.commit()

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


# ─── Estado BDs ───────────────────────────────────────────────────────────────

@router.get("/bd-status")
def bd_status(payload=Depends(require_role(*ROLE_ADMIN))):
    import time

    resultados = []
    activa = None

    # SQL Server
    try:
        t0 = time.monotonic()
        with get_sqlserver_conn() as db:
            db.cursor().execute("SELECT 1")
        ms = round((time.monotonic() - t0) * 1000)
        resultados.append({"nombre": "SQL Server", "estado": "online", "ms": ms, "prioridad": 1})
        if not activa:
            activa = "SQL Server"
    except Exception as e:
        resultados.append({"nombre": "SQL Server", "estado": "offline", "ms": None, "prioridad": 1, "error": str(e)})

    # MySQL
    try:
        t0 = time.monotonic()
        with get_mysql_conn() as db:
            db.cursor().execute("SELECT 1")
        ms = round((time.monotonic() - t0) * 1000)
        resultados.append({"nombre": "MySQL", "estado": "online", "ms": ms, "prioridad": 2})
        if not activa:
            activa = "MySQL"
    except Exception as e:
        resultados.append({"nombre": "MySQL", "estado": "offline", "ms": None, "prioridad": 2, "error": str(e)})

    # PostgreSQL
    try:
        t0 = time.monotonic()
        with get_postgres_conn() as db:
            db.cursor().execute("SELECT 1")
        ms = round((time.monotonic() - t0) * 1000)
        resultados.append({"nombre": "PostgreSQL", "estado": "online", "ms": ms, "prioridad": 3})
        if not activa:
            activa = "PostgreSQL"
    except Exception as e:
        resultados.append({"nombre": "PostgreSQL", "estado": "offline", "ms": None, "prioridad": 3, "error": str(e)})

    # Pendientes de replicación (solo si SQL Server está online)
    replicacion = None
    try:
        with get_sqlserver_conn() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT
                    SUM(CASE WHEN replicado_mysql=0 THEN 1 ELSE 0 END) as pendientes_mysql,
                    SUM(CASE WHEN replicado_pg=0 THEN 1 ELSE 0 END) as pendientes_pg,
                    MAX(replicado_at) as ultimo_replicado
                FROM replicacion_log
            """)
            row = cursor.fetchone()
            replicacion = {
                "pendientes_mysql": row[0] or 0,
                "pendientes_pg":    row[1] or 0,
                "ultimo_replicado": str(row[2]) if row[2] else None,
            }
    except:
        pass

    return {
        "bd_activa": activa,
        "bases": resultados,
        "replicacion": replicacion,
    }
