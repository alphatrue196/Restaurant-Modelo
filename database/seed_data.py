from database.connection import get_db
from database.schema import init_schema
from utils.security import generate_salt, hash_password


def seed_database():
    """Initializes schema and seeds default configuration if not present."""
    from utils.config import is_client_mode
    if is_client_mode():
        return

    with get_db() as conn:
        init_schema(conn)
        cursor = conn.cursor()

        # 1. Roles
        cursor.execute("SELECT COUNT(*) FROM roles")
        if cursor.fetchone()[0] == 0:
            roles = [
                ("Administrador", "Acceso total al sistema, configuración, usuarios y reportes"),
                ("Cajero", "Gestión de cobros, emisión de comprobantes, arqueo de caja"),
                ("Mesero", "Toma de pedidos en mesas, envío de comandas a cocina"),
                ("Cocinero", "Visualización de comandas pendientes y cambio de estados en cocina"),
            ]
            cursor.executemany("INSERT INTO roles (nombre, descripcion) VALUES (?, ?)", roles)

        # 2. Usuarios por Defecto
        cursor.execute("SELECT COUNT(*) FROM usuarios")
        if cursor.fetchone()[0] == 0:
            cursor.execute("SELECT id, nombre FROM roles")
            role_map = {row["nombre"]: row["id"] for row in cursor.fetchall()}

            users = [
                ("admin", "Administrador General", "admin123", role_map["Administrador"]),
                ("cajero", "Renato Cajero", "caja123", role_map["Cajero"]),
                ("mesero", "Carlos Mesero", "mozo123", role_map["Mesero"]),
                ("cocina", "Maestro Brasa Cocina", "cocina123", role_map["Cocinero"]),
            ]
            for u, full_name, pwd, rol_id in users:
                salt = generate_salt()
                pwd_hash = hash_password(pwd, salt)
                cursor.execute(
                    """
                    INSERT INTO usuarios (username, nombre_completo, password_hash, salt, rol_id, activo)
                    VALUES (?, ?, ?, ?, ?, 1)
                    """,
                    (u, full_name, pwd_hash, salt, rol_id),
                )

        # 3. Mesas
        cursor.execute("SELECT COUNT(*) FROM mesas")
        if cursor.fetchone()[0] == 0:
            mesas = [
                ("Mesa 01", 4, "Salón Principal"),
                ("Mesa 02", 4, "Salón Principal"),
                ("Mesa 03", 4, "Salón Principal"),
                ("Mesa 04", 4, "Salón Principal"),
                ("Mesa 05", 6, "Salón Principal"),
                ("Mesa 06", 6, "Salón Principal"),
                ("Terraza 01", 4, "Terraza"),
                ("Terraza 02", 4, "Terraza"),
                ("Terraza 03", 4, "Terraza"),
                ("Barra 01", 2, "Barra"),
                ("Barra 02", 2, "Barra"),
                ("Mesa VIP", 8, "Salón VIP"),
            ]
            cursor.executemany(
                "INSERT INTO mesas (numero, capacidad, ubicacion, estado) VALUES (?, ?, ?, 'LIBRE')",
                mesas,
            )

        # 4. Categorías
        cursor.execute("SELECT COUNT(*) FROM categorias")
        if cursor.fetchone()[0] == 0:
            categorias = [
                ("Pollos a la Brasa", "restaurant"),
                ("Parrillas y Combos", "outdoor_grill"),
                ("Guarniciones y Piques", "lunch_dining"),
                ("Bebidas y Refrescos", "local_bar"),
                ("Postres", "cake"),
            ]
            cursor.executemany("INSERT INTO categorias (nombre, icono) VALUES (?, ?)", categorias)

        # 5. Productos de la Carta
        cursor.execute("SELECT COUNT(*) FROM productos")
        if cursor.fetchone()[0] == 0:
            cursor.execute("SELECT id, nombre FROM categorias")
            cat_map = {row["nombre"]: row["id"] for row in cursor.fetchall()}

            productos = [
                # Pollos a la Brasa
                (cat_map["Pollos a la Brasa"], "1/4 Pollo a la Brasa", "Con crujientes papas fritas y ensalada clásica criolla", 22.00),
                (cat_map["Pollos a la Brasa"], "1/2 Pollo a la Brasa", "Con papas fritas familiares, ensalada clásica y cremas", 42.00),
                (cat_map["Pollos a la Brasa"], "1 Pollo a la Brasa Entero", "1 Pollo dorado al carbón + papas crocantes + ensalada grande", 78.00),
                (cat_map["Pollos a la Brasa"], "Mostrito Clásico Criollo", "1/4 Pollo brasa con arroz chaufa ahumado y papas fritas", 26.00),
                (cat_map["Pollos a la Brasa"], "Mostro Broaster", "Pieza crujiente broaster con arroz chaufa y papas", 24.00),

                # Parrillas y Combos
                (cat_map["Parrillas y Combos"], "Combo Mega Brasero", "1 Pollo brasa + papas + ensalada + chicha 1.5L + 6 tequeños", 95.00),
                (cat_map["Parrillas y Combos"], "Parrilla Mixta El Brasero", "Anticuchos de corazón, chuleta tierna, chorizo parrillero y pechuga", 65.00),
                (cat_map["Parrillas y Combos"], "Anticuchos de Corazón (2 Palos)", "Con papas doradas, choclo tierno y ají carretillero", 28.00),

                # Guarniciones y Piques
                (cat_map["Guarniciones y Piques"], "Porción de Papas Nativas Fritas", "Papas amarillas crocantes con orégano y sal marina", 12.00),
                (cat_map["Guarniciones y Piques"], "Tequeños Brasa (8 Und)", "Rellenos de pollo a la brasa con salsa guacamole", 18.00),
                (cat_map["Guarniciones y Piques"], "Porción de Arroz Chaufa Especial", "Salteado al wok con cebollita china, huevo y sésamo", 16.00),
                (cat_map["Guarniciones y Piques"], "Ensalada Rústica Parrillera", "Lechuga, palta, tomate, espinaca y vinagreta de la casa", 12.00),

                # Bebidas y Refrescos
                (cat_map["Bebidas y Refrescos"], "Jarra de Chicha Morada (1.5L)", "Elaborada con maíz morado, piña, manzana y especias", 18.00),
                (cat_map["Bebidas y Refrescos"], "Jarra de Maracuyá Fruta (1.5L)", "Puro néctar refrescante de maracuyá natural", 16.00),
                (cat_map["Bebidas y Refrescos"], "Inka Kola 1.5 Litros", "Gaseosa helada en botella no retornable", 12.00),
                (cat_map["Bebidas y Refrescos"], "Coca Cola 1.5 Litros", "Gaseosa helada en botella no retornable", 12.00),
                (cat_map["Bebidas y Refrescos"], "Cerveza Cusqueña Trigo 620ml", "Cerveza premium servida bien helada", 14.00),
                (cat_map["Bebidas y Refrescos"], "Agua Mineral San Mateo 500ml", "Sin gas con limón opcional", 5.00),

                # Postres
                (cat_map["Postres"], "Torta de Chocolate Húmeda", "Con fudge artesanal de chocolate belga", 12.00),
                (cat_map["Postres"], "Suspiro a la Limeña Tradicional", "Manjar blanco cremoso coronado con merengue al oporto", 10.00),
                (cat_map["Postres"], "Crema Volteada Casera", "Suave y bañada en caramelo dorado", 9.00),
            ]
            cursor.executemany(
                """
                INSERT INTO productos (categoria_id, nombre, descripcion, precio, disponible)
                VALUES (?, ?, ?, ?, 1)
                """,
                productos,
            )

        # 6. Sembrar un pedido de demostración activo para que la pantalla de cocina y caja tengan actividad inmediata
        cursor.execute("SELECT COUNT(*) FROM pedidos")
        if cursor.fetchone()[0] == 0:
            cursor.execute("SELECT id FROM usuarios WHERE username = 'mesero'")
            mesero_row = cursor.fetchone()
            mesero_id = mesero_row["id"] if mesero_row else 1

            cursor.execute("SELECT id FROM mesas WHERE numero = 'Mesa 02'")
            mesa_row = cursor.fetchone()
            if mesa_row:
                mesa_id = mesa_row["id"]
                # Insert order
                cursor.execute(
                    """
                    INSERT INTO pedidos (codigo, mesa_id, usuario_id, estado_pedido, estado_cocina, notas, subtotal, igv, total)
                    VALUES ('PED-DEMO-001', ?, ?, 'EN_PROCESO', 'PENDIENTE', 'Papas bien doradas y cremas aparte', 94.07, 16.93, 111.00)
                    """,
                    (mesa_id, mesero_id),
                )
                pedido_id = cursor.lastrowid

                # Update table to OCUPADA
                cursor.execute("UPDATE mesas SET estado = 'OCUPADA' WHERE id = ?", (mesa_id,))

                # Insert items: 1 Pollo a la brasa + 1 Jarra Chicha + 1 Tequeños
                cursor.execute("SELECT id, precio FROM productos WHERE nombre = '1 Pollo a la Brasa Entero'")
                p1 = cursor.fetchone()
                cursor.execute("SELECT id, precio FROM productos WHERE nombre = 'Jarra de Chicha Morada (1.5L)'")
                p2 = cursor.fetchone()
                cursor.execute("SELECT id, precio FROM productos WHERE nombre = 'Tequeños Brasa (8 Und)'")
                p3 = cursor.fetchone()

                items = [
                    (pedido_id, p1["id"], 1, p1["precio"], p1["precio"], "Pechuga bien jugosa, papas crocantes"),
                    (pedido_id, p2["id"], 1, p2["precio"], p2["precio"], "Con hielos en vaso"),
                    (pedido_id, p3["id"], 1, p3["precio"], p3["precio"], "Guacamole extra"),
                ]
                cursor.executemany(
                    """
                    INSERT INTO detalle_pedidos (pedido_id, producto_id, cantidad, precio_unitario, subtotal, notas_item)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    items,
                )
