-- ============================================================
--  MIGRACIÓN 001 — Tabla pagos_factura
--  SQL Server (pollo_mayoreo)
--  Corre este script en el servidor Azure via sqlcmd o DBeaver
-- ============================================================

USE pollo_mayoreo;
GO

IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='pagos_factura' AND xtype='U')
BEGIN
    CREATE TABLE pagos_factura (
        id               uniqueidentifier  PRIMARY KEY DEFAULT NEWID(),
        factura_id       uniqueidentifier  NOT NULL
                         REFERENCES facturas_venta(id),
        monto            decimal(12,2)     NOT NULL,
        numero_documento nvarchar(100),
        notas            nvarchar(500),
        usuario_id       uniqueidentifier,
        created_at       datetime2         DEFAULT GETDATE()
    );
    CREATE INDEX IX_pagos_factura_factura_id ON pagos_factura(factura_id);
    PRINT 'Tabla pagos_factura creada correctamente.';
END
ELSE
    PRINT 'Tabla pagos_factura ya existe — sin cambios.';
GO
