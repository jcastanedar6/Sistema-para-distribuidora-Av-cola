from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from app.auth.jwt import verify_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

ROL_MAP = {1: "admin", 2: "ventas", 3: "gerencia"}


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    payload = verify_token(token)
    if payload.get("type") == "otp" or payload.get("type") == "refresh":
        raise HTTPException(status_code=401, detail="Token inválido")
    return payload


def require_role(*roles: str):
    def checker(payload: dict = Depends(get_current_user)):
        user_rol = ROL_MAP.get(payload.get("rol"))
        if user_rol not in roles:
            raise HTTPException(status_code=403, detail="Sin permiso para esta acción")
        return payload
    return checker
