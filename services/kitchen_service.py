from typing import Dict, List
from database.connection import get_db
from models.order import KitchenStatus, Order
from services.order_service import get_order_by_id, _dict_to_order
from utils.config import is_client_mode


def get_kitchen_orders() -> List[Order]:
    """
    Returns active orders for Kitchen Display System (KDS),
    ordered by creation time (FIFO).
    """
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        data = client.get_kitchen_orders()
        return [_dict_to_order(d) for d in data]

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id FROM pedidos
            WHERE estado_pedido = 'EN_PROCESO' 
              AND estado_cocina IN ('PENDIENTE', 'EN_PREPARACION', 'LISTO')
            ORDER BY creado_en ASC
            """
        )
        order_ids = [row["id"] for row in cursor.fetchall()]

    orders = []
    for oid in order_ids:
        order = get_order_by_id(oid)
        if order:
            orders.append(order)
    return orders


def update_kitchen_status(order_id: int, new_status: KitchenStatus) -> bool:
    """Updates kitchen preparation status."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        client.update_kitchen_status(order_id, new_status.value)
        return True

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE pedidos
            SET estado_cocina = ?, actualizado_en = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (new_status.value, order_id),
        )
        return cursor.rowcount > 0


def get_kitchen_stats() -> Dict[str, int]:
    """Returns quick counts for KDS dashboard."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        return client.get_kitchen_stats()

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT estado_cocina, COUNT(*) as cantidad
            FROM pedidos
            WHERE estado_pedido = 'EN_PROCESO'
            GROUP BY estado_cocina
            """
        )
        counts = {"PENDIENTE": 0, "EN_PREPARACION": 0, "LISTO": 0}
        for row in cursor.fetchall():
            if row["estado_cocina"] in counts:
                counts[row["estado_cocina"]] = row["cantidad"]
        return counts
