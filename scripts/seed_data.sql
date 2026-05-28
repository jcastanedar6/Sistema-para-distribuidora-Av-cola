-- ============================================================
--  Pollo al Mayoreo Tampiqueño — Seed Data
--  IMPORTANTE: No insertar GO en el medio — las variables
--  UNIQUEIDENTIFIER mueren con cada GO en SQL Server.
-- ============================================================

-- ── Declarar IDs de clientes ─────────────────────────────────
DECLARE @c1  UNIQUEIDENTIFIER = NEWID(),
        @c2  UNIQUEIDENTIFIER = NEWID(),
        @c3  UNIQUEIDENTIFIER = NEWID(),
        @c4  UNIQUEIDENTIFIER = NEWID(),
        @c5  UNIQUEIDENTIFIER = NEWID();

-- ── Declarar IDs de proveedores ──────────────────────────────
DECLARE @pv1 UNIQUEIDENTIFIER = NEWID(),
        @pv2 UNIQUEIDENTIFIER = NEWID(),
        @pv3 UNIQUEIDENTIFIER = NEWID();

-- ── Declarar IDs de productos ────────────────────────────────
DECLARE @pr1 UNIQUEIDENTIFIER = NEWID(),
        @pr2 UNIQUEIDENTIFIER = NEWID(),
        @pr3 UNIQUEIDENTIFIER = NEWID(),
        @pr4 UNIQUEIDENTIFIER = NEWID(),
        @pr5 UNIQUEIDENTIFIER = NEWID(),
        @pr6 UNIQUEIDENTIFIER = NEWID(),
        @pr7 UNIQUEIDENTIFIER = NEWID();

-- ── Declarar IDs de usuarios ─────────────────────────────────
DECLARE @u1  UNIQUEIDENTIFIER = NEWID(),
        @u2  UNIQUEIDENTIFIER = NEWID(),
        @u3  UNIQUEIDENTIFIER = NEWID();

-- ── Declarar IDs de facturas de venta ────────────────────────
DECLARE @fv1 UNIQUEIDENTIFIER = NEWID(),
        @fv2 UNIQUEIDENTIFIER = NEWID(),
        @fv3 UNIQUEIDENTIFIER = NEWID(),
        @fv4 UNIQUEIDENTIFIER = NEWID();

-- ── Declarar IDs de facturas de proveedor ────────────────────
DECLARE @fp1 UNIQUEIDENTIFIER = NEWID(),
        @fp2 UNIQUEIDENTIFIER = NEWID(),
        @fp3 UNIQUEIDENTIFIER = NEWID();


-- ============================================================
--  CLIENTES
-- ============================================================
INSERT INTO clientes (id, nombre, nit, direccion, telefono, correo, limite_credito, dias_credito) VALUES
  (@c1, 'Distribuidora El Cisne',  '1234567-8', 'Zona 1, Ciudad de Guatemala',  '2222-1111', 'cisne@distribuidora.gt',   50000.00, 30),
  (@c2, 'Restaurante Los Arcos',   '8765432-1', 'Zona 10, Ciudad de Guatemala', '2333-4444', 'losarcos@restaurante.gt',  20000.00, 15),
  (@c3, 'Supermercado Familiar',   '5555555-5', 'Mixco, Guatemala',             '4455-6677', 'compras@superfamiliar.gt', 80000.00, 30),
  (@c4, 'Carnicería Don Pedro',    '9876543-2', 'Villa Nueva, Guatemala',       '5544-3322', 'donpedro@carniceria.gt',   15000.00, 30),
  (@c5, 'Pollos y Más S.A.',       '1111111-0', 'Zona 7, Ciudad de Guatemala',  '3311-2200', 'ventas@pollosymas.gt',     35000.00, 45);


-- ============================================================
--  PROVEEDORES
-- ============================================================
INSERT INTO proveedores (id, nombre, nit, direccion, telefono, correo) VALUES
  (@pv1, 'Avícola Nacional S.A.',     '7890123-4', 'Km 35 Carr. al Atlántico, Guatemala', '2444-5555', 'ventas@avicola.gt'),
  (@pv2, 'Granja El Paraíso',         '3456789-0', 'Chiquimula, Guatemala',               '7890-1234', 'pedidos@granjaparaiso.gt'),
  (@pv3, 'Importaciones Cárnicas GT', '6789012-3', 'Zona 12, Ciudad de Guatemala',        '5678-9012', 'info@carnicasgt.com');


-- ============================================================
--  PRODUCTOS
-- ============================================================
INSERT INTO productos (id, codigo, nombre, descripcion, tipo, unidad_medida, precio_venta, stock_actual, stock_minimo) VALUES
  (@pr1, 'CAR-001', 'Pollo entero',            'Pollo entero limpio sin vísceras',     'carnico',  'kg',     18.50, 500.000, 100.000),
  (@pr2, 'CAR-002', 'Pechuga sin hueso',       'Pechuga de pollo deshuesada',          'carnico',  'kg',     35.00, 200.000,  50.000),
  (@pr3, 'CAR-003', 'Muslos y piernas',        'Muslos y piernas de pollo frescos',    'carnico',  'kg',     22.00, 300.000,  80.000),
  (@pr4, 'CAR-004', 'Alas de pollo',           'Alas de pollo frescas',               'carnico',  'kg',     20.00, 150.000,  40.000),
  (@pr5, 'CAR-005', 'Menudos de pollo',        'Mollejas, hígados y corazones',        'carnico',  'kg',      8.00, 100.000,  20.000),
  (@pr6, 'EMP-001', 'Pollo marinado empacado', 'Pollo entero marinado al vacío 1.5kg', 'empacado', 'unidad', 45.00,  80.000,  20.000),
  (@pr7, 'EMP-002', 'Nuggets de pollo 1kg',   'Nuggets de pollo empacados 1kg',       'empacado', 'unidad', 38.00, 120.000,  30.000);


-- ============================================================
--  USUARIOS  (password_hash = bcrypt de "Pollo2025!")
-- ============================================================
INSERT INTO usuarios (id, nombre, apellido, correo, password_hash, rol_id) VALUES
  (@u1, 'Juan',   'Pérez',   'admin@pollotampiqueno.gt',    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TiGmmXfqur0.C.NN.JnMFKq9hHJm', 1),
  (@u2, 'María',  'López',   'ventas@pollotampiqueno.gt',   '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TiGmmXfqur0.C.NN.JnMFKq9hHJm', 2),
  (@u3, 'Carlos', 'Ramírez', 'gerencia@pollotampiqueno.gt', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TiGmmXfqur0.C.NN.JnMFKq9hHJm', 3);


-- ============================================================
--  FACTURAS DE VENTA
--  NOTA: la columna se llama created_by, NO usuario_id
-- ============================================================
INSERT INTO facturas_venta
  (id, numero_factura, tipo_pago, cliente_id, created_by, fecha_emision, subtotal, impuesto_5pct, total, estado)
VALUES
  (@fv1, 'FV-2025-001', 'contado', @c1, @u2, '2025-01-10', 2225.00, 111.25, 2336.25, 'pagada'   ),
  (@fv2, 'FV-2025-002', 'credito', @c2, @u2, '2025-01-15', 1000.00,  50.00, 1050.00, 'pendiente'),
  (@fv3, 'FV-2025-003', 'credito', @c3, @u2, '2025-02-03', 3310.00, 165.50, 3475.50, 'pendiente'),
  (@fv4, 'FV-2025-004', 'contado', @c5, @u2, '2025-02-20',  760.00,  38.00,  798.00, 'pagada'   );


-- ── Detalle FV-001: Distribuidora El Cisne ───────────────────
INSERT INTO detalle_factura_venta (factura_id, producto_id, cantidad, precio_unitario, precio_costo, margen, subtotal_linea) VALUES
  (@fv1, @pr1, 50.000, 18.50, 15.73, 2.77,  925.00),
  (@fv1, @pr2, 20.000, 35.00, 29.75, 5.25,  700.00),
  (@fv1, @pr4, 30.000, 20.00, 17.00, 3.00,  600.00);

-- ── Detalle FV-002: Restaurante Los Arcos ────────────────────
INSERT INTO detalle_factura_venta (factura_id, producto_id, cantidad, precio_unitario, precio_costo, margen, subtotal_linea) VALUES
  (@fv2, @pr3, 40.000, 22.00, 18.70, 3.30, 880.00),
  (@fv2, @pr5, 15.000,  8.00,  6.80, 1.20, 120.00);

-- ── Detalle FV-003: Supermercado Familiar ────────────────────
INSERT INTO detalle_factura_venta (factura_id, producto_id, cantidad, precio_unitario, precio_costo, margen, subtotal_linea) VALUES
  (@fv3, @pr1, 100.000, 18.50, 15.73, 2.77, 1850.00),
  (@fv3, @pr6,  24.000, 45.00, 38.25, 6.75, 1080.00),
  (@fv3, @pr7,  10.000, 38.00, 32.30, 5.70,  380.00);

-- ── Detalle FV-004: Pollos y Más ─────────────────────────────
INSERT INTO detalle_factura_venta (factura_id, producto_id, cantidad, precio_unitario, precio_costo, margen, subtotal_linea) VALUES
  (@fv4, @pr2, 20.000, 35.00, 29.75, 5.25, 700.00),
  (@fv4, @pr4,  3.000, 20.00, 17.00, 3.00,  60.00);


-- ============================================================
--  FACTURAS DE PROVEEDOR
--  NOTA: la columna se llama created_by, NO usuario_id
-- ============================================================
INSERT INTO facturas_proveedor
  (id, numero_factura, tipo_pago, proveedor_id, created_by, fecha_emision, fecha_vence, subtotal, impuesto, total, estado)
VALUES
  (@fp1, 'AV-0045', 'credito', @pv1, @u1, '2025-01-05', '2025-02-05', 8800.00, 0.00, 8800.00, 'pendiente'),
  (@fp2, 'GP-0120', 'contado', @pv2, @u1, '2025-01-18', NULL,         2500.00, 0.00, 2500.00, 'pagada'   ),
  (@fp3, 'IC-0033', 'credito', @pv3, @u1, '2025-02-10', '2025-03-10', 4200.00, 0.00, 4200.00, 'pendiente');


-- ── Detalle FP-001: Avícola Nacional ─────────────────────────
INSERT INTO detalle_factura_proveedor (factura_id, producto_id, descripcion, cantidad, precio_unitario, subtotal_linea) VALUES
  (@fp1, @pr1, 'Pollo entero fresco', 500.000, 12.00, 6000.00),
  (@fp1, @pr3, 'Muslos y piernas',    200.000, 14.00, 2800.00);

-- ── Detalle FP-002: Granja El Paraíso ────────────────────────
INSERT INTO detalle_factura_proveedor (factura_id, producto_id, descripcion, cantidad, precio_unitario, subtotal_linea) VALUES
  (@fp2, @pr2, 'Pechuga deshuesada', 100.000, 25.00, 2500.00);

-- ── Detalle FP-003: Importaciones Cárnicas GT ────────────────
INSERT INTO detalle_factura_proveedor (factura_id, producto_id, descripcion, cantidad, precio_unitario, subtotal_linea) VALUES
  (@fp3, @pr6, 'Pollo marinado empacado 1.5kg', 60.000, 32.00, 1920.00),
  (@fp3, @pr7, 'Nuggets de pollo 1kg',          60.000, 23.00, 1380.00);

GO

-- ============================================================
--  VERIFICACIÓN
-- ============================================================
SELECT 'clientes'                    AS tabla, COUNT(*) AS registros FROM clientes
UNION ALL SELECT 'proveedores',                          COUNT(*) FROM proveedores
UNION ALL SELECT 'productos',                            COUNT(*) FROM productos
UNION ALL SELECT 'usuarios',                             COUNT(*) FROM usuarios
UNION ALL SELECT 'facturas_venta',                       COUNT(*) FROM facturas_venta
UNION ALL SELECT 'detalle_factura_venta',                COUNT(*) FROM detalle_factura_venta
UNION ALL SELECT 'facturas_proveedor',                   COUNT(*) FROM facturas_proveedor
UNION ALL SELECT 'detalle_factura_proveedor',            COUNT(*) FROM detalle_factura_proveedor;
GO
