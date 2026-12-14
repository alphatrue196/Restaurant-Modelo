SCHEMA_SQL = """
-- Tabla de Roles
CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT UNIQUE NOT NULL,
    descripcion TEXT
);

-- Tabla de Usuarios
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    nombre_completo TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    rol_id INTEGER NOT NULL REFERENCES roles(id) ON UPDATE CASCADE,
    activo INTEGER DEFAULT 1,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Mesas
CREATE TABLE IF NOT EXISTS mesas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero TEXT UNIQUE NOT NULL,
    capacidad INTEGER DEFAULT 4,
    ubicacion TEXT DEFAULT 'Salón Principal',
    estado TEXT DEFAULT 'LIBRE' CHECK(estado IN ('LIBRE', 'OCUPADA', 'CUENTA_PEDIDA', 'RESERVADA'))
);

-- Tabla de Categorías de Productos
CREATE TABLE IF NOT EXISTS categorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT UNIQUE NOT NULL,
    icono TEXT DEFAULT 'fastfood'
);

-- Tabla de Productos / Carta
CREATE TABLE IF NOT EXISTS productos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    categoria_id INTEGER NOT NULL REFERENCES categorias(id) ON UPDATE CASCADE,
    nombre TEXT NOT NULL,
    descripcion TEXT,
    precio REAL NOT NULL CHECK(precio >= 0),
    disponible INTEGER DEFAULT 1
);

-- Tabla de Pedidos (Comandas)
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT UNIQUE NOT NULL,
    mesa_id INTEGER REFERENCES mesas(id) ON UPDATE CASCADE,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON UPDATE CASCADE,
    estado_pedido TEXT DEFAULT 'EN_PROCESO' CHECK(estado_pedido IN ('EN_PROCESO', 'PAGADO', 'CANCELADO')),
    estado_cocina TEXT DEFAULT 'PENDIENTE' CHECK(estado_cocina IN ('PENDIENTE', 'EN_PREPARACION', 'LISTO', 'ENTREGADO')),
    notas TEXT,
    subtotal REAL DEFAULT 0.0,
    igv REAL DEFAULT 0.0,
    total REAL DEFAULT 0.0,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Detalle de Pedidos (Platos / Ítems)
CREATE TABLE IF NOT EXISTS detalle_pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    producto_id INTEGER NOT NULL REFERENCES productos(id) ON UPDATE CASCADE,
    cantidad INTEGER NOT NULL CHECK(cantidad > 0),
    precio_unitario REAL NOT NULL CHECK(precio_unitario >= 0),
    subtotal REAL NOT NULL CHECK(subtotal >= 0),
    notas_item TEXT
);

-- Tabla de Pagos y Comprobantes de Venta
CREATE TABLE IF NOT EXISTS pagos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER NOT NULL REFERENCES pedidos(id) ON UPDATE CASCADE,
    numero_comprobante TEXT UNIQUE NOT NULL,
    tipo_comprobante TEXT NOT NULL CHECK(tipo_comprobante IN ('TICKET', 'BOLETA', 'FACTURA')),
    metodo_pago TEXT NOT NULL CHECK(metodo_pago IN ('EFECTIVO', 'TARJETA', 'YAPE', 'PLIN', 'TRANSFERENCIA', 'MIXTO')),
    monto_total REAL NOT NULL,
    monto_recibido REAL DEFAULT 0.0,
    vuelto REAL DEFAULT 0.0,
    cajero_id INTEGER NOT NULL REFERENCES usuarios(id),
    fecha_pago TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Cierres de Caja / Cortes de Turno (Reporte Z)
CREATE TABLE IF NOT EXISTS cierres_caja (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cajero_id INTEGER NOT NULL REFERENCES usuarios(id),
    fecha_cierre TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_transacciones INTEGER DEFAULT 0,
    venta_total REAL NOT NULL,
    total_efectivo REAL NOT NULL,
    total_tarjeta REAL NOT NULL,
    total_yape REAL NOT NULL,
    total_plin REAL NOT NULL,
    total_otros REAL NOT NULL,
    efectivo_esperado REAL NOT NULL,
    efectivo_real REAL NOT NULL,
    diferencia REAL NOT NULL,
    observaciones TEXT
);

-- Índices para optimizar consultas frecuentes
CREATE INDEX IF NOT EXISTS idx_pedidos_mesa ON pedidos(mesa_id);
CREATE INDEX IF NOT EXISTS idx_pedidos_estado ON pedidos(estado_pedido);
CREATE INDEX IF NOT EXISTS idx_pedidos_cocina ON pedidos(estado_cocina);
CREATE INDEX IF NOT EXISTS idx_detalle_pedido ON detalle_pedidos(pedido_id);
CREATE INDEX IF NOT EXISTS idx_pagos_pedido ON pagos(pedido_id);
CREATE INDEX IF NOT EXISTS idx_cierres_cajero ON cierres_caja(cajero_id);
CREATE INDEX IF NOT EXISTS idx_cierres_fecha ON cierres_caja(fecha_cierre);
"""


def init_schema(conn):
    """Executes schema DDL to create tables and indices."""
    conn.executescript(SCHEMA_SQL)
