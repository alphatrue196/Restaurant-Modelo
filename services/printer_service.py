import os
from datetime import datetime
from models.order import Order, Payment

from utils.paths import RECEIPTS_DIR


def format_kitchen_ticket(order: Order) -> str:
    """
    Formats a 42-column ESC/POS style Kitchen Order Ticket (Comanda de Cocina).
    """
    width = 42
    divider = "-" * width
    double_divider = "=" * width

    lines = [
        double_divider,
        "    *** COMANDA DE COCINA - BRASERO ***    ",
        double_divider,
        f"ORDEN   : {order.codigo}",
        f"MESA    : {order.mesa_numero or 'PARA LLEVAR'}",
        f"MESERO  : {order.usuario_nombre}",
        f"FECHA   : {order.creado_en or datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        divider,
        f"{'CANT':<5} {'PRODUCTO':<28} {'EST':>7}",
        divider,
    ]

    for item in order.items:
        nombre = item.nombre_producto[:28]
        lines.append(f"{item.cantidad:<5} {nombre:<28} {'[ ]':>7}")
        if item.notas_item:
            lines.append(f"  >> NOTA: {item.notas_item}")

    lines.append(divider)
    if order.notas:
        lines.append(f"OBSERVACIONES GENERALES:")
        lines.append(f"  {order.notas}")
        lines.append(divider)

    lines.append("     *** ENVIADO A PREPARACIÓN ***        ")
    lines.append(double_divider)
    lines.append("\n")

    ticket_text = "\n".join(lines)

    # Save simulated ticket to file
    filename = f"comanda_{order.codigo.replace(':', '_')}.txt"
    filepath = os.path.join(RECEIPTS_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(ticket_text)

    return ticket_text


def format_sales_receipt(order: Order, payment: Payment) -> str:
    """
    Formats a full fiscal-style sales receipt (Ticket / Boleta / Factura).
    """
    width = 42
    divider = "-" * width
    double_divider = "=" * width

    tipo_doc = payment.tipo_comprobante.value.upper()
    lines = [
        double_divider,
        "    POLLERÍA & RESTAURANTE EL BRASERO     ",
        "         EL SABOR DEL BUEN FUEGO           ",
        "           RUC: 20601894210                ",
        "     AV. LOS CONQUISTADORES 450 - LIMA    ",
        "           TELÉFONO: (01) 480-2026         ",
        double_divider,
        f"{tipo_doc} ELECTRÓNICA: {payment.numero_comprobante}",
        f"FECHA/HORA : {payment.fecha_pago or datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"MESA       : {order.mesa_numero or 'VENTA DIRECTA'}",
        f"CAJERO(A)  : {payment.cajero_nombre or 'CAJA 01'}",
        f"ORDEN REF. : {order.codigo}",
        divider,
        f"{'CANT':<5} {'DESCRIPCIÓN':<20} {'P.UNIT':>7} {'TOTAL':>8}",
        divider,
    ]

    for item in order.items:
        desc = item.nombre_producto[:19]
        lines.append(
            f"{item.cantidad:<5} {desc:<20} {item.precio_unitario:>7.2f} {item.subtotal:>8.2f}"
        )

    lines.append(divider)
    lines.append(f"{'OP. GRAVADA (NETO):':<26} S/ {order.subtotal:>10.2f}")
    lines.append(f"{'I.G.V. (18%):':<26} S/ {order.igv:>10.2f}")
    lines.append(double_divider)
    lines.append(f"{'TOTAL A PAGAR:':<26} S/ {payment.monto_total:>10.2f}")
    lines.append(double_divider)

    lines.append(f"FORMA DE PAGO  : {payment.metodo_pago.value}")
    if payment.metodo_pago.value == "EFECTIVO":
        lines.append(f"MONTO RECIBIDO : S/ {payment.monto_recibido:>10.2f}")
        lines.append(f"VUELTO         : S/ {payment.vuelto:>10.2f}")

    lines.append(divider)
    lines.append("        [ CÓDIGO QR SUNAT SIMULADO ]       ")
    lines.append("             ██  ███  ███  ██              ")
    lines.append("             ██  █ █  █ █  ██              ")
    lines.append("             ██  ███  ███  ██              ")
    lines.append(divider)
    lines.append("     ¡GRACIAS POR SU PREFERENCIA!         ")
    lines.append("   Comprobante electrónico emitido con     ")
    lines.append("   Sistema Gourmet El Brasero Criollo      ")
    lines.append(double_divider)
    lines.append("\n")

    receipt_text = "\n".join(lines)

    # Save to file
    filename = f"venta_{payment.numero_comprobante}.txt"
    filepath = os.path.join(RECEIPTS_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(receipt_text)

    return receipt_text


def format_cash_closure_ticket(
    summary: dict,
    efectivo_real: float,
    diferencia: float,
    observaciones: str = "",
    cierre_id: int = 1,
) -> str:
    """
    Formats a 42-column ESC/POS thermal cash register shift closure ticket (Reporte Z / Arqueo).
    """
    width = 42
    divider = "-" * width
    double_divider = "=" * width
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cajero_nombre = summary.get("cajero_nombre", "Cajero")
    total_trans = summary.get("total_transacciones", 0)
    cant_bol = summary.get("cant_boletas", 0)
    cant_fact = summary.get("cant_facturas", 0)
    cant_tick = summary.get("cant_tickets", 0)
    tot_efectivo = summary.get("total_efectivo", 0.0)
    tot_tarjeta = summary.get("total_tarjeta", 0.0)
    tot_yape = summary.get("total_yape", 0.0)
    tot_plin = summary.get("total_plin", 0.0)
    tot_otros = summary.get("total_otros", 0.0)
    venta_total = summary.get("venta_total", 0.0)

    diff_status = "(CUADRADO)"
    if diferencia < -0.01:
        diff_status = "(FALTANTE)"
    elif diferencia > 0.01:
        diff_status = "(SOBRANTE)"

    lines = [
        double_divider,
        "    POLLERÍA & RESTAURANTE EL BRASERO     ",
        "         EL SABOR DEL BUEN FUEGO          ",
        "           RUC: 20601894210               ",
        "     AV. LOS CONQUISTADORES 450 - LIMA    ",
        double_divider,
        "   *** CORTE DE CAJA / CIERRE Z ***       ",
        double_divider,
        f"CORTE N°    : CZ-{cierre_id:06d}",
        f"FECHA/HORA  : {now_str}",
        f"CAJERO(A)   : {cajero_nombre}",
        f"TURNO       : TURNO DIARIO",
        divider,
        "RESUMEN DE COMPROBANTES EMITIDOS:",
        f"  Boletas Electrónicas : {cant_bol:>5}",
        f"  Facturas Electrónicas: {cant_fact:>5}",
        f"  Tickets de Venta     : {cant_tick:>5}",
        f"  TOTAL COMPROBANTES   : {total_trans:>5}",
        divider,
        "DESGLOSE POR FORMA DE PAGO:",
        f"  Efectivo en Sistema  : S/ {tot_efectivo:>10.2f}",
        f"  Tarjetas Débito/Créd.: S/ {tot_tarjeta:>10.2f}",
        f"  Yape                 : S/ {tot_yape:>10.2f}",
        f"  Plin                 : S/ {tot_plin:>10.2f}",
        f"  Otros / Transferencia: S/ {tot_otros:>10.2f}",
        double_divider,
        f"  VENTA TOTAL COBRADA  : S/ {venta_total:>10.2f}",
        double_divider,
        "ARQUEO Y CUADRE DE CAJA:",
        f"  Efectivo Esperado    : S/ {tot_efectivo:>10.2f}",
        f"  Efectivo Real Gaveta : S/ {efectivo_real:>10.2f}",
        f"  Diferencia / Balance : S/ {diferencia:>10.2f} {diff_status}",
        divider,
    ]

    if observaciones:
        lines.append("OBSERVACIONES:")
        lines.append(f"  {observaciones.strip()}")
        lines.append(divider)

    lines.extend(
        [
            "",
            "_____________________    _____________________",
            "   Firma Cajero(a)          Firma Administrador",
            "",
            double_divider,
            "  Comprobante generado automáticamente con",
            "   Sistema Gourmet El Brasero Criollo     ",
            double_divider,
            "\n",
        ]
    )

    ticket_text = "\n".join(lines)

    # Save to file
    timestamp_safe = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"cierre_caja_CZ_{cierre_id:06d}_{timestamp_safe}.txt"
    filepath = os.path.join(RECEIPTS_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(ticket_text)

    return ticket_text
