-- ============================================================
--  POLLO AL MAYOREO TAMPIQUEÑO
--  Base de Datos — Microsoft SQL Server
--  Proyecto Final | Bases de Datos II
--  Universidad Mariano Gálvez de Guatemala
-- ============================================================
--
--  DESCRIPCIÓN DEL SISTEMA
--  Sistema de gestión de ventas y compras para empresa
--  distribuidora de productos avícolas en Guatemala.
--  Régimen fiscal: Pequeño Contribuyente (5% sobre ingresos).
--
--  ENTIDADES FUERTES (tablas independientes):
--    roles, clientes, proveedores, productos, usuarios
--
--  ENTIDADES DÉBILES (tablas de transacciones):
--    facturas_venta, detalle_factura_venta
--    facturas_proveedor, detalle_factura_proveedor
--
--  ARQUITECTURA MULTI-BD (Georeplicación):
--    Primario  → SQL Server  (Azure México)
--    Réplica A → PostgreSQL  (Neon — AWS us-east-1)
--    Réplica B → MongoDB     (Atlas — cloud global)
-- ============================================================

IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'pollo_mayoreo_escuela')
    CREATE DATABASE pollo_mayoreo_escuela;
GO

USE pollo_mayoreo_escuela;
GO

-- ============================================================
--  ENTIDADES FUERTES
-- ============================================================

-- roles: define los niveles de acceso del sistema
CREATE TABLE roles (
  id          INT           PRIMARY KEY IDENTITY(1,1),
  nombre      NVARCHAR(50)  NOT NULL,
  descripcion NVARCHAR(200),
  created_at  DATETIME2     DEFAULT GETDATE(),
  is_active   BIT           DEFAULT 1
);

-- clientes: empresas o personas que compran productos
CREATE TABLE clientes (
  id             UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  nombre         NVARCHAR(150) NOT NULL,
  nit            NVARCHAR(20),
  direccion      NVARCHAR(300),
  telefono       NVARCHAR(20),
  correo         NVARCHAR(150),
  limite_credito DECIMAL(12,2) DEFAULT 0.00,
  dias_credito   INT           DEFAULT 30,
  created_at     DATETIME2     DEFAULT GETDATE(),
  updated_at     DATETIME2     DEFAULT GETDATE(),
  is_active      BIT           DEFAULT 1
);

-- proveedores: empresas que suministran los productos avícolas
CREATE TABLE proveedores (
  id         UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  nombre     NVARCHAR(150) NOT NULL,
  nit        NVARCHAR(20),
  direccion  NVARCHAR(300),
  telefono   NVARCHAR(20),
  correo     NVARCHAR(150),
  created_at DATETIME2     DEFAULT GETDATE(),
  updated_at DATETIME2     DEFAULT GETDATE(),
  is_active  BIT           DEFAULT 1
);

-- productos: catálogo de productos cárnicos y empacados
CREATE TABLE productos (
  id            UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  codigo        NVARCHAR(50)  UNIQUE,
  nombre        NVARCHAR(200) NOT NULL,
  descripcion   NVARCHAR(500),
  tipo          NVARCHAR(20)  NOT NULL,    -- 'carnico' | 'empacado'
  unidad_medida NVARCHAR(20)  NOT NULL,    -- 'kg' | 'lb' | 'unidad'
  precio_venta  DECIMAL(12,2) NOT NULL,
  stock_actual  DECIMAL(12,3) NULL,
  stock_minimo  DECIMAL(12,3) NULL,
  created_at    DATETIME2     DEFAULT GETDATE(),
  updated_at    DATETIME2     DEFAULT GETDATE(),
  is_active     BIT           DEFAULT 1
);

-- usuarios: empleados con acceso al sistema (depende de roles)
CREATE TABLE usuarios (
  id              UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  nombre          NVARCHAR(100) NOT NULL,
  apellido        NVARCHAR(100) NOT NULL,
  correo          NVARCHAR(150) NOT NULL UNIQUE,
  password_hash   NVARCHAR(255) NOT NULL,
  rol_id          INT           NOT NULL REFERENCES roles(id),
  last_login      DATETIME2,
  must_change_pwd BIT           DEFAULT 0,
  created_at      DATETIME2     DEFAULT GETDATE(),
  updated_at      DATETIME2     DEFAULT GETDATE(),
  is_active       BIT           DEFAULT 1
);

-- ============================================================
--  ENTIDADES DÉBILES (transacciones)
-- ============================================================

-- facturas_venta: cabecera de venta al cliente
CREATE TABLE facturas_venta (
  id             UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  numero_factura NVARCHAR(30)     NOT NULL UNIQUE,
  tipo_pago      NVARCHAR(20)     NOT NULL,    -- 'contado' | 'credito'
  cliente_id     UNIQUEIDENTIFIER NOT NULL REFERENCES clientes(id),
  usuario_id     UNIQUEIDENTIFIER NOT NULL REFERENCES usuarios(id),
  fecha_emision  DATETIME2        DEFAULT GETDATE(),
  fecha_vence    DATETIME2,
  fecha_pago     DATETIME2,
  subtotal       DECIMAL(12,2)    NOT NULL,
  impuesto_5pct  DECIMAL(12,2)    NOT NULL,    -- subtotal * 0.05
  total          DECIMAL(12,2)    NOT NULL,
  estado         NVARCHAR(20)     DEFAULT 'pendiente',  -- 'pendiente' | 'pagada' | 'anulada'
  notas          NVARCHAR(500),
  created_at     DATETIME2        DEFAULT GETDATE(),
  updated_at     DATETIME2        DEFAULT GETDATE(),
  is_active      BIT              DEFAULT 1
);

-- detalle_factura_venta: líneas de producto por factura de venta
CREATE TABLE detalle_factura_venta (
  id              UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  factura_id      UNIQUEIDENTIFIER NOT NULL REFERENCES facturas_venta(id),
  producto_id     UNIQUEIDENTIFIER NOT NULL REFERENCES productos(id),
  cantidad        DECIMAL(12,3)    NOT NULL,
  precio_unitario DECIMAL(12,2)    NOT NULL,
  precio_costo    DECIMAL(12,2)    NOT NULL,   -- precio_unitario * 0.85
  margen          DECIMAL(12,2)    NOT NULL,   -- precio_unitario - precio_costo
  subtotal_linea  DECIMAL(12,2)    NOT NULL,
  created_at      DATETIME2        DEFAULT GETDATE()
);

-- facturas_proveedor: cabecera de compra al proveedor
CREATE TABLE facturas_proveedor (
  id             UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  numero_factura NVARCHAR(50)     NOT NULL,
  tipo_pago      NVARCHAR(20)     NOT NULL,    -- 'contado' | 'credito'
  proveedor_id   UNIQUEIDENTIFIER NOT NULL REFERENCES proveedores(id),
  usuario_id     UNIQUEIDENTIFIER NOT NULL REFERENCES usuarios(id),
  fecha_emision  DATETIME2        DEFAULT GETDATE(),
  fecha_vence    DATETIME2,
  fecha_pago     DATETIME2,
  subtotal       DECIMAL(12,2)    NOT NULL,
  impuesto       DECIMAL(12,2)    DEFAULT 0.00,
  total          DECIMAL(12,2)    NOT NULL,
  estado         NVARCHAR(20)     DEFAULT 'pendiente',
  notas          NVARCHAR(500),
  created_at     DATETIME2        DEFAULT GETDATE(),
  updated_at     DATETIME2        DEFAULT GETDATE(),
  is_active      BIT              DEFAULT 1
);

-- detalle_factura_proveedor: líneas de producto por factura de compra
CREATE TABLE detalle_factura_proveedor (
  id              UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
  factura_id      UNIQUEIDENTIFIER NOT NULL REFERENCES facturas_proveedor(id),
  producto_id     UNIQUEIDENTIFIER          REFERENCES productos(id),
  descripcion     NVARCHAR(200),
  cantidad        DECIMAL(12,3)    NOT NULL,
  precio_unitario DECIMAL(12,2)    NOT NULL,
  subtotal_linea  DECIMAL(12,2)    NOT NULL,
  created_at      DATETIME2        DEFAULT GETDATE()
);

-- ============================================================
--  TABLA DE GEOREPLICACIÓN
--  Registra cambios para sincronizar con Neon y MongoDB Atlas
-- ============================================================

CREATE TABLE replicacion_log (
  id              BIGINT        PRIMARY KEY IDENTITY(1,1),
  tabla           NVARCHAR(100) NOT NULL,
  operacion       NVARCHAR(10)  NOT NULL,   -- 'INSERT' | 'UPDATE' | 'DELETE'
  registro_id     NVARCHAR(100) NOT NULL,
  payload         NVARCHAR(MAX),            -- JSON del registro afectado
  replicado_neon  BIT           DEFAULT 0,
  replicado_mongo BIT           DEFAULT 0,
  error_neon      NVARCHAR(500),
  error_mongo     NVARCHAR(500),
  created_at      DATETIME2     DEFAULT GETDATE(),
  replicado_at    DATETIME2
);

GO

-- ============================================================
--  ÍNDICES
-- ============================================================

CREATE INDEX idx_fv_cliente    ON facturas_venta(cliente_id);
CREATE INDEX idx_fv_estado     ON facturas_venta(estado);
CREATE INDEX idx_fv_fecha      ON facturas_venta(fecha_emision);
CREATE INDEX idx_dfv_factura   ON detalle_factura_venta(factura_id);
CREATE INDEX idx_dfv_producto  ON detalle_factura_venta(producto_id);
CREATE INDEX idx_fp_proveedor  ON facturas_proveedor(proveedor_id);
CREATE INDEX idx_dfp_factura   ON detalle_factura_proveedor(factura_id);
CREATE INDEX idx_rep_pendiente ON replicacion_log(replicado_neon, replicado_mongo);

GO

-- ============================================================
--  TRIGGERS DE GEOREPLICACIÓN
--  Capturan INSERT / UPDATE / DELETE y los registran en el log
-- ============================================================

CREATE TRIGGER trg_rep_productos
ON productos AFTER INSERT, UPDATE, DELETE AS
BEGIN
  SET NOCOUNT ON;
  INSERT INTO replicacion_log (tabla, operacion, registro_id, payload)
  SELECT 'productos', 'INSERT', CAST(id AS NVARCHAR(100)),
    (SELECT * FROM inserted i WHERE i.id = inserted.id FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
  FROM inserted;

  INSERT INTO replicacion_log (tabla, operacion, registro_id, payload)
  SELECT 'productos', 'DELETE', CAST(id AS NVARCHAR(100)), NULL
  FROM deleted;
END;
GO

CREATE TRIGGER trg_rep_facturas_venta
ON facturas_venta AFTER INSERT, UPDATE, DELETE AS
BEGIN
  SET NOCOUNT ON;
  INSERT INTO replicacion_log (tabla, operacion, registro_id, payload)
  SELECT 'facturas_venta', 'INSERT', CAST(id AS NVARCHAR(100)),
    (SELECT * FROM inserted i WHERE i.id = inserted.id FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
  FROM inserted;

  INSERT INTO replicacion_log (tabla, operacion, registro_id, payload)
  SELECT 'facturas_venta', 'DELETE', CAST(id AS NVARCHAR(100)), NULL
  FROM deleted;
END;
GO

CREATE TRIGGER trg_rep_clientes
ON clientes AFTER INSERT, UPDATE, DELETE AS
BEGIN
  SET NOCOUNT ON;
  INSERT INTO replicacion_log (tabla, operacion, registro_id, payload)
  SELECT 'clientes', 'INSERT', CAST(id AS NVARCHAR(100)),
    (SELECT * FROM inserted i WHERE i.id = inserted.id FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
  FROM inserted;

  INSERT INTO replicacion_log (tabla, operacion, registro_id, payload)
  SELECT 'clientes', 'DELETE', CAST(id AS NVARCHAR(100)), NULL
  FROM deleted;
END;
GO

-- ============================================================
--  DATOS DE PRUEBA
-- ============================================================

DECLARE @c1  UNIQUEIDENTIFIER = '11111111-1111-1111-1111-000000000001';
DECLARE @c2  UNIQUEIDENTIFIER = '11111111-1111-1111-1111-000000000002';
DECLARE @c3  UNIQUEIDENTIFIER = '11111111-1111-1111-1111-000000000003';
DECLARE @c4  UNIQUEIDENTIFIER = '11111111-1111-1111-1111-000000000004';
DECLARE @c5  UNIQUEIDENTIFIER = '11111111-1111-1111-1111-000000000005';

DECLARE @pv1 UNIQUEIDENTIFIER = '22222222-2222-2222-2222-000000000001';
DECLARE @pv2 UNIQUEIDENTIFIER = '22222222-2222-2222-2222-000000000002';
DECLARE @pv3 UNIQUEIDENTIFIER = '22222222-2222-2222-2222-000000000003';

DECLARE @pr1 UNIQUEIDENTIFIER = '33333333-3333-3333-3333-000000000001';
DECLARE @pr2 UNIQUEIDENTIFIER = '33333333-3333-3333-3333-000000000002';
DECLARE @pr3 UNIQUEIDENTIFIER = '33333333-3333-3333-3333-000000000003';
DECLARE @pr4 UNIQUEIDENTIFIER = '33333333-3333-3333-3333-000000000004';
DECLARE @pr5 UNIQUEIDENTIFIER = '33333333-3333-3333-3333-000000000005';
DECLARE @pr6 UNIQUEIDENTIFIER = '33333333-3333-3333-3333-000000000006';
DECLARE @pr7 UNIQUEIDENTIFIER = '33333333-3333-3333-3333-000000000007';

DECLARE @u1  UNIQUEIDENTIFIER = '44444444-4444-4444-4444-000000000001';
DECLARE @u2  UNIQUEIDENTIFIER = '44444444-4444-4444-4444-000000000002';
DECLARE @u3  UNIQUEIDENTIFIER = '44444444-4444-4444-4444-000000000003';

DECLARE @fv1 UNIQUEIDENTIFIER = '55555555-5555-5555-5555-000000000001';
DECLARE @fv2 UNIQUEIDENTIFIER = '55555555-5555-5555-5555-000000000002';
DECLARE @fv3 UNIQUEIDENTIFIER = '55555555-5555-5555-5555-000000000003';
DECLARE @fv4 UNIQUEIDENTIFIER = '55555555-5555-5555-5555-000000000004';

DECLARE @fp1 UNIQUEIDENTIFIER = '66666666-6666-6666-6666-000000000001';
DECLARE @fp2 UNIQUEIDENTIFIER = '66666666-6666-6666-6666-000000000002';
DECLARE @fp3 UNIQUEIDENTIFIER = '66666666-6666-6666-6666-000000000003';

-- Roles
INSERT INTO roles (nombre, descripcion) VALUES
  ('admin',    'Acceso total al sistema'),
  ('ventas',   'Módulo de ventas y facturas'),
  ('gerencia', 'Reportes y dashboards de gerencia');

-- Clientes
INSERT INTO clientes (id, nombre, nit, direccion, telefono, correo, limite_credito, dias_credito) VALUES
  (@c1, 'Distribuidora El Cisne',  '1234567-8', 'Zona 1, Ciudad de Guatemala',  '2222-1111', 'cisne@distribuidora.gt',   50000.00, 30),
  (@c2, 'Restaurante Los Arcos',   '8765432-1', 'Zona 10, Ciudad de Guatemala', '2333-4444', 'losarcos@restaurante.gt',  20000.00, 15),
  (@c3, 'Supermercado Familiar',   '5555555-5', 'Mixco, Guatemala',             '4455-6677', 'compras@superfamiliar.gt', 80000.00, 30),
  (@c4, 'Carnicería Don Pedro',    '9876543-2', 'Villa Nueva, Guatemala',       '5544-3322', 'donpedro@carniceria.gt',   15000.00, 30),
  (@c5, 'Pollos y Más S.A.',       '1111111-0', 'Zona 7, Ciudad de Guatemala',  '3311-2200', 'ventas@pollosymas.gt',     35000.00, 45);

-- Proveedores
INSERT INTO proveedores (id, nombre, nit, direccion, telefono, correo) VALUES
  (@pv1, 'Avícola Nacional S.A.',     '7890123-4', 'Km 35 Carr. al Atlántico, Guatemala', '2444-5555', 'ventas@avicola.gt'),
  (@pv2, 'Granja El Paraíso',         '3456789-0', 'Chiquimula, Guatemala',               '7890-1234', 'pedidos@granjaparaiso.gt'),
  (@pv3, 'Importaciones Cárnicas GT', '6789012-3', 'Zona 12, Ciudad de Guatemala',        '5678-9012', 'info@carnicasgt.com');

-- Productos
INSERT INTO productos (id, codigo, nombre, descripcion, tipo, unidad_medida, precio_venta, stock_actual, stock_minimo) VALUES
  (@pr1, 'CAR-001', 'Pollo entero',           'Pollo entero limpio sin vísceras',      'carnico',  'kg',      18.50, 500.000, 100.000),
  (@pr2, 'CAR-002', 'Pechuga sin hueso',      'Pechuga de pollo deshuesada',           'carnico',  'kg',      35.00, 200.000,  50.000),
  (@pr3, 'CAR-003', 'Muslos y piernas',       'Muslos y piernas de pollo frescos',     'carnico',  'kg',      22.00, 300.000,  80.000),
  (@pr4, 'CAR-004', 'Alas de pollo',          'Alas de pollo frescas',                'carnico',  'kg',      20.00, 150.000,  40.000),
  (@pr5, 'CAR-005', 'Menudos de pollo',       'Mollejas, hígados y corazones',         'carnico',  'kg',       8.00, 100.000,  20.000),
  (@pr6, 'EMP-001', 'Pollo marinado empacado','Pollo entero marinado al vacío 1.5kg',  'empacado', 'unidad',  45.00,  80.000,  20.000),
  (@pr7, 'EMP-002', 'Nuggets de pollo 1kg',  'Nuggets de pollo empacados 1kg',        'empacado', 'unidad',  38.00, 120.000,  30.000);

-- Usuarios (password_hash = bcrypt de "Pollo2025!")
INSERT INTO usuarios (id, nombre, apellido, correo, password_hash, rol_id) VALUES
  (@u1, 'Juan',   'Pérez',   'admin@pollotampiqueno.gt',    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TiGmmXfqur0.C.NN.JnMFKq9hHJm', 1),
  (@u2, 'María',  'López',   'ventas@pollotampiqueno.gt',   '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TiGmmXfqur0.C.NN.JnMFKq9hHJm', 2),
  (@u3, 'Carlos', 'Ramírez', 'gerencia@pollotampiqueno.gt', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TiGmmXfqur0.C.NN.JnMFKq9hHJm', 3);

-- Facturas de venta
INSERT INTO facturas_venta
  (id, numero_factura, tipo_pago, cliente_id, usuario_id, fecha_emision, subtotal, impuesto_5pct, total, estado)
VALUES
  (@fv1, 'FV-2025-001', 'contado', @c1, @u2, '2025-01-10', 2225.00, 111.25, 2336.25, 'pagada'   ),
  (@fv2, 'FV-2025-002', 'credito', @c2, @u2, '2025-01-15', 1000.00,  50.00, 1050.00, 'pendiente'),
  (@fv3, 'FV-2025-003', 'credito', @c3, @u2, '2025-02-03', 3310.00, 165.50, 3475.50, 'pendiente'),
  (@fv4, 'FV-2025-004', 'contado', @c5, @u2, '2025-02-20',  760.00,  38.00,  798.00, 'pagada'   );

-- Detalle FV-001: Distribuidora El Cisne
INSERT INTO detalle_factura_venta (factura_id, producto_id, cantidad, precio_unitario, precio_costo, margen, subtotal_linea) VALUES
  (@fv1, @pr1, 50.000, 18.50, 15.73, 2.77,  925.00),
  (@fv1, @pr2, 20.000, 35.00, 29.75, 5.25,  700.00),
  (@fv1, @pr4, 30.000, 20.00, 17.00, 3.00,  600.00);

-- Detalle FV-002: Restaurante Los Arcos
INSERT INTO detalle_factura_venta (factura_id, producto_id, cantidad, precio_unitario, precio_costo, margen, subtotal_linea) VALUES
  (@fv2, @pr3, 40.000, 22.00, 18.70, 3.30, 880.00),
  (@fv2, @pr5, 15.000,  8.00,  6.80, 1.20, 120.00);

-- Detalle FV-003: Supermercado Familiar
INSERT INTO detalle_factura_venta (factura_id, producto_id, cantidad, precio_unitario, precio_costo, margen, subtotal_linea) VALUES
  (@fv3, @pr1, 100.000, 18.50, 15.73, 2.77, 1850.00),
  (@fv3, @pr6,  24.000, 45.00, 38.25, 6.75, 1080.00),
  (@fv3, @pr7,  10.000, 38.00, 32.30, 5.70,  380.00);

-- Detalle FV-004: Pollos y Más
INSERT INTO detalle_factura_venta (factura_id, producto_id, cantidad, precio_unitario, precio_costo, margen, subtotal_linea) VALUES
  (@fv4, @pr2, 20.000, 35.00, 29.75, 5.25, 700.00),
  (@fv4, @pr4,  3.000, 20.00, 17.00, 3.00,  60.00);

-- Facturas de proveedor
INSERT INTO facturas_proveedor
  (id, numero_factura, tipo_pago, proveedor_id, usuario_id, fecha_emision, fecha_vence, subtotal, impuesto, total, estado)
VALUES
  (@fp1, 'AV-0045', 'credito', @pv1, @u1, '2025-01-05', '2025-02-05', 8800.00, 0.00, 8800.00, 'pendiente'),
  (@fp2, 'GP-0120', 'contado', @pv2, @u1, '2025-01-18', NULL,         2500.00, 0.00, 2500.00, 'pagada'   ),
  (@fp3, 'IC-0033', 'credito', @pv3, @u1, '2025-02-10', '2025-03-10', 4200.00, 0.00, 4200.00, 'pendiente');

-- Detalle FP-001: Avícola Nacional
INSERT INTO detalle_factura_proveedor (factura_id, producto_id, descripcion, cantidad, precio_unitario, subtotal_linea) VALUES
  (@fp1, @pr1, 'Pollo entero fresco', 500.000, 12.00, 6000.00),
  (@fp1, @pr3, 'Muslos y piernas',    200.000, 14.00, 2800.00);

-- Detalle FP-002: Granja El Paraíso
INSERT INTO detalle_factura_proveedor (factura_id, producto_id, descripcion, cantidad, precio_unitario, subtotal_linea) VALUES
  (@fp2, @pr2, 'Pechuga deshuesada', 100.000, 25.00, 2500.00);

-- Detalle FP-003: Importaciones Cárnicas GT
INSERT INTO detalle_factura_proveedor (factura_id, producto_id, descripcion, cantidad, precio_unitario, subtotal_linea) VALUES
  (@fp3, @pr6, 'Pollo marinado empacado 1.5kg',  60.000, 32.00, 1920.00),
  (@fp3, @pr7, 'Nuggets de pollo 1kg',            60.000, 23.00, 1380.00);

GO

-- ============================================================
--  VERIFICACIÓN
-- ============================================================
SELECT 'roles'                     AS tabla, COUNT(*) AS registros FROM roles
UNION ALL SELECT 'clientes',                         COUNT(*) FROM clientes
UNION ALL SELECT 'proveedores',                      COUNT(*) FROM proveedores
UNION ALL SELECT 'productos',                        COUNT(*) FROM productos
UNION ALL SELECT 'usuarios',                         COUNT(*) FROM usuarios
UNION ALL SELECT 'facturas_venta',                   COUNT(*) FROM facturas_venta
UNION ALL SELECT 'detalle_factura_venta',             COUNT(*) FROM detalle_factura_venta
UNION ALL SELECT 'facturas_proveedor',               COUNT(*) FROM facturas_proveedor
UNION ALL SELECT 'detalle_factura_proveedor',         COUNT(*) FROM detalle_factura_proveedor
UNION ALL SELECT 'replicacion_log',                  COUNT(*) FROM replicacion_log;
GO
