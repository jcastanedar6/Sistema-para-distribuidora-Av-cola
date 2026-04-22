"""
Run once to create the initial users in SQL Server.
Usage: python scripts/seed_usuarios.py
"""
import uuid
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from passlib.context import CryptContext
from app.database import get_sqlserver_conn

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

USUARIOS = [
    {
        "correo": "jcastanedati10@gmail.com",
        "nombre": "Juan",
        "apellido": "Castaneda",
        "password": "12345",
        "rol_id": 1,
    },
    {
        "correo": "juanpa-280@hotmail.com",
        "nombre": "Juan Pablo",
        "apellido": "",
        "password": "12345",
        "rol_id": 2,
    },
    {
        "correo": "roxxondj@gmail.com",
        "nombre": "Roxxon",
        "apellido": "",
        "password": "12345",
        "rol_id": 2,
    },
]


def seed():
    with get_sqlserver_conn() as db:
        cursor = db.cursor()
        for u in USUARIOS:
            cursor.execute("SELECT id FROM usuarios WHERE correo=?", (u["correo"],))
            if cursor.fetchone():
                print(f"  SKIP  {u['correo']} (ya existe)")
                continue

            uid = str(uuid.uuid4())
            hashed = pwd_ctx.hash(u["password"])
            cursor.execute(
                """
                INSERT INTO usuarios
                    (id, nombre, apellido, correo, password_hash, rol_id, must_change_pwd)
                VALUES (?,?,?,?,?,?,0)
                """,
                (uid, u["nombre"], u["apellido"], u["correo"], hashed, u["rol_id"]),
            )
            print(f"  OK    {u['correo']}  (rol_id={u['rol_id']})")
        db.commit()
    print("\nDone.")


if __name__ == "__main__":
    seed()
