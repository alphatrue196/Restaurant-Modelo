from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from database.connection import get_db
from models.order import KitchenStatus, Order, OrderItem, OrderStatus
from models.product import Category, Product
from models.table import Table, TableStatus
from utils.config import is_client_mode


def _dict_to_order(data: Dict[str, Any]) -> Order:
    """Converts a JSON order dictionary from LAN server into an Order dataclass instance."""
    items = [
        OrderItem(
            id=it.get("id"),
            pedido_id=it.get("pedido_id"),
            producto_id=it["producto_id"],
            nombre_producto=it["nombre_producto"],
            cantidad=it["cantidad"],
            precio_unitario=float(it["precio_unitario"]),
            subtotal=float(it["subtotal"]),
            notas_item=it.get("notas_item"),
        )
        for it in data.get("items", [])
    ]
    return Order(
        id=data["id"],
        codigo=data["codigo"],
        mesa_id=data.get("mesa_id"),
        mesa_numero=data.get("mesa_numero"),
        usuario_id=data["usuario_id"],
        usuario_nombre=data.get("usuario_nombre", ""),
        estado_pedido=OrderStatus(data["estado_pedido"]),
        estado_cocina=KitchenStatus(data["estado_cocina"]),
        notas=data.get("notas", ""),
        subtotal=float(data.get("subtotal", 0.0)),
        igv=float(data.get("igv", 0.0)),
        total=float(data.get("total", 0.0)),
        creado_en=str(data.get("creado_en", "")),
        actualizado_en=str(data.get("actualizado_en", "")),
        items=items,
    )


def get_tables() -> List[Table]:
    """Fetches all tables with their current active order status (grouped by table to prevent duplicates)."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        data = client.get_tables()
        return [
            Table(
                id=r["id"],
                numero=r["numero"],
                capacidad=r.get("capacidad", 4),
                ubicacion=r.get("ubicacion", "Salón Principal"),
                estado=TableStatus(r["estado"]),
                pedido_activo_id=r.get("pedido_activo_id"),
                total_acumulado=float(r.get("total_acumulado") or 0.0),
            )
            for r in data
        ]
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT m.id, m.numero, m.capacidad, m.ubicacion, m.estado,
                   MAX(p.id) as pedido_id,
                   COALESCE(SUM(p.total), 0.0) as pedido_total
            FROM mesas m
            LEFT JOIN pedidos p ON p.mesa_id = m.id AND p.estado_pedido = 'EN_PROCESO'
            GROUP BY m.id, m.numero, m.capacidad, m.ubicacion, m.estado
            ORDER BY m.id ASC
            """
        )
        tables = []
        for r in cursor.fetchall():
            tables.append(
                Table(
                    id=r["id"],
                    numero=r["numero"],
                    capacidad=r["capacidad"],
                    ubicacion=r["ubicacion"],
                    estado=TableStatus(r["estado"]),
                    pedido_activo_id=r["pedido_id"],
                    total_acumulado=float(r["pedido_total"] or 0.0),
                )
            )
        return tables


def get_table_by_id(table_id: int) -> Optional[Table]:
    """Retrieves a single table by ID."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT m.id, m.numero, m.capacidad, m.ubicacion, m.estado,
                   MAX(p.id) as pedido_id,
                   COALESCE(SUM(p.total), 0.0) as pedido_total
            FROM mesas m
            LEFT JOIN pedidos p ON p.mesa_id = m.id AND p.estado_pedido = 'EN_PROCESO'
            WHERE m.id = ?
            GROUP BY m.id, m.numero, m.capacidad, m.ubicacion, m.estado
            """,
            (table_id,),
        )
        r = cursor.fetchone()
        if not r:
            return None
        return Table(
            id=r["id"],
            numero=r["numero"],
            capacidad=r["capacidad"],
            ubicacion=r["ubicacion"],
            estado=TableStatus(r["estado"]),
            pedido_activo_id=r["pedido_id"],
            total_acumulado=float(r["pedido_total"] or 0.0),
        )


def update_table_status(table_id: int, status: TableStatus) -> bool:
    """Updates the status of a specific table."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE mesas SET estado = ? WHERE id = ?", (status.value, table_id))
        return cursor.rowcount > 0


def get_categories() -> List[Category]:
    """Fetches product categories."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        data = client.get_categories()
        return [Category(id=r["id"], nombre=r["nombre"], icono=r.get("icono", "restaurant")) for r in data]

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre, icono FROM categorias ORDER BY id ASC")
        return [Category(id=r["id"], nombre=r["nombre"], icono=r["icono"]) for r in cursor.fetchall()]


def get_products(category_id: Optional[int] = None) -> List[Product]:
    """Fetches menu products, optionally filtered by category."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        data = client.get_products(category_id)
        return [
            Product(
                id=r["id"],
                categoria_id=r["categoria_id"],
                nombre=r["nombre"],
                descripcion=r.get("descripcion", ""),
                precio=float(r["precio"]),
                disponible=bool(r.get("disponible", True)),
                categoria_nombre=r.get("categoria_nombre", ""),
            )
            for r in data
        ]

    with get_db() as conn:
        cursor = conn.cursor()
        query = """
            SELECT p.id, p.categoria_id, p.nombre, p.descripcion, p.precio, p.disponible,
                   c.nombre as categoria_nombre
            FROM productos p
            INNER JOIN categorias c ON p.categoria_id = c.id
            WHERE p.disponible = 1
        """
        params = []
        if category_id:
            query += " AND p.categoria_id = ?"
            params.append(category_id)
        query += " ORDER BY p.categoria_id ASC, p.nombre ASC"

        cursor.execute(query, params)
        return [
            Product(
                id=r["id"],
                categoria_id=r["categoria_id"],
                nombre=r["nombre"],
                descripcion=r["descripcion"],
                precio=float(r["precio"]),
                disponible=bool(r["disponible"]),
                categoria_nombre=r["categoria_nombre"],
            )
            for r in cursor.fetchall()
        ]


def create_order(
    mesa_id: int,
    usuario_id: int,
    cart_items: List[Dict[str, Any]],
    notas: str = "",
) -> Order:
    """
    Creates a new order or appends items to an existing active order for the table.
    Updates table status to OCUPADA.
    """
    if not cart_items:
        raise ValueError("El pedido debe contener al menos un producto.")

    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        data = client.create_order(mesa_id=mesa_id, usuario_id=usuario_id, items=cart_items, notas=notas)
        return _dict_to_order(data)

    with get_db() as conn:
        cursor = conn.cursor()

        # Check if table already has an active in-process order
        cursor.execute(
            """
            SELECT id, codigo, subtotal, igv, total, notas
            FROM pedidos
            WHERE mesa_id = ? AND estado_pedido = 'EN_PROCESO'
            ORDER BY id ASC LIMIT 1
            """,
            (mesa_id,),
        )
        existing_order = cursor.fetchone()

        if existing_order:
            pedido_id = existing_order["id"]

            # Insert additional items to existing active order
            for item in cart_items:
                item_subtotal = round(item["precio"] * item["cantidad"], 2)
                cursor.execute(
                    """
                    INSERT INTO detalle_pedidos (pedido_id, producto_id, cantidad, precio_unitario, subtotal, notas_item)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pedido_id,
                        item["producto_id"],
                        item["cantidad"],
                        item["precio"],
                        item_subtotal,
                        item.get("notas", ""),
                    ),
                )

            # Recalculate totals from all items in this order
            cursor.execute("SELECT SUM(subtotal) FROM detalle_pedidos WHERE pedido_id = ?", (pedido_id,))
            new_total = round(float(cursor.fetchone()[0] or 0.0), 2)
            new_igv = round(new_total * 0.18, 2)
            new_subtotal = round(new_total - new_igv, 2)

            # Combine notes
            combined_notes = existing_order["notas"] or ""
            if notas.strip():
                combined_notes = f"{combined_notes} | {notas.strip()}" if combined_notes else notas.strip()

            cursor.execute(
                """
                UPDATE pedidos
                SET subtotal = ?, igv = ?, total = ?, notas = ?, estado_cocina = 'PENDIENTE', actualizado_en = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (new_subtotal, new_igv, new_total, combined_notes, pedido_id),
            )
            cursor.execute("UPDATE mesas SET estado = 'OCUPADA' WHERE id = ?", (mesa_id,))
        else:
            now = datetime.now()
            timestamp_code = now.strftime("%Y%m%d-%H%M%S")
            codigo = f"PED-{timestamp_code}"

            subtotal_bruto = sum(item["precio"] * item["cantidad"] for item in cart_items)
            igv = round(subtotal_bruto * 0.18, 2)
            subtotal_neto = round(subtotal_bruto - igv, 2)
            total = round(subtotal_bruto, 2)

            cursor.execute(
                """
                INSERT INTO pedidos (codigo, mesa_id, usuario_id, estado_pedido, estado_cocina, notas, subtotal, igv, total)
                VALUES (?, ?, ?, 'EN_PROCESO', 'PENDIENTE', ?, ?, ?, ?)
                """,
                (codigo, mesa_id, usuario_id, notas.strip(), subtotal_neto, igv, total),
            )
            pedido_id = cursor.lastrowid

            for item in cart_items:
                item_subtotal = round(item["precio"] * item["cantidad"], 2)
                cursor.execute(
                    """
                    INSERT INTO detalle_pedidos (pedido_id, producto_id, cantidad, precio_unitario, subtotal, notas_item)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pedido_id,
                        item["producto_id"],
                        item["cantidad"],
                        item["precio"],
                        item_subtotal,
                        item.get("notas", ""),
                    ),
                )

            cursor.execute("UPDATE mesas SET estado = 'OCUPADA' WHERE id = ?", (mesa_id,))

    return get_order_by_id(pedido_id)


def get_order_by_id(order_id: int) -> Optional[Order]:
    """Retrieves full order with details by ID."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.id, p.codigo, p.mesa_id, m.numero as mesa_numero,
                   p.usuario_id, u.nombre_completo as usuario_nombre,
                   p.estado_pedido, p.estado_cocina, p.notas,
                   p.subtotal, p.igv, p.total, p.creado_en, p.actualizado_en
            FROM pedidos p
            LEFT JOIN mesas m ON p.mesa_id = m.id
            INNER JOIN usuarios u ON p.usuario_id = u.id
            WHERE p.id = ?
            """,
            (order_id,),
        )
        row = cursor.fetchone()
        if not row:
            return None

        # Fetch items
        cursor.execute(
            """
            SELECT d.id, d.pedido_id, d.producto_id, pr.nombre as nombre_producto,
                   d.cantidad, d.precio_unitario, d.subtotal, d.notas_item
            FROM detalle_pedidos d
            INNER JOIN productos pr ON d.producto_id = pr.id
            WHERE d.pedido_id = ?
            ORDER BY d.id ASC
            """,
            (order_id,),
        )
        items = [
            OrderItem(
                id=r["id"],
                pedido_id=r["pedido_id"],
                producto_id=r["producto_id"],
                nombre_producto=r["nombre_producto"],
                cantidad=r["cantidad"],
                precio_unitario=float(r["precio_unitario"]),
                subtotal=float(r["subtotal"]),
                notas_item=r["notas_item"],
            )
            for r in cursor.fetchall()
        ]

        return Order(
            id=row["id"],
            codigo=row["codigo"],
            mesa_id=row["mesa_id"],
            mesa_numero=row["mesa_numero"],
            usuario_id=row["usuario_id"],
            usuario_nombre=row["usuario_nombre"],
            estado_pedido=OrderStatus(row["estado_pedido"]),
            estado_cocina=KitchenStatus(row["estado_cocina"]),
            notas=row["notas"],
            subtotal=float(row["subtotal"]),
            igv=float(row["igv"]),
            total=float(row["total"]),
            creado_en=str(row["creado_en"]),
            actualizado_en=str(row["actualizado_en"]),
            items=items,
        )


def get_active_order_by_table(table_id: int) -> Optional[Order]:
    """Retrieves active in-progress order for a given table."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        data = client.get_table_order(table_id)
        if not data:
            return None
        return _dict_to_order(data)

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM pedidos WHERE mesa_id = ? AND estado_pedido = 'EN_PROCESO' LIMIT 1",
            (table_id,),
        )
        row = cursor.fetchone()
        if not row:
            return None
        return get_order_by_id(row["id"])


def cancel_order(order_id: int) -> bool:
    """Cancels an order and releases the associated table."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        res = client.cancel_order(order_id)
        return res.get("status") == "cancelled"

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT mesa_id FROM pedidos WHERE id = ?", (order_id,))
        row = cursor.fetchone()
        if not row:
            return False
        mesa_id = row["mesa_id"]

        cursor.execute("UPDATE pedidos SET estado_pedido = 'CANCELADO' WHERE id = ?", (order_id,))
        if mesa_id:
            cursor.execute("UPDATE mesas SET estado = 'LIBRE' WHERE id = ?", (mesa_id,))
        return True
