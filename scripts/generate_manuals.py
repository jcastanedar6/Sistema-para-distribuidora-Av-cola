#!/usr/bin/env python3
"""Genera Manual Técnico y Manual de Usuario en .docx"""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

DESKTOP = Path.home() / "Desktop"
AMARILLO = "FFD700"
ROJO = "CC0000"


def _style(doc):
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(6)


def _heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)
    return h


def _table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            for r in p.runs:
                r.bold = True
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            table.rows[ri + 1].cells[ci].text = str(val)


def _code(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Courier New"
    run.font.size = Pt(9)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)


def _bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    return p


# ====================================================
# MANUAL TÉCNICO
# ====================================================
def generar_manual_tecnico():
    doc = Document()
    _style(doc)

    # Portada
    doc.add_paragraph()
    doc.add_paragraph()
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("Sistema Pollo al Mayoreo Tampiqueño")
    r.font.size = Pt(28)
    r.bold = True
    r.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)

    t2 = doc.add_paragraph()
    t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = t2.add_run("Manual Técnico")
    r2.font.size = Pt(20)
    r2.font.color.rgb = RGBColor(0xFF, 0xD7, 0x00)

    doc.add_paragraph()
    info = doc.add_paragraph()
    info.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info.add_run("Versión 2.0.0\nGuatemala, 2026").font.size = Pt(12)

    doc.add_page_break()

    # Índice
    doc.add_heading("Índice", level=1)
    items = [
        "1. Resumen del Proyecto",
        "2. Stack Tecnológico",
        "3. Arquitectura del Sistema",
        "4. Modelo de Base de Datos",
        "5. Autenticación y Seguridad",
        "6. Módulos del Sistema",
        "7. Despliegue",
        "8. Variables de Entorno",
        "9. API Endpoints",
        "10. Estructura del Proyecto",
        "11. Mantenimiento",
    ]
    for item in items:
        doc.add_paragraph(item)

    doc.add_page_break()

    # 1. Resumen
    _heading(doc, "1. Resumen del Proyecto")
    doc.add_paragraph(
        "Sistema de gestión empresarial para Pollo al Mayoreo Tampiqueño, "
        "una empresa mayorista de productos avícolas en Guatemala. "
        "El sistema maneja facturación al crédito/contado, control de inventario, "
        "gestión de clientes y proveedores, y reportes gerenciales."
    )

    # 2. Stack
    _heading(doc, "2. Stack Tecnológico")
    _table(doc, ["Capa", "Tecnología"], [
        ["Backend", "Python 3.11+ / FastAPI"],
        ["Frontend", "React 18 + Vite + Tailwind CSS"],
        ["BD SQL Server", "Azure Brasil (producción) / Docker (local)"],
        ["BD PostgreSQL", "Neon (cloud serverless)"],
        ["BD MongoDB", "MongoDB Atlas (cloud NoSQL)"],
        ["Autenticación", "JWT + bcrypt"],
        ["Servidor", "Azure México 158.23.58.210 / Ubuntu 24.04"],
        ["Contenedores", "Docker + Docker Compose"],
        ["Proxy", "Nginx (frontend)"],
    ])

    # 3. Arquitectura
    _heading(doc, "3. Arquitectura del Sistema")
    doc.add_paragraph(
        "El sistema sigue una arquitectura de tres capas: frontend React, backend FastAPI, "
        "y múltiples bases de datos seleccionables al login."
    )
    _code(doc, """\
[Cliente Navegador] → Frontend React (:5200)
                         ↓ API (/api)
                     Backend FastAPI (:8000)
                      ↓           ↓          ↓
                SQL Server   PostgreSQL    MongoDB
                (Azure/Docker)  (Neon)    (Atlas)""")
    doc.add_paragraph(
        "El usuario selecciona la base de datos al iniciar sesión. "
        "Esa elección viaja en el JWT y cada request usa la conexión correspondiente. "
        "La autenticación siempre se realiza contra SQL Server (tabla usuarios)."
    )

    # 4. BD
    _heading(doc, "4. Modelo de Base de Datos")
    doc.add_paragraph("Estructura relacional (SQL Server y Neon):")
    _table(doc, ["Tabla", "Descripción"], [
        ["roles", "Roles del sistema (admin, ventas, gerencia)"],
        ["usuarios", "Empleados del sistema con credenciales"],
        ["clientes", "Clientes con límite de crédito y plazo"],
        ["proveedores", "Proveedores de productos"],
        ["productos", "Productos cárnicos y empacados"],
        ["facturas_venta", "Facturas de venta a clientes"],
        ["detalle_factura_venta", "Líneas de cada factura de venta"],
        ["facturas_proveedor", "Facturas de compra a proveedores"],
        ["detalle_factura_proveedor", "Líneas de cada factura de proveedor"],
        ["pagos_factura", "Abonos a facturas de crédito"],
    ])
    doc.add_paragraph("MongoDB Atlas usa colecciones equivalentes con documentos embebidos donde aplica.")

    # 5. Auth
    _heading(doc, "5. Autenticación y Seguridad")
    doc.add_paragraph("El sistema implementa autenticación de dos factores (2FA):")
    _bullet(doc, "El usuario ingresa correo, contraseña y selecciona base de datos")
    _bullet(doc, "Validación de credenciales contra SQL Server")
    _bullet(doc, "Generación de OTP de 6 dígitos con validez de 5 minutos")
    _bullet(doc, "JWT con access token (15 min) y refresh token (7 días)")
    _bullet(doc, "bcrypt para hash de contraseñas")
    _bullet(doc, "Contraseñas temporales para nuevos usuarios")

    # 6. Módulos
    _heading(doc, "6. Módulos del Sistema")
    _heading(doc, "6.1 Módulo Ventas", level=2)
    _bullet(doc, "Creación de facturas al crédito y contado")
    _bullet(doc, "Cálculo automático de costo (precio × 0.85), margen e impuesto (5%)")
    _bullet(doc, "Gestión de clientes y proveedores")
    _bullet(doc, "Registro de abonos a facturas de crédito")
    _bullet(doc, "Facturas de proveedores (crédito/contado)")

    _heading(doc, "6.2 Módulo Gerencia", level=2)
    _bullet(doc, "Dashboard con resumen de ventas del mes")
    _bullet(doc, "Cuentas por cobrar y por pagar")
    _bullet(doc, "Impuestos acumulados del período (5%)")
    _bullet(doc, "Ganancias del mes (suma de márgenes)")
    _bullet(doc, "Producto más vendido y con más ganancia")
    _bullet(doc, "Exportación de reportes a Excel")

    _heading(doc, "6.3 Módulo Admin", level=2)
    _bullet(doc, "CRUD de usuarios con asignación de roles")
    _bullet(doc, "Carga masiva de productos desde CSV")
    _bullet(doc, "Reset de contraseñas con envío por correo")
    _bullet(doc, "Visor de estado de conexión a bases de datos")
    _bullet(doc, "Configuración de parámetros del sistema")

    # 7. Despliegue
    _heading(doc, "7. Despliegue")
    doc.add_paragraph("Local (desarrollo):")
    _code(doc, """\
# Backend
cd backend && source .venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend && npx vite --port 5200""")
    doc.add_paragraph("Producción (Azure):")
    _code(doc, """\
docker compose up -d --build
# Frontend: https://158.23.58.210 (puerto 443)
# Backend: interno puerto 8000""")

    # 8. Variables de Entorno
    _heading(doc, "8. Variables de Entorno (.env)")
    _table(doc, ["Variable", "Descripción"], [
        ["SQLSERVER_DSN", "DSN ODBC para SQL Server"],
        ["NEON_URL", "URL de conexión a PostgreSQL Neon"],
        ["MONGO_URL", "URL de conexión a MongoDB Atlas"],
        ["MONGO_DB", "Nombre de base de datos MongoDB"],
        ["SMTP_HOST", "Servidor SMTP para correo"],
        ["SMTP_PORT", "Puerto SMTP"],
        ["SMTP_USER", "Usuario SMTP"],
        ["SMTP_PASSWORD", "Contraseña SMTP"],
        ["JWT_SECRET", "Secreto para firma de tokens JWT"],
        ["JWT_EXPIRE_MINUTES", "Tiempo de expiración access token"],
        ["JWT_REFRESH_DAYS", "Tiempo de expiración refresh token"],
    ])

    # 9. API
    _heading(doc, "9. API Endpoints Principales")
    _table(doc, ["Método", "Ruta", "Descripción"], [
        ["POST", "/api/auth/login", "Inicio de sesión"],
        ["POST", "/api/auth/refresh", "Renovar token"],
        ["GET", "/api/health", "Health check"],
        ["GET", "/api/ventas/clientes", "Listar clientes"],
        ["GET", "/api/ventas/productos", "Listar productos"],
        ["GET|POST", "/api/ventas/facturas", "CRUD facturas venta"],
        ["GET|POST", "/api/ventas/facturas-proveedor", "CRUD facturas proveedor"],
        ["GET", "/api/gerencia/cuentas-cobrar", "Reporte cuentas por cobrar"],
        ["GET", "/api/gerencia/cuentas-pagar", "Reporte cuentas por pagar"],
        ["GET", "/api/gerencia/impuestos", "Reporte impuestos"],
        ["GET", "/api/gerencia/ganancias-mes", "Ganancias del mes"],
        ["GET", "/api/admin/usuarios", "Gestión de usuarios"],
        ["POST", "/api/admin/productos/importar", "Carga CSV productos"],
    ])

    # 10. Estructura
    _heading(doc, "10. Estructura del Proyecto")
    _code(doc, """\
pollo-mayoreo/
├── backend/
│   ├── app/
│   │   ├── main.py              # Entrypoint FastAPI
│   │   ├── config.py            # Config (.env)
│   │   ├── database.py          # Conexiones multi-BD
│   │   ├── auth/                # JWT, login, OTP
│   │   ├── routers/             # ventas, gerencia, admin
│   │   └── services/            # email, replicación
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/               # Ventas, Gerencia, Admin, Auth
│   │   ├── components/          # UI reutilizables
│   │   ├── services/api.js      # Cliente Axios
│   │   └── theme.js             # Colores corporativos
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
└── scripts/                     # Setup BD, migraciones, seed""")

    # 11. Mantenimiento
    _heading(doc, "11. Mantenimiento")
    doc.add_paragraph("Migración de bases de datos (local):")
    _code(doc, """\
python3 scripts/migrate_neon_to_sqlserver.py""")
    doc.add_paragraph("Seed de usuarios:")
    _code(doc, """\
python3 scripts/seed_fix.py""")
    doc.add_paragraph("Regenerar certificado SSL:")
    _code(doc, """\
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \\
  -keyout certs/key.pem -out certs/cert.pem \\
  -subj "/C=GT/ST=Guatemala/L=Guatemala/O=PolloMayoreo/CN=158.23.58.210\"""")

    doc.add_page_break()
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("— Fin del Manual Técnico —")
    r.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)
    r.bold = True

    doc.save(str(DESKTOP / "Manual_Tecnico_Pollo_Mayoreo.docx"))
    print(f"Manual Técnico guardado en: {DESKTOP / 'Manual_Tecnico_Pollo_Mayoreo.docx'}")


# ====================================================
# MANUAL DE USUARIO
# ====================================================
def generar_manual_usuario():
    doc = Document()
    _style(doc)

    # Portada
    doc.add_paragraph()
    doc.add_paragraph()
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("Sistema Pollo al Mayoreo Tampiqueño")
    r.font.size = Pt(28)
    r.bold = True
    r.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)

    t2 = doc.add_paragraph()
    t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = t2.add_run("Manual de Usuario")
    r2.font.size = Pt(20)
    r2.font.color.rgb = RGBColor(0xFF, 0xD7, 0x00)

    doc.add_paragraph()
    info = doc.add_paragraph()
    info.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info.add_run("Versión 2.0.0\nGuatemala, 2026").font.size = Pt(12)

    doc.add_page_break()

    # Índice
    doc.add_heading("Índice", level=1)
    items = [
        "1. Acceso al Sistema",
        "2. Pantalla de Login",
        "3. Módulo Ventas",
        "   3.1. Facturación",
        "   3.2. Clientes",
        "   3.3. Proveedores",
        "4. Módulo Gerencia",
        "   4.1. Dashboard",
        "   4.2. Cuentas por Cobrar",
        "   4.3. Cuentas por Pagar",
        "   4.4. Impuestos",
        "   4.5. Exportación de Reportes",
        "5. Módulo Admin",
        "   5.1. Usuarios",
        "   5.2. Productos",
        "   5.3. Importar CSV",
        "6. Roles y Permisos",
        "7. Solución de Problemas",
    ]
    for item in items:
        doc.add_paragraph(item)

    doc.add_page_break()

    # 1. Acceso
    _heading(doc, "1. Acceso al Sistema")
    doc.add_paragraph("Para acceder al sistema, abra su navegador web y diríjase a:")
    _bullet(doc, "Entorno local: http://localhost:5200")
    _bullet(doc, "Producción: https://158.23.58.210")
    doc.add_paragraph("Credenciales de prueba:")
    _table(doc, ["Rol", "Correo", "Contraseña"], [
        ["Admin", "jcastanedati10@gmail.com", "Pollo2025!"],
        ["Ventas", "juanpa-280@hotmail.com", "Pollo2025!"],
        ["Gerencia", "roxxondj@gmail.com", "Pollo2025!"],
    ])

    # 2. Login
    _heading(doc, "2. Pantalla de Login")
    doc.add_paragraph("La pantalla de inicio de sesión tiene los siguientes campos:")
    _bullet(doc, "Correo electrónico: ", "Correo electrónico: ")
    _bullet(doc, "Contraseña: ", "Contraseña: ")
    _bullet(doc, "Base de datos: ", "Base de datos: ")
    _bullet(doc, "Seleccione SQL Server, PostgreSQL o MongoDB según corresponda")
    _bullet(doc, "Presione 'Iniciar Sesión'")
    doc.add_paragraph(
        "Si las credenciales son correctas, el sistema le redirigirá al módulo "
        "correspondiente según su rol."
    )

    # 3. Ventas
    _heading(doc, "3. Módulo Ventas")
    _heading(doc, "3.1 Facturación", level=2)
    doc.add_paragraph("Para crear una nueva factura de venta:")
    _bullet(doc, "Seleccione el cliente (o créelo si no existe)")
    _bullet(doc, "Elija tipo de pago: Contado o Crédito")
    _bullet(doc, "Agregue productos con cantidad y precio")
    _bullet(doc, "El sistema calcula automáticamente: costo, margen, impuesto (5%) y total")
    _bullet(doc, "Confirme la factura")
    doc.add_paragraph(
        "Las facturas de crédito aparecen en Cuentas por Cobrar hasta que se registre el pago. "
        "Para registrar un abono, vaya al detalle de la factura y presione 'Registrar Pago'."
    )

    _heading(doc, "3.2 Clientes", level=2)
    _bullet(doc, "Lista de clientes con NIT, dirección, teléfono y correo")
    _bullet(doc, "Crear, editar y desactivar clientes")
    _bullet(doc, "Cada cliente tiene límite de crédito y días de plazo")

    _heading(doc, "3.3 Proveedores", level=2)
    _bullet(doc, "Registro de proveedores con datos de contacto")
    _bullet(doc, "Ingreso de facturas de compra (crédito o contado)")

    # 4. Gerencia
    _heading(doc, "4. Módulo Gerencia")
    _heading(doc, "4.1 Dashboard", level=2)
    doc.add_paragraph(
        "La pantalla principal de Gerencia muestra un resumen ejecutivo con:"
    )
    _bullet(doc, "Ventas del mes actual")
    _bullet(doc, "Ganancias acumuladas")
    _bullet(doc, "Clientes nuevos en el período")
    _bullet(doc, "Gráfico de ventas mensuales")
    _bullet(doc, "Distribución por tipo de pago (contado vs crédito)")

    _heading(doc, "4.2 Cuentas por Cobrar", level=2)
    doc.add_paragraph(
        "Muestra todas las facturas de venta al crédito pendientes de pago. "
        "Incluye: cliente, monto total, saldo pendiente, días de atraso y fecha de vencimiento."
    )

    _heading(doc, "4.3 Cuentas por Pagar", level=2)
    doc.add_paragraph(
        "Muestra las facturas de proveedores pendientes de pago, con montos y fechas de vencimiento."
    )

    _heading(doc, "4.4 Impuestos", level=2)
    doc.add_paragraph(
        "Reporte de impuesto acumulado del 5% sobre las ventas del período seleccionado."
    )

    _heading(doc, "4.5 Exportación de Reportes", level=2)
    doc.add_paragraph(
        "Los reportes pueden exportarse a Excel (.xlsx) usando los botones "
        "'Exportar a Excel' disponibles en cada sección."
    )

    # 5. Admin
    _heading(doc, "5. Módulo Admin")
    _heading(doc, "5.1 Usuarios", level=2)
    doc.add_paragraph("Gestión completa de usuarios del sistema:")
    _bullet(doc, "Crear nuevos usuarios con nombre, correo y rol")
    _bullet(doc, "Asignar contraseña temporal")
    _bullet(doc, "Desactivar usuarios que ya no laboran en la empresa")
    _bullet(doc, "Resetear contraseña (genera nueva contraseña temporal)")

    _heading(doc, "5.2 Productos", level=2)
    _bullet(doc, "Lista de productos con código, nombre y precio de venta")
    _bullet(doc, "Productos cárnicos: se venden por peso (kg)")
    _bullet(doc, "Productos empacados: se venden por unidad")
    _bullet(doc, "Campos: precio costo, precio sugerido, stock actual y mínimo")

    _heading(doc, "5.3 Importar CSV", level=2)
    doc.add_paragraph(
        "Para carga masiva de productos, prepare un archivo CSV con las columnas: "
        "codigo, nombre, tipo, unidad_medida, precio_venta, stock_actual."
    )
    _bullet(doc, "Seleccione el archivo CSV")
    _bullet(doc, "Vista previa de los datos a importar")
    _bullet(doc, "Confirme la importación")

    # 6. Roles
    _heading(doc, "6. Roles y Permisos")
    _table(doc, ["Rol", "Acceso"], [
        ["Admin", "Todos los módulos (Ventas + Gerencia + Admin)"],
        ["Ventas", "Módulo de Ventas (facturación, clientes, proveedores)"],
        ["Gerencia", "Reportes y dashboards (solo lectura)"],
    ])

    # 7. Solución de Problemas
    _heading(doc, "7. Solución de Problemas")
    problemas = [
        ("No puedo iniciar sesión",
         "Verifique que el correo y contraseña sean correctos. "
         "Si seleccionó la base de datos incorrecta, intente con otra opción. "
         "Si olvidó su contraseña, contacte al administrador."),
        ("No veo facturas/clientes/productos",
         "Verifique que seleccionó la base de datos correcta al iniciar sesión. "
         "Los datos pueden estar en SQL Server, Neon o MongoDB."),
        ("Error de conexión al servidor",
         "Verifique que el backend esté corriendo (puerto 8000). "
         "Si está en producción, contacte al administrador del sistema."),
        ("El reporte no carga",
         "Intente aplicar filtros de fecha. Reportes con muchos datos pueden tardar unos segundos."),
    ]
    for prob, sol in problemas:
        _heading(doc, prob, level=2)
        doc.add_paragraph(sol)

    doc.add_page_break()
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("— Fin del Manual de Usuario —")
    r.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)
    r.bold = True

    doc.save(str(DESKTOP / "Manual_Usuario_Pollo_Mayoreo.docx"))
    print(f"Manual de Usuario guardado en: {DESKTOP / 'Manual_Usuario_Pollo_Mayoreo.docx'}")


if __name__ == "__main__":
    generar_manual_tecnico()
    generar_manual_usuario()
