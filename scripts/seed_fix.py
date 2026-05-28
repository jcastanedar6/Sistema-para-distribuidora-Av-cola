import uuid, sys
sys.path.insert(0, '/app')
from passlib.context import CryptContext
from app.database import get_conn

pwd_ctx = CryptContext(schemes=['bcrypt'], deprecated='auto')

usuarios = [
    ('jcastanedati10@gmail.com', 'Juan', 'Castaneda', '12345', 1),
    ('juanpa-280@hotmail.com', 'Juan Pablo', '', '12345', 2),
    ('roxxondj@gmail.com', 'Roxxon', '', '12345', 2),
]

with get_conn('sqlserver') as db:
    cursor = db.cursor()
    for correo, nombre, apellido, pwd, rol_id in usuarios:
        cursor.execute('SELECT id FROM usuarios WHERE correo=?', (correo,))
        if cursor.fetchone():
            print(f'SKIP {correo}')
            continue
        uid = str(uuid.uuid4())
        hashed = pwd_ctx.hash(pwd)
        cursor.execute(
            'INSERT INTO usuarios (id, nombre, apellido, correo, password_hash, rol_id, must_change_pwd) VALUES (?,?,?,?,?,?,0)',
            (uid, nombre, apellido, correo, hashed, rol_id)
        )
        print(f'OK {correo}')
    db.commit()
print('Done.')
