from typing import Any, Dict, List, Optional, Tuple
from database.connection import get_db
from models.order import InvoiceType, KitchenStatus, Order, OrderStatus, Payment, PaymentMethod
from models.table import TableStatus
from services.order_service import get_order_by_id
from services.printer_service import format_cash_closure_ticket, format_sales_receipt
from utils.config import is_client_mode


def get_unpaid_orders() -> List[Order]:
    """Retrieves all active orders pending payment at the cashier."""
    if is_client_mode():
        from services.network_client import NetworkClient
        from services.order_service import _dict_to_order
        client = NetworkClient()
        data = client.get_unpaid_orders()
        return [_dict_to_order(d) for d in data]

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id FROM pedidos
            WHERE estado_pedido = 'EN_PROCESO'
            ORDER BY creado_en ASC
            """
        )
        orders = []
        for r in cursor.fetchall():
            order = get_order_by_id(r["id"])
            if order:
                orders.append(order)
        return orders


def generate_correlative(tipo: InvoiceType) -> str:
    """Generates consecutive document number (e.g. B001-000001)."""
    series_prefix = {
        InvoiceType.BOLETA: "B001",
        InvoiceType.FACTURA: "F001",
        InvoiceType.TICKET: "T001",
    }.get(tipo, "T001")

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM pagos WHERE tipo_comprobante = ?",
            (tipo.value,),
        )
        count = cursor.fetchone()[0] + 1
        return f"{series_prefix}-{count:06d}"


def process_payment(
    pedido_id: int,
    cajero_id: int,
    tipo_comprobante: InvoiceType,
    metodo_pago: PaymentMethod,
    monto_recibido: float,
) -> Tuple[Payment, Order, str]:
    """
    Processes the payment of an order:
    1. Validates order status.
    2. Calculates change (vuelto).
    3. Saves payment record.
    4. Updates order to PAGADO.
    5. Frees table to LIBRE.
    6. Formats and persists fiscal sales receipt.
    """
    if is_client_mode():
        from services.network_client import NetworkClient
        from services.order_service import _dict_to_order
        client = NetworkClient()
        data = client.process_payment(
            order_id=pedido_id,
            cajero_id=cajero_id,
            tipo_comprobante=tipo_comprobante.value,
            metodo_pago=metodo_pago.value,
            monto_recibido=monto_recibido,
        )
        p_data = data["payment"]
        payment = Payment(
            id=p_data["id"],
            pedido_id=pedido_id,
            numero_comprobante=p_data["numero_comprobante"],
            tipo_comprobante=InvoiceType(p_data["tipo_comprobante"]),
            metodo_pago=PaymentMethod(p_data["metodo_pago"]),
            monto_total=float(p_data["monto_total"]),
            monto_recibido=float(p_data["monto_recibido"]),
            vuelto=float(p_data["vuelto"]),
            cajero_id=cajero_id,
        )
        closed_order = _dict_to_order(data["order"])
        receipt_text = data.get("receipt_text", "")
        return payment, closed_order, receipt_text

    order = get_order_by_id(pedido_id)
    if not order:
        raise ValueError("El pedido indicado no existe.")
    if order.estado_pedido != OrderStatus.EN_PROCESO:
        raise ValueError(f"El pedido ya fue pagado o cancelado ({order.estado_pedido.value}).")

    if metodo_pago == PaymentMethod.EFECTIVO:
        if monto_recibido < order.total:
            raise ValueError(
                f"El monto recibido (S/ {monto_recibido:.2f}) no cubre el total a pagar (S/ {order.total:.2f})."
            )
        vuelto = round(monto_recibido - order.total, 2)
    else:
        monto_recibido = order.total
        vuelto = 0.0

    numero_comprobante = generate_correlative(tipo_comprobante)

    with get_db() as conn:
        cursor = conn.cursor()

        # Insert payment
        cursor.execute(
            """
            INSERT INTO pagos (pedido_id, numero_comprobante, tipo_comprobante, metodo_pago, monto_total, monto_recibido, vuelto, cajero_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pedido_id,
                numero_comprobante,
                tipo_comprobante.value,
                metodo_pago.value,
                order.total,
                monto_recibido,
                vuelto,
                cajero_id,
            ),
        )
        pago_id = cursor.lastrowid

        # Update order status
        cursor.execute(
            """
            UPDATE pedidos
            SET estado_pedido = 'PAGADO', estado_cocina = 'ENTREGADO', actualizado_en = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (pedido_id,),
        )

        # Release table
        if order.mesa_id:
            cursor.execute("UPDATE mesas SET estado = 'LIBRE' WHERE id = ?", (order.mesa_id,))

        # Fetch cashier name
        cursor.execute("SELECT nombre_completo FROM usuarios WHERE id = ?", (cajero_id,))
        cajero_row = cursor.fetchone()
        cajero_nombre = cajero_row["nombre_completo"] if cajero_row else "Cajero"

    payment = Payment(
        id=pago_id,
        pedido_id=pedido_id,
        numero_comprobante=numero_comprobante,
        tipo_comprobante=tipo_comprobante,
        metodo_pago=metodo_pago,
        monto_total=order.total,
        monto_recibido=monto_recibido,
        vuelto=vuelto,
        cajero_id=cajero_id,
        cajero_nombre=cajero_nombre,
    )

    # Format receipt
    receipt_text = format_sales_receipt(order, payment)
    return payment, order, receipt_text


def get_sales_history(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieves list of recently closed sales."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        return client.get_sales_history(limit)

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.id, p.numero_comprobante, p.tipo_comprobante, p.metodo_pago,
                   p.monto_total, p.monto_recibido, p.vuelto,
                   datetime(p.fecha_pago, 'localtime') as fecha_pago,
                   u.nombre_completo as cajero_nombre,
                   ped.codigo as pedido_codigo, m.numero as mesa_numero
            FROM pagos p
            INNER JOIN usuarios u ON p.cajero_id = u.id
            INNER JOIN pedidos ped ON p.pedido_id = ped.id
            LEFT JOIN mesas m ON ped.mesa_id = m.id
            ORDER BY p.id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]


def get_daily_summary() -> Dict[str, Any]:
    """Generates daily cash and sales totals for cashier closure."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        return client.get_daily_summary()

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                COUNT(*) as total_transacciones,
                COALESCE(SUM(monto_total), 0.0) as venta_total,
                COALESCE(SUM(CASE WHEN metodo_pago = 'EFECTIVO' THEN monto_total ELSE 0 END), 0.0) as total_efectivo,
                COALESCE(SUM(CASE WHEN metodo_pago = 'TARJETA' THEN monto_total ELSE 0 END), 0.0) as total_tarjeta,
                COALESCE(SUM(CASE WHEN metodo_pago = 'YAPE' THEN monto_total ELSE 0 END), 0.0) as total_yape,
                COALESCE(SUM(CASE WHEN metodo_pago = 'PLIN' THEN monto_total ELSE 0 END), 0.0) as total_plin,
                COALESCE(SUM(CASE WHEN metodo_pago IN ('TRANSFERENCIA', 'MIXTO') THEN monto_total ELSE 0 END), 0.0) as total_otros
            FROM pagos
            WHERE DATE(fecha_pago, 'localtime') = DATE('now', 'localtime')
            """
        )
        row = cursor.fetchone()
        return dict(row) if row else {
            "total_transacciones": 0,
            "venta_total": 0.0,
            "total_efectivo": 0.0,
            "total_tarjeta": 0.0,
            "total_yape": 0.0,
            "total_plin": 0.0,
            "total_otros": 0.0,
        }


def get_cashier_shift_summary(cajero_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Computes sales totals for the current shift of a specific cashier (or all cashiers).
    Considers payments made today since the last cash closure for this cashier.
    """
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        return client.get_shift_summary(cajero_id)

    with get_db() as conn:
        cursor = conn.cursor()

        cajero_nombre = "Todos los Cajeros"
        if cajero_id:
            cursor.execute("SELECT nombre_completo FROM usuarios WHERE id = ?", (cajero_id,))
            u_row = cursor.fetchone()
            if u_row:
                cajero_nombre = u_row["nombre_completo"]

        # Check last closure time for this cashier today
        last_closure_time = None
        if cajero_id:
            cursor.execute(
                """
                SELECT MAX(fecha_cierre) FROM cierres_caja
                WHERE cajero_id = ? AND DATE(fecha_cierre, 'localtime') = DATE('now', 'localtime')
                """,
                (cajero_id,),
            )
            res = cursor.fetchone()
            if res and res[0]:
                last_closure_time = res[0]

        if last_closure_time:
            query = """
                SELECT 
                    COUNT(*) as total_transacciones,
                    COALESCE(SUM(monto_total), 0.0) as venta_total,
                    COALESCE(SUM(CASE WHEN metodo_pago = 'EFECTIVO' THEN monto_total ELSE 0 END), 0.0) as total_efectivo,
                    COALESCE(SUM(CASE WHEN metodo_pago = 'TARJETA' THEN monto_total ELSE 0 END), 0.0) as total_tarjeta,
                    COALESCE(SUM(CASE WHEN metodo_pago = 'YAPE' THEN monto_total ELSE 0 END), 0.0) as total_yape,
                    COALESCE(SUM(CASE WHEN metodo_pago = 'PLIN' THEN monto_total ELSE 0 END), 0.0) as total_plin,
                    COALESCE(SUM(CASE WHEN metodo_pago IN ('TRANSFERENCIA', 'MIXTO') THEN monto_total ELSE 0 END), 0.0) as total_otros,
                    COALESCE(SUM(CASE WHEN tipo_comprobante = 'BOLETA' THEN 1 ELSE 0 END), 0) as cant_boletas,
                    COALESCE(SUM(CASE WHEN tipo_comprobante = 'FACTURA' THEN 1 ELSE 0 END), 0) as cant_facturas,
                    COALESCE(SUM(CASE WHEN tipo_comprobante = 'TICKET' THEN 1 ELSE 0 END), 0) as cant_tickets
                FROM pagos
                WHERE fecha_pago > ? AND cajero_id = ?
            """
            params = (last_closure_time, cajero_id)
        else:
            query = """
                SELECT 
                    COUNT(*) as total_transacciones,
                    COALESCE(SUM(monto_total), 0.0) as venta_total,
                    COALESCE(SUM(CASE WHEN metodo_pago = 'EFECTIVO' THEN monto_total ELSE 0 END), 0.0) as total_efectivo,
                    COALESCE(SUM(CASE WHEN metodo_pago = 'TARJETA' THEN monto_total ELSE 0 END), 0.0) as total_tarjeta,
                    COALESCE(SUM(CASE WHEN metodo_pago = 'YAPE' THEN monto_total ELSE 0 END), 0.0) as total_yape,
                    COALESCE(SUM(CASE WHEN metodo_pago = 'PLIN' THEN monto_total ELSE 0 END), 0.0) as total_plin,
                    COALESCE(SUM(CASE WHEN metodo_pago IN ('TRANSFERENCIA', 'MIXTO') THEN monto_total ELSE 0 END), 0.0) as total_otros,
                    COALESCE(SUM(CASE WHEN tipo_comprobante = 'BOLETA' THEN 1 ELSE 0 END), 0) as cant_boletas,
                    COALESCE(SUM(CASE WHEN tipo_comprobante = 'FACTURA' THEN 1 ELSE 0 END), 0) as cant_facturas,
                    COALESCE(SUM(CASE WHEN tipo_comprobante = 'TICKET' THEN 1 ELSE 0 END), 0) as cant_tickets
                FROM pagos
                WHERE DATE(fecha_pago, 'localtime') = DATE('now', 'localtime')
                  AND (? IS NULL OR cajero_id = ?)
            """
            params = (cajero_id, cajero_id)

        cursor.execute(query, params)
        row = cursor.fetchone()
        data = dict(row) if row else {
            "total_transacciones": 0,
            "venta_total": 0.0,
            "total_efectivo": 0.0,
            "total_tarjeta": 0.0,
            "total_yape": 0.0,
            "total_plin": 0.0,
            "total_otros": 0.0,
            "cant_boletas": 0,
            "cant_facturas": 0,
            "cant_tickets": 0,
        }
        data["cajero_id"] = cajero_id
        data["cajero_nombre"] = cajero_nombre
        data["last_closure_time"] = last_closure_time
        return data


def register_cash_closure(
    cajero_id: int,
    efectivo_real: float,
    observaciones: str = "",
) -> Tuple[Dict[str, Any], str]:
    """
    Finalizes the shift for the specified cashier:
    1. Computes shift totals.
    2. Calculates cash discrepancy (diferencia).
    3. Persists record in cierres_caja.
    4. Formats and writes thermal Z ticket to assets/receipts/.
    Returns (summary_dict, ticket_text).
    """
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        res = client.register_cash_closure(cajero_id, efectivo_real, observaciones)
        return res.get("summary", {}), res.get("ticket_text", "")

    summary = get_cashier_shift_summary(cajero_id)
    efectivo_esperado = float(summary.get("total_efectivo", 0.0))
    diferencia = round(float(efectivo_real) - efectivo_esperado, 2)

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO cierres_caja (
                cajero_id, total_transacciones, venta_total,
                total_efectivo, total_tarjeta, total_yape, total_plin, total_otros,
                efectivo_esperado, efectivo_real, diferencia, observaciones
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cajero_id,
                int(summary.get("total_transacciones", 0)),
                float(summary.get("venta_total", 0.0)),
                float(summary.get("total_efectivo", 0.0)),
                float(summary.get("total_tarjeta", 0.0)),
                float(summary.get("total_yape", 0.0)),
                float(summary.get("total_plin", 0.0)),
                float(summary.get("total_otros", 0.0)),
                efectivo_esperado,
                float(efectivo_real),
                diferencia,
                observaciones.strip(),
            ),
        )
        cierre_id = cursor.lastrowid

    ticket_text = format_cash_closure_ticket(
        summary=summary,
        efectivo_real=float(efectivo_real),
        diferencia=diferencia,
        observaciones=observaciones,
        cierre_id=cierre_id,
    )
    return summary, ticket_text
