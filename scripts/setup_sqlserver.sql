-- ============================================================
-- Pollo al Mayoreo Tampiqueño — SQL Server (BD principal)
-- ============================================================

CREATE TABLE roles (
  id          INT PRIMARY KEY IDENTITY,
  nombre      NVARCHAR(50) NOT NULL,
  descripcion NVARCHAR(200),
  permisos    NVARCHAR(MAX),
  created_at  DATETIME2 DEFAULT GETDATE(),
  is_active   BIT DEFAULT 1
);

INSERT INTO roles (nombre, descripcion) VALUES
  ('admin',    'Acceso total al sistema'),
  ('ventas',   'Módulo de ventas y facturas'),
  ('gerencia', 'Reportes y dashboards');

CREATE TABLE usuarios (
  id              UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  nombre          NVARCHAR(100) NOT NULL,
  apellido        NVARCHAR(100) NOT NULL,
  correo          NVARCHAR(150) NOT NULL UNIQUE,
  password_hash   NVARCHAR(255) NOT NULL,
  rol_id          INT NOT NULL REFERENCES roles(id),
  otp_secret      NVARCHAR(100),
  otp_expires_at  DATETIME2,
  last_login      DATETIME2,
  must_change_pwd BIT DEFAULT 0,
  created_at      DATETIME2 DEFAULT GETDATE(),
  updated_at      DATETIME2 DEFAULT GETDATE(),
  created_by      UNIQUEIDENTIFIER,
  is_active       BIT DEFAULT 1
);

CREATE TABLE clientes (
  id             UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  nombre         NVARCHAR(150) NOT NULL,
  nit            NVARCHAR(20),
  direccion      NVARCHAR(300),
  telefono       NVARCHAR(20),
  correo         NVARCHAR(150),
  limite_credito DECIMAL(12,2) DEFAULT 0,
  dias_credito   INT DEFAULT 30,
  created_at     DATETIME2 DEFAULT GETDATE(),
  updated_at     DATETIME2 DEFAULT GETDATE(),
  created_by     UNIQUEIDENTIFIER,
  is_active      BIT DEFAULT 1
);

CREATE TABLE proveedores (
  id         UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  nombre     NVARCHAR(150) NOT NULL,
  nit        NVARCHAR(20),
  direccion  NVARCHAR(300),
  telefono   NVARCHAR(20),
  correo     NVARCHAR(150),
  created_at DATETIME2 DEFAULT GETDATE(),
  updated_at DATETIME2 DEFAULT GETDATE(),
  created_by UNIQUEIDENTIFIER,
  is_active  BIT DEFAULT 1
);

CREATE TABLE productos (
  id            UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  codigo        NVARCHAR(50) UNIQUE,
  nombre        NVARCHAR(200) NOT NULL,
  descripcion   NVARCHAR(500),
  tipo          NVARCHAR(20) NOT NULL,
  unidad_medida NVARCHAR(20) NOT NULL,
  precio_venta  DECIMAL(12,2) NOT NULL,
  stock_actual  DECIMAL(12,3) NULL,
  stock_minimo  DECIMAL(12,3) NULL,
  created_at    DATETIME2 DEFAULT GETDATE(),
  updated_at    DATETIME2 DEFAULT GETDATE(),
  created_by    UNIQUEIDENTIFIER,
  is_active     BIT DEFAULT 1
);

CREATE TABLE facturas_venta (
  id             UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  numero_factura NVARCHAR(30) NOT NULL UNIQUE,
  tipo_pago      NVARCHAR(20) NOT NULL,
  cliente_id     UNIQUEIDENTIFIER NOT NULL REFERENCES clientes(id),
  fecha_emision  DATETIME2 DEFAULT GETDATE(),
  fecha_vence    DATETIME2,
  fecha_pago     DATETIME2,
  subtotal       DECIMAL(12,2) NOT NULL,
  impuesto_5pct  DECIMAL(12,2) NOT NULL,
  total          DECIMAL(12,2) NOT NULL,
  estado         NVARCHAR(20) DEFAULT 'pendiente',
  notas          NVARCHAR(500),
  created_at     DATETIME2 DEFAULT GETDATE(),
  updated_at     DATETIME2 DEFAULT GETDATE(),
  created_by     UNIQUEIDENTIFIER REFERENCES usuarios(id),
  is_active      BIT DEFAULT 1
);

CREATE TABLE detalle_factura_venta (
  id              UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  factura_id      UNIQUEIDENTIFIER NOT NULL REFERENCES facturas_venta(id),
  producto_id     UNIQUEIDENTIFIER NOT NULL REFERENCES productos(id),
  cantidad        DECIMAL(12,3) NOT NULL,
  precio_unitario DECIMAL(12,2) NOT NULL,
  precio_costo    DECIMAL(12,2) NOT NULL,
  margen          DECIMAL(12,2) NOT NULL,
  subtotal_linea  DECIMAL(12,2) NOT NULL,
  created_at      DATETIME2 DEFAULT GETDATE()
);

CREATE TABLE facturas_proveedor (
  id             UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  numero_factura NVARCHAR(50) NOT NULL,
  tipo_pago      NVARCHAR(20) NOT NULL,
  proveedor_id   UNIQUEIDENTIFIER NOT NULL REFERENCES proveedores(id),
  fecha_emision  DATETIME2 DEFAULT GETDATE(),
  fecha_vence    DATETIME2,
  fecha_pago     DATETIME2,
  subtotal       DECIMAL(12,2) NOT NULL,
  impuesto       DECIMAL(12,2) DEFAULT 0,
  total          DECIMAL(12,2) NOT NULL,
  estado         NVARCHAR(20) DEFAULT 'pendiente',
  notas          NVARCHAR(500),
  created_at     DATETIME2 DEFAULT GETDATE(),
  updated_at     DATETIME2 DEFAULT GETDATE(),
  created_by     UNIQUEIDENTIFIER REFERENCES usuarios(id),
  is_active      BIT DEFAULT 1
);

CREATE TABLE detalle_factura_proveedor (
  id              UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  factura_id      UNIQUEIDENTIFIER NOT NULL REFERENCES facturas_proveedor(id),
  producto_id     UNIQUEIDENTIFIER REFERENCES productos(id),
  descripcion     NVARCHAR(200),
  cantidad        DECIMAL(12,3) NOT NULL,
  precio_unitario DECIMAL(12,2) NOT NULL,
  subtotal_linea  DECIMAL(12,2) NOT NULL,
  created_at      DATETIME2 DEFAULT GETDATE()
);

CREATE TABLE replicacion_log (
  id              BIGINT PRIMARY KEY IDENTITY,
  tabla           NVARCHAR(100) NOT NULL,
  operacion       NVARCHAR(10) NOT NULL,
  registro_id     NVARCHAR(100) NOT NULL,
  payload         NVARCHAR(MAX),
  replicado_mysql BIT DEFAULT 0,
  replicado_pg    BIT DEFAULT 0,
  error_mysql     NVARCHAR(500),
  error_pg        NVARCHAR(500),
  created_at      DATETIME2 DEFAULT GETDATE(),
  replicado_at    DATETIME2
);

-- Índices
CREATE INDEX idx_fv_cliente_estado ON facturas_venta(cliente_id, estado);
CREATE INDEX idx_fv_fecha ON facturas_venta(fecha_emision);
CREATE INDEX idx_dfv_producto ON detalle_factura_venta(producto_id);
CREATE INDEX idx_rep_pendiente ON replicacion_log(replicado_mysql, replicado_pg);
CREATE UNIQUE INDEX idx_usr_correo ON usuarios(correo);

-- Triggers de replicación
GO
CREATE TRIGGER trg_productos_rep ON productos AFTER INSERT, UPDATE, DELETE AS
BEGIN SET NOCOUNT ON;
  INSERT INTO replicacion_log(tabla, operacion, registro_id, payload)
  SELECT 'productos','INSERT',CAST(id AS NVARCHAR(100)),
    (SELECT * FROM inserted i WHERE i.id=inserted.id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
  FROM inserted;
  INSERT INTO replicacion_log(tabla, operacion, registro_id, payload)
  SELECT 'productos','UPDATE',CAST(id AS NVARCHAR(100)),
    (SELECT * FROM inserted i WHERE i.id=inserted.id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
  FROM inserted;
  INSERT INTO replicacion_log(tabla, operacion, registro_id, payload)
  SELECT 'productos','DELETE',CAST(id AS NVARCHAR(100)),NULL FROM deleted;
END;
GO

CREATE TRIGGER trg_facturas_venta_rep ON facturas_venta AFTER INSERT, UPDATE, DELETE AS
BEGIN SET NOCOUNT ON;
  INSERT INTO replicacion_log(tabla, operacion, registro_id, payload)
  SELECT 'facturas_venta','INSERT',CAST(id AS NVARCHAR(100)),
    (SELECT * FROM inserted i WHERE i.id=inserted.id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
  FROM inserted;
  INSERT INTO replicacion_log(tabla, operacion, registro_id, payload)
  SELECT 'facturas_venta','UPDATE',CAST(id AS NVARCHAR(100)),
    (SELECT * FROM inserted i WHERE i.id=inserted.id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
  FROM inserted;
  INSERT INTO replicacion_log(tabla, operacion, registro_id, payload)
  SELECT 'facturas_venta','DELETE',CAST(id AS NVARCHAR(100)),NULL FROM deleted;
END;
GO
