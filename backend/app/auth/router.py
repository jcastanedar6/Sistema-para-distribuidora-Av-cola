import secrets
import hashlib
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext

from typing import Literal

from app.auth.jwt import create_access_token, create_refresh_token, verify_token
from app.auth.dependencies import require_role
from app.database import get_conn, get_mongo_db
from app.services.email import send_otp_email, send_password_reset_email

router = APIRouter(prefix="/auth", tags=["auth"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

DB_CHOICES = Literal["sqlserver", "postgres", "mongo"]


class LoginPayload(BaseModel):
    correo: EmailStr
    password: str
    db_choice: DB_CHOICES = "sqlserver"


class OTPPayload(BaseModel):
    temp_token: str
    otp: str


class RefreshPayload(BaseModel):
    refresh_token: str


def _verify_password(plain: str, hashed: str) -> bool:
    return pwd_ctx.verify(plain, hashed)


def _hash_password(plain: str) -> str:
    return pwd_ctx.hash(plain)


@router.post("/login")
async def login(payload: LoginPayload):
    db_choice = payload.db_choice if payload.db_choice in ("sqlserver", "postgres") else "postgres"

    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, nombre, apellido, password_hash, rol_id, is_active, must_change_pwd "
            "FROM usuarios WHERE correo = ?",
            (payload.correo,),
        )
        user = cursor.fetchone()

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Credenciales inválidas")
    if not _verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Credenciales inválidas")

    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(
            "UPDATE usuarios SET last_login=? WHERE id=?",
            (datetime.utcnow(), user.id),
        )
        db.commit()

    token_data = {"sub": str(user.id), "rol": user.rol_id, "db": payload.db_choice}
    access_token  = create_access_token(token_data)
    refresh_token = create_refresh_token({"sub": str(user.id), "db": payload.db_choice})

    return {
        "access_token":  access_token,
        "refresh_token": refresh_token,
        "token_type":    "bearer",
        "must_change_pwd": bool(user.must_change_pwd),
        "db_choice": payload.db_choice,
        "user": {
            "nombre": f"{user.nombre} {user.apellido}",
            "rol_id": user.rol_id,
        },
    }


@router.post("/verify-otp")
async def verify_otp(payload: OTPPayload):
    token_data = verify_token(payload.temp_token)
    if token_data.get("type") != "otp":
        raise HTTPException(status_code=401, detail="Token inválido")

    user_id = token_data["sub"]
    db_choice = token_data.get("db", "postgres")
    if db_choice not in ("sqlserver", "postgres"):
        db_choice = "postgres"
    otp_hash = hashlib.sha256(payload.otp.encode()).hexdigest()

    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT id, nombre, rol_id, otp_secret, otp_expires_at, must_change_pwd "
            "FROM usuarios WHERE id=?",
            (user_id,),
        )
        user = cursor.fetchone()

    if not user or user.otp_secret != otp_hash:
        raise HTTPException(status_code=401, detail="Código incorrecto")
    if datetime.utcnow() > user.otp_expires_at:
        raise HTTPException(status_code=401, detail="Código expirado, solicitá uno nuevo")

    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute(
            "UPDATE usuarios SET otp_secret=NULL, otp_expires_at=NULL, last_login=? WHERE id=?",
            (datetime.utcnow(), user_id),
        )
        db.commit()

    access_token = create_access_token({"sub": user_id, "rol": user.rol_id, "db": db_choice})
    refresh_token = create_refresh_token({"sub": user_id, "db": db_choice})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "must_change_pwd": bool(user.must_change_pwd),
        "user": {"nombre": user.nombre, "rol_id": user.rol_id},
    }


@router.post("/refresh")
async def refresh(payload: RefreshPayload):
    data = verify_token(payload.refresh_token)
    if data.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Refresh token inválido")

    db_choice = data.get("db", "postgres")
    if db_choice not in ("sqlserver", "postgres"):
        db_choice = "postgres"

    with get_conn(db_choice) as db:
        cursor = db.cursor()
        cursor.execute("SELECT id, rol_id, is_active FROM usuarios WHERE id=?", (data["sub"],))
        user = cursor.fetchone()

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Usuario inactivo")

    new_access = create_access_token({"sub": str(user.id), "rol": user.rol_id, "db": db_choice})
    new_refresh = create_refresh_token({"sub": str(user.id), "db": db_choice})
    return {"access_token": new_access, "refresh_token": new_refresh, "token_type": "bearer"}


@router.post("/logout")
async def logout():
    return {"message": "Sesión cerrada"}
