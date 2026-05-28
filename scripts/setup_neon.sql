-- ============================================================
-- Pollo al Mayoreo Tampiqueño — Neon PostgreSQL (cloud)
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE roles (
  id          SERIAL PRIMARY KEY,
  nombre      VARCHAR(50)  NOT NULL,
  descripcion VARCHAR(200),
  permisos    TEXT,
  created_at  TIMESTAMP DEFAULT NOW(),
  is_active   BOOLEAN DEFAULT TRUE
);

INSERT INTO roles (nombre, descripcion) VALUES
  ('admin',    'Acceso total al sistema'),
  ('ventas',   'Módulo de ventas y facturas'),
  ('gerencia', 'Reportes y dashboards');

CREATE TABLE usuarios (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  nombre          VARCHAR(100) NOT NULL,
  apellido        VARCHAR(100) NOT NULL,
  correo          VARCHAR(150) NOT NULL UNIQUE,
  password_hash   VARCHAR(255) NOT NULL,
  rol_id          INT NOT NULL REFERENCES roles(id),
  otp_secret      VARCHAR(100),
  otp_expires_at  TIMESTAMP,
  last_login      TIMESTAMP,
  must_change_pwd BOOLEAN DEFAULT FALSE,
  created_at      TIMESTAMP DEFAULT NOW(),
  updated_at      TIMESTAMP DEFAULT NOW(),
  created_by      UUID,
  is_active       BOOLEAN DEFAULT TRUE
);

CREATE TABLE clientes (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  nombre         VARCHAR(150) NOT NULL,
  nit            VARCHAR(20),
  direccion      VARCHAR(300),
  telefono       VARCHAR(20),
  correo         VARCHAR(150),
  limite_credito NUMERIC(12,2) DEFAULT 0,
  dias_credito   INT DEFAULT 30,
  created_at     TIMESTAMP DEFAULT NOW(),
  updated_at     TIMESTAMP DEFAULT NOW(),
  created_by     UUID,
  is_active      BOOLEAN DEFAULT TRUE
);

CREATE TABLE proveedores (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  nombre     VARCHAR(150) NOT NULL,
  nit        VARCHAR(20),
  direccion  VARCHAR(300),
  telefono   VARCHAR(20),
  correo     VARCHAR(150),
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  created_by UUID,
  is_active  BOOLEAN DEFAULT TRUE
);

CREATE TABLE productos (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  codigo        VARCHAR(50) UNIQUE,
  nombre        VARCHAR(200) NOT NULL,
  descripcion   VARCHAR(500),
  tipo          VARCHAR(20)  NOT NULL,
  unidad_medida VARCHAR(20)  NOT NULL,
  precio_venta  NUMERIC(12,2) NOT NULL,
  stock_actual  NUMERIC(12,3),
  stock_minimo  NUMERIC(12,3),
  created_at    TIMESTAMP DEFAULT NOW(),
  updated_at    TIMESTAMP DEFAULT NOW(),
  created_by    UUID,
  is_active     BOOLEAN DEFAULT TRUE
);

CREATE TABLE facturas_venta (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  numero_factura VARCHAR(30)   NOT NULL UNIQUE,
  tipo_pago      VARCHAR(20)   NOT NULL,
  cliente_id     UUID          NOT NULL REFERENCES clientes(id),
  fecha_emision  TIMESTAMP     DEFAULT NOW(),
  fecha_vence    TIMESTAMP,
  fecha_pago     TIMESTAMP,
  subtotal       NUMERIC(12,2) NOT NULL,
  impuesto_5pct  NUMERIC(12,2) NOT NULL,
  total          NUMERIC(12,2) NOT NULL,
  estado         VARCHAR(20)   DEFAULT 'pendiente',
  notas          VARCHAR(500),
  created_at     TIMESTAMP DEFAULT NOW(),
  updated_at     TIMESTAMP DEFAULT NOW(),
  created_by     UUID REFERENCES usuarios(id),
  is_active      BOOLEAN DEFAULT TRUE
);

CREATE TABLE detalle_factura_venta (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  factura_id      UUID          NOT NULL REFERENCES facturas_venta(id),
  producto_id     UUID          NOT NULL REFERENCES productos(id),
  cantidad        NUMERIC(12,3) NOT NULL,
  precio_unitario NUMERIC(12,2) NOT NULL,
  precio_costo    NUMERIC(12,2) NOT NULL,
  margen          NUMERIC(12,2) NOT NULL,
  subtotal_linea  NUMERIC(12,2) NOT NULL,
  created_at      TIMESTAMP DEFAULT NOW()
);

CREATE TABLE facturas_proveedor (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  numero_factura VARCHAR(50)   NOT NULL,
  tipo_pago      VARCHAR(20)   NOT NULL,
  proveedor_id   UUID          NOT NULL REFERENCES proveedores(id),
  fecha_emision  TIMESTAMP     DEFAULT NOW(),
  fecha_vence    TIMESTAMP,
  fecha_pago     TIMESTAMP,
  subtotal       NUMERIC(12,2) NOT NULL,
  impuesto       NUMERIC(12,2) DEFAULT 0,
  total          NUMERIC(12,2) NOT NULL,
  estado         VARCHAR(20)   DEFAULT 'pendiente',
  notas          VARCHAR(500),
  created_at     TIMESTAMP DEFAULT NOW(),
  updated_at     TIMESTAMP DEFAULT NOW(),
  created_by     UUID REFERENCES usuarios(id),
  is_active      BOOLEAN DEFAULT TRUE
);

CREATE TABLE detalle_factura_proveedor (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  factura_id      UUID          NOT NULL REFERENCES facturas_proveedor(id),
  producto_id     UUID          REFERENCES productos(id),
  descripcion     VARCHAR(200),
  cantidad        NUMERIC(12,3) NOT NULL,
  precio_unitario NUMERIC(12,2) NOT NULL,
  subtotal_linea  NUMERIC(12,2) NOT NULL,
  created_at      TIMESTAMP DEFAULT NOW()
);

-- Índices
CREATE INDEX idx_fv_cliente_estado ON facturas_venta(cliente_id, estado);
CREATE INDEX idx_fv_fecha          ON facturas_venta(fecha_emision);
CREATE INDEX idx_dfv_producto      ON detalle_factura_venta(producto_id);
CREATE UNIQUE INDEX idx_usr_correo ON usuarios(correo);
