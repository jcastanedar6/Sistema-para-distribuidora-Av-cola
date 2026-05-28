-- ============================================================
--  MIGRACIÓN 001 — Tabla pagos_factura
--  Neon PostgreSQL
--  Pegar en el SQL Editor del dashboard de Neon
-- ============================================================

CREATE TABLE IF NOT EXISTS pagos_factura (
    id               UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    factura_id       UUID          NOT NULL REFERENCES facturas_venta(id),
    monto            NUMERIC(12,2) NOT NULL,
    numero_documento VARCHAR(100),
    notas            VARCHAR(500),
    usuario_id       UUID,
    created_at       TIMESTAMPTZ   DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_pagos_factura_factura_id ON pagos_factura(factura_id);
