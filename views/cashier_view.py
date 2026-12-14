from typing import Any, Dict, List, Optional
import flet as ft
from controllers.app_state import AppState
from models.order import InvoiceType, Order, Payment, PaymentMethod
from services.billing_service import (
    get_cashier_shift_summary,
    get_daily_summary,
    get_sales_history,
    get_unpaid_orders,
    process_payment,
    register_cash_closure,
)
from services.export_service import (
    export_sales_to_excel,
    export_sales_to_pdf,
    open_file_in_system,
)
import os
from views.theme import (
    COLOR_BG_DARK,
    COLOR_BORDER,
    COLOR_DANGER,
    COLOR_INFO,
    COLOR_INFO_BG,
    COLOR_PRIMARY,
    COLOR_PRIMARY_HOVER,
    COLOR_SECONDARY,
    COLOR_SUCCESS,
    COLOR_SUCCESS_BG,
    COLOR_SURFACE,
    COLOR_SURFACE_LIGHT,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    COLOR_WARNING,
    create_card_container,
    create_header_badge,
    create_touch_numpad,
)


def create_cashier_view(app_state: AppState) -> ft.Control:
    """Builds the Cashier and Billing POS view with ticket preview and daily sales summary."""
    selected_order: Optional[Order] = None
    selected_doc_type: InvoiceType = InvoiceType.BOLETA
    selected_method: PaymentMethod = PaymentMethod.EFECTIVO
    received_amount: float = 0.0

    view_container = ft.Container(expand=True)

    def refresh_cashier():
        view_container.content = build_cashier_layout()
        app_state.page.update()

    def on_global_event(event_name: str, data: Any):
        refresh_cashier()

    app_state.subscribe("order_created", on_global_event)
    app_state.subscribe("kitchen_updated", on_global_event)
    app_state.subscribe("payment_completed", on_global_event)
    app_state.subscribe("cash_closure_completed", on_global_event)
    app_state.subscribe("table_updated", on_global_event)

    def show_receipt_modal(receipt_text: str, doc_num: str):
        dialog = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.RECEIPT_ROUNDED, color=COLOR_PRIMARY),
                    ft.Text(f"Comprobante Emitido: {doc_num}", size=16, weight=ft.FontWeight.BOLD),
                ],
                spacing=8,
            ),
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Container(
                            content=ft.Text(
                                receipt_text,
                                font_family="Courier New, monospace",
                                size=12,
                                color="#111111",
                            ),
                            bgcolor="#FFFDE7",
                            padding=16,
                            border=ft.border.all(1, "#E0E0E0"),
                            border_radius=6,
                            shadow=ft.BoxShadow(spread_radius=1, blur_radius=6, color="#20000000"),
                        ),
                        ft.Text(
                            "Comprobante guardado en disco en: assets/receipts/",
                            size=11,
                            color=COLOR_TEXT_MUTED,
                        ),
                    ],
                    tight=True,
                    spacing=8,
                    width=420,
                    scroll=ft.ScrollMode.AUTO,
                ),
                height=380,
            ),
            actions=[
                ft.ElevatedButton(
                    content=ft.Row([ft.Icon(ft.Icons.CHECK, size=16, color="#FFFFFF"), ft.Text("Listo", color="#FFFFFF")]),
                    bgcolor=COLOR_PRIMARY,
                    on_click=lambda _: [app_state.close_dialog(), refresh_cashier()],
                ),
            ],
            bgcolor=COLOR_SURFACE,
        )
        app_state.show_dialog(dialog)

    def show_sales_history_modal():
        history = get_sales_history(50)
        rows = []
        for item in history:
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(item["numero_comprobante"], weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY)),
                        ft.DataCell(ft.Text(item["mesa_numero"] or "Directa")),
                        ft.DataCell(ft.Text(item["tipo_comprobante"])),
                        ft.DataCell(ft.Text(item["metodo_pago"])),
                        ft.DataCell(ft.Text(f"S/ {item['monto_total']:.2f}", weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS)),
                        ft.DataCell(ft.Text(item["cajero_nombre"])),
                        ft.DataCell(ft.Text(str(item["fecha_pago"]).split(" ")[1] if " " in str(item["fecha_pago"]) else str(item["fecha_pago"]))),
                    ]
                )
            )

        table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Comprobante", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Mesa", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Tipo", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Método", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Total", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Cajero", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Hora", color=COLOR_TEXT_SECONDARY)),
            ],
            rows=rows,
            border=ft.border.all(1, COLOR_BORDER),
            heading_row_color=COLOR_SURFACE_LIGHT,
        )

        def handle_export_excel(e):
            try:
                filepath = export_sales_to_excel(history)
                app_state.show_snackbar("Reporte Excel generado correctamente.", is_success=True)
                show_export_success_dialog("Microsoft Excel (.xlsx)", filepath)
            except Exception as ex:
                app_state.show_snackbar(f"Error exportando a Excel: {ex}", is_error=True)

        def handle_export_pdf(e):
            try:
                filepath = export_sales_to_pdf(history)
                app_state.show_snackbar("Reporte PDF generado correctamente.", is_success=True)
                show_export_success_dialog("Documento PDF (.pdf)", filepath)
            except Exception as ex:
                app_state.show_snackbar(f"Error exportando a PDF: {ex}", is_error=True)

        def show_export_success_dialog(format_name: str, filepath: str):
            def open_now(_):
                open_file_in_system(filepath)
                app_state.close_dialog()

            def open_folder(_):
                folder = os.path.dirname(filepath)
                open_file_in_system(folder)
                app_state.close_dialog()

            dlg = ft.AlertDialog(
                title=ft.Row(
                    [
                        ft.Icon(ft.Icons.CHECK_CIRCLE, color=COLOR_SUCCESS),
                        ft.Text(f"Exportación {format_name} Exitosa", size=16, weight=ft.FontWeight.BOLD),
                    ],
                    spacing=8,
                ),
                content=ft.Container(
                    content=ft.Column(
                        [
                            ft.Text("El reporte se ha generado y guardado en disco:"),
                            ft.Container(
                                content=ft.Text(filepath, size=11, color=COLOR_PRIMARY, font_family="Courier New, monospace"),
                                bgcolor=COLOR_SURFACE_LIGHT,
                                padding=10,
                                border_radius=6,
                                border=ft.border.all(1, COLOR_BORDER),
                            ),
                            ft.Text("Puedes abrir el archivo directamente o explorar la carpeta.", size=12, color=COLOR_TEXT_SECONDARY),
                        ],
                        tight=True,
                        spacing=8,
                        width=480,
                    ),
                ),
                actions=[
                    ft.ElevatedButton(
                        content=ft.Row([ft.Icon(ft.Icons.OPEN_IN_NEW, size=14, color="#FFFFFF"), ft.Text("Abrir Archivo", size=12, color="#FFFFFF")]),
                        bgcolor=COLOR_SUCCESS,
                        on_click=open_now,
                    ),
                    ft.OutlinedButton(
                        content=ft.Row([ft.Icon(ft.Icons.FOLDER_OPEN, size=14), ft.Text("Abrir Carpeta", size=12)]),
                        on_click=open_folder,
                    ),
                    ft.TextButton("Cerrar", on_click=lambda _: app_state.close_dialog()),
                ],
                bgcolor=COLOR_SURFACE,
            )
            app_state.show_dialog(dlg)

        dialog = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.HISTORY_ROUNDED, color=COLOR_PRIMARY),
                    ft.Text("Historial Reciente de Ventas & Facturación", size=16, weight=ft.FontWeight.BOLD),
                ],
                spacing=8,
            ),
            content=ft.Container(
                content=ft.Column([table], scroll=ft.ScrollMode.AUTO),
                width=880,
                height=420,
            ),
            actions=[
                ft.Row(
                    [
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    content=ft.Row([ft.Icon(ft.Icons.FILE_DOWNLOAD, size=16, color="#FFFFFF"), ft.Text("Exportar a Excel (.xlsx)", size=12, color="#FFFFFF")]),
                                    bgcolor="#107C41",
                                    on_click=handle_export_excel,
                                ),
                                ft.ElevatedButton(
                                    content=ft.Row([ft.Icon(ft.Icons.PICTURE_AS_PDF, size=16, color="#FFFFFF"), ft.Text("Exportar a PDF (.pdf)", size=12, color="#FFFFFF")]),
                                    bgcolor="#E53935",
                                    on_click=handle_export_pdf,
                                ),
                            ],
                            spacing=8,
                        ),
                        ft.TextButton("Cerrar", on_click=lambda _: app_state.close_dialog()),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            bgcolor=COLOR_SURFACE,
        )
        app_state.show_dialog(dialog)

    def show_cash_closure_modal():
        cajero_user = app_state.current_user
        cajero_id = cajero_user.id if cajero_user else 1
        cajero_name = cajero_user.nombre_completo if cajero_user else "Cajero Principal"
        cajero_short = cajero_name.split()[0] if " " in cajero_name else cajero_name

        shift_data = get_cashier_shift_summary(cajero_id)
        unpaid = get_unpaid_orders()

        tot_efectivo = shift_data.get("total_efectivo", 0.0)
        tot_digital = shift_data.get("venta_total", 0.0) - tot_efectivo

        real_cash_field = ft.TextField(
            label="Efectivo Físico en Gaveta (S/.)",
            value=f"{tot_efectivo:.2f}",
            text_style=ft.TextStyle(size=16, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
            bgcolor=COLOR_SURFACE_LIGHT,
            border_color=COLOR_BORDER,
            focused_border_color=COLOR_PRIMARY,
            border_radius=8,
            width=220,
        )

        diff_text = ft.Text(
            "✓ Caja Cuadrada (S/ 0.00)",
            size=13,
            weight=ft.FontWeight.BOLD,
            color=COLOR_SUCCESS,
        )

        def update_diff(e):
            try:
                real_val = float(real_cash_field.value.strip())
            except ValueError:
                real_val = 0.0
            diff = round(real_val - tot_efectivo, 2)
            if abs(diff) < 0.01:
                diff_text.value = "✓ Caja Cuadrada (S/ 0.00)"
                diff_text.color = COLOR_SUCCESS
            elif diff < 0:
                diff_text.value = f"⚠ Faltante en Caja: -S/ {abs(diff):.2f}"
                diff_text.color = COLOR_DANGER
            else:
                diff_text.value = f"ℹ Sobrante en Caja: +S/ {diff:.2f}"
                diff_text.color = COLOR_INFO
            app_state.page.update()

        real_cash_field.on_change = update_diff

        def copy_system_cash(_):
            real_cash_field.value = f"{tot_efectivo:.2f}"
            update_diff(None)

        obs_field = ft.TextField(
            label="Observaciones del Cierre de Turno",
            hint_text="Ej: Turno cerrado conforme / Billetes entregados a gerencia",
            border_color=COLOR_BORDER,
            focused_border_color=COLOR_PRIMARY,
            text_style=ft.TextStyle(size=12, color=COLOR_TEXT_PRIMARY),
            bgcolor=COLOR_SURFACE_LIGHT,
            border_radius=8,
            multiline=True,
            min_lines=2,
            max_lines=3,
        )

        unpaid_warning = ft.Container()
        if unpaid:
            unpaid_warning = ft.Container(
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=COLOR_WARNING, size=20),
                        ft.Text(
                            f"Atención: Aún hay {len(unpaid)} comanda(s) abierta(s) sin cobrar. El cierre registrará únicamente los cobros procesados hasta este momento.",
                            size=12,
                            color=COLOR_WARNING,
                            expand=True,
                        ),
                    ],
                    spacing=8,
                ),
                bgcolor=COLOR_SURFACE_LIGHT,
                padding=10,
                border_radius=8,
                border=ft.border.all(1, COLOR_WARNING),
            )

        def handle_confirm_closure(e):
            try:
                try:
                    real_val = float(real_cash_field.value.strip())
                except ValueError:
                    real_val = 0.0

                obs = obs_field.value or ""
                summary_res, ticket_text = register_cash_closure(
                    cajero_id=cajero_id,
                    efectivo_real=real_val,
                    observaciones=obs,
                )
                app_state.emit("cash_closure_completed", {"cajero_id": cajero_id})
                app_state.close_dialog()
                app_state.show_snackbar(
                    f"¡Caja cerrada con éxito para {cajero_name}! Reporte Z emitido.",
                    is_success=True,
                )
                show_receipt_modal(ticket_text, f"CIERRE-Z-{cajero_short}")
                refresh_cashier()
            except Exception as ex:
                app_state.show_snackbar(f"Error al cerrar caja: {ex}", is_error=True)

        dlg = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.POINT_OF_SALE, color=COLOR_DANGER),
                    ft.Column(
                        [
                            ft.Text("Cierre de Caja & Arqueo de Turno (Reporte Z)", size=16, weight=ft.FontWeight.BOLD),
                            ft.Text(f"Cajero Activo: {cajero_name}", size=12, color=COLOR_TEXT_MUTED),
                        ],
                        spacing=1,
                    ),
                ],
                spacing=8,
            ),
            content=ft.Container(
                content=ft.Column(
                    [
                        unpaid_warning,
                        ft.Row(
                            [
                                ft.Container(
                                    content=ft.Column(
                                        [
                                            ft.Text("Venta Total Turno", size=11, color=COLOR_TEXT_SECONDARY),
                                            ft.Text(f"S/ {shift_data['venta_total']:.2f}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                                        ],
                                        spacing=1,
                                    ),
                                    bgcolor=COLOR_SURFACE_LIGHT,
                                    padding=10,
                                    border_radius=8,
                                    border=ft.border.all(1, COLOR_BORDER),
                                    expand=True,
                                ),
                                ft.Container(
                                    content=ft.Column(
                                        [
                                            ft.Text("Efectivo en Sistema", size=11, color=COLOR_TEXT_SECONDARY),
                                            ft.Text(f"S/ {tot_efectivo:.2f}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY),
                                        ],
                                        spacing=1,
                                    ),
                                    bgcolor=COLOR_SURFACE_LIGHT,
                                    padding=10,
                                    border_radius=8,
                                    border=ft.border.all(1, COLOR_BORDER),
                                    expand=True,
                                ),
                                ft.Container(
                                    content=ft.Column(
                                        [
                                            ft.Text("Tarjetas / Digitales", size=11, color=COLOR_TEXT_SECONDARY),
                                            ft.Text(f"S/ {tot_digital:.2f}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_INFO),
                                        ],
                                        spacing=1,
                                    ),
                                    bgcolor=COLOR_SURFACE_LIGHT,
                                    padding=10,
                                    border_radius=8,
                                    border=ft.border.all(1, COLOR_BORDER),
                                    expand=True,
                                ),
                            ],
                            spacing=8,
                        ),
                        ft.Text(
                            f"Comprobantes Emitidos: {shift_data['total_transacciones']}  ({shift_data['cant_boletas']} Boletas, {shift_data['cant_facturas']} Facturas, {shift_data['cant_tickets']} Tickets)",
                            size=12,
                            color=COLOR_TEXT_SECONDARY,
                        ),
                        ft.Divider(color=COLOR_BORDER, height=10),
                        ft.Text("Arqueo y Cuadre de Gaveta:", size=13, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        ft.Row(
                            [
                                real_cash_field,
                                ft.Column(
                                    [
                                        ft.Text("Estado del Cuadre:", size=11, color=COLOR_TEXT_MUTED),
                                        diff_text,
                                        ft.TextButton(
                                            "Copiar del Sistema",
                                            on_click=copy_system_cash,
                                            style=ft.ButtonStyle(padding=ft.padding.all(0)),
                                        ),
                                    ],
                                    spacing=2,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        obs_field,
                    ],
                    tight=True,
                    spacing=10,
                    width=500,
                ),
            ),
            actions=[
                ft.Row(
                    [
                        ft.ElevatedButton(
                            content=ft.Row([
                                ft.Icon(ft.Icons.CHECK, size=16, color="#FFFFFF"),
                                ft.Text("CONFIRMAR Y EMITIR TICKET Z", color="#FFFFFF", size=12, weight=ft.FontWeight.BOLD),
                            ]),
                            bgcolor=COLOR_DANGER,
                            on_click=handle_confirm_closure,
                        ),
                        ft.TextButton("Cancelar", on_click=lambda _: app_state.close_dialog()),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            bgcolor=COLOR_SURFACE,
        )
        app_state.show_dialog(dlg)

    def build_cashier_layout() -> ft.Control:
        nonlocal selected_order, selected_doc_type, selected_method, received_amount
        try:
            unpaid_orders = get_unpaid_orders()
            summary = get_daily_summary()
        except Exception as ex:
            return ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.WIFI_OFF_ROUNDED, size=56, color=COLOR_DANGER),
                        ft.Text("Error de Conexión con el Servidor Central", size=18, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        ft.Text(f"No se pudo comunicar con el Servidor LAN: {ex}", size=13, color=COLOR_TEXT_SECONDARY, text_align=ft.TextAlign.CENTER),
                        ft.ElevatedButton(
                            content=ft.Row([ft.Icon(ft.Icons.REFRESH), ft.Text("Reintentar Conexión")]),
                            bgcolor=COLOR_PRIMARY,
                            on_click=lambda _: refresh_cashier(),
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=12,
                ),
                alignment=ft.alignment.center,
                expand=True,
                bgcolor=COLOR_BG_DARK,
            )

        # If currently selected order is no longer in unpaid list, reset
        if selected_order and selected_order.id not in [o.id for o in unpaid_orders]:
            selected_order = unpaid_orders[0] if unpaid_orders else None
        elif not selected_order and unpaid_orders:
            selected_order = unpaid_orders[0]

        cajero_user = app_state.current_user
        cajero_id = cajero_user.id if cajero_user else 1
        cajero_name = cajero_user.nombre_completo if cajero_user else "Cajero"
        cajero_short = cajero_name.split()[0] if " " in cajero_name else cajero_name

        # Top KPI Cards & Quick Actions
        kpi_row = ft.Row(
            [
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET, color=COLOR_SUCCESS, size=22),
                            ft.Column(
                                [
                                    ft.Text("Ventas Hoy", size=10, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(f"S/ {summary['venta_total']:.2f}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=8,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=12, vertical=8),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.PAYMENTS_ROUNDED, color=COLOR_PRIMARY, size=22),
                            ft.Column(
                                [
                                    ft.Text("Efectivo en Caja", size=10, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(f"S/ {summary['total_efectivo']:.2f}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=8,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=12, vertical=8),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.CREDIT_CARD, color=COLOR_INFO, size=22),
                            ft.Column(
                                [
                                    ft.Text("Tarjetas / Digitales", size=10, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(f"S/ {(summary['total_tarjeta'] + summary['total_yape'] + summary['total_plin']):.2f}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_INFO),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=8,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=12, vertical=8),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
                ft.IconButton(
                    icon=ft.Icons.REFRESH_ROUNDED,
                    icon_color=COLOR_PRIMARY,
                    tooltip="Actualizar Métricas y Pedidos en Tiempo Real",
                    on_click=lambda _: refresh_cashier(),
                ),
                ft.OutlinedButton(
                    content=ft.Row([ft.Icon(ft.Icons.HISTORY, size=15), ft.Text("Historial", size=12)]),
                    on_click=lambda _: show_sales_history_modal(),
                    height=40,
                ),
                ft.ElevatedButton(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.LOCK_CLOCK_ROUNDED, size=15, color="#FFFFFF"),
                            ft.Text(f"Cerrar Caja ({cajero_short})", size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                        ],
                        spacing=6,
                    ),
                    bgcolor=COLOR_DANGER,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        overlay_color="#B91C1C",
                    ),
                    height=40,
                    on_click=lambda _: show_cash_closure_modal(),
                    tooltip=f"Realizar arqueo y cierre de caja para {cajero_name}",
                ),
            ],
            spacing=8,
            wrap=True,
        )

        # Left Column: Unpaid Orders list
        order_list_tiles = []
        for ord in unpaid_orders:
            is_selected = selected_order and selected_order.id == ord.id

            def make_select_handler(o=ord):
                return lambda _: select_order(o)

            tile = ft.Container(
                content=ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Text(ord.mesa_numero or "Venta Directa", size=15, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                        create_header_badge(ord.estado_cocina.value, COLOR_SURFACE_LIGHT, COLOR_WARNING),
                                    ],
                                    spacing=8,
                                ),
                                ft.Text(f"Código: {ord.codigo} | Mozo: {ord.usuario_nombre}", size=11, color=COLOR_TEXT_MUTED),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        ft.Text(f"S/ {ord.total:.2f}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                bgcolor=COLOR_PRIMARY_HOVER if is_selected else COLOR_SURFACE,
                border=ft.border.all(1.5, COLOR_PRIMARY if is_selected else COLOR_BORDER),
                border_radius=8,
                padding=12,
                on_click=make_select_handler(),
                ink=True,
            )
            order_list_tiles.append(tile)

        unpaid_column = ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.PENDING_ACTIONS, color=COLOR_PRIMARY, size=20),
                            ft.Text("Cuentas Abiertas", size=16, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                            ft.Container(
                                content=ft.Text(str(len(unpaid_orders)), size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                bgcolor=COLOR_PRIMARY,
                                border_radius=10,
                                padding=ft.padding.symmetric(horizontal=8, vertical=2),
                            ),
                        ],
                        spacing=8,
                    ),
                    ft.Text("Seleccione una mesa para procesar el cobro", size=12, color=COLOR_TEXT_MUTED),
                    ft.Divider(color=COLOR_BORDER, height=10),
                    ft.Column(
                        order_list_tiles if order_list_tiles else [
                            ft.Container(
                                content=ft.Column(
                                    [
                                        ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=36, color=COLOR_SUCCESS),
                                        ft.Text("No hay cuentas pendientes.", size=13, color=COLOR_TEXT_MUTED),
                                    ],
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=6,
                                ),
                                padding=ft.padding.symmetric(vertical=40),
                                alignment=ft.alignment.center,
                            )
                        ],
                        scroll=ft.ScrollMode.AUTO,
                        expand=True,
                        spacing=8,
                    ),
                ],
                spacing=8,
                expand=True,
            ),
            bgcolor=COLOR_SURFACE,
            border=ft.border.all(1, COLOR_BORDER),
            border_radius=12,
            padding=16,
            width=360,
        )

        def select_order(ord: Order):
            nonlocal selected_order, received_amount
            selected_order = ord
            received_amount = ord.total
            refresh_cashier()

        # Right Column: Checkout terminal
        if selected_order:
            # Document Type Selector
            doc_buttons = []
            for doc in [InvoiceType.BOLETA, InvoiceType.FACTURA, InvoiceType.TICKET]:
                is_active = selected_doc_type == doc

                def make_doc_handler(d=doc):
                    return lambda _: set_doc_type(d)

                doc_buttons.append(
                    ft.Container(
                        content=ft.Text(doc.value, size=12, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL, color="#FFFFFF" if is_active else COLOR_TEXT_SECONDARY),
                        bgcolor=COLOR_PRIMARY if is_active else COLOR_SURFACE_LIGHT,
                        border_radius=6,
                        padding=ft.padding.symmetric(horizontal=14, vertical=8),
                        border=ft.border.all(1, COLOR_PRIMARY if is_active else COLOR_BORDER),
                        on_click=make_doc_handler(),
                    )
                )

            # Payment Method Selector
            method_buttons = []
            methods = [
                (PaymentMethod.EFECTIVO, "Efectivo", ft.Icons.PAYMENTS),
                (PaymentMethod.TARJETA, "Tarjeta", ft.Icons.CREDIT_CARD),
                (PaymentMethod.YAPE, "Yape", ft.Icons.PHONE_ANDROID),
                (PaymentMethod.PLIN, "Plin", ft.Icons.PHONE_IPHONE),
                (PaymentMethod.TRANSFERENCIA, "Transferencia", ft.Icons.ACCOUNT_BALANCE),
            ]
            for m_val, m_label, m_icon in methods:
                is_active = selected_method == m_val

                def make_m_handler(m=m_val):
                    return lambda _: set_method(m)

                method_buttons.append(
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Icon(m_icon, size=18, color="#FFFFFF" if is_active else COLOR_TEXT_MUTED),
                                ft.Text(m_label, size=13, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL, color="#FFFFFF" if is_active else COLOR_TEXT_SECONDARY),
                            ],
                            spacing=6,
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                        bgcolor=COLOR_PRIMARY if is_active else COLOR_SURFACE_LIGHT,
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=14, vertical=10),
                        border=ft.border.all(1, COLOR_PRIMARY if is_active else COLOR_BORDER),
                        height=44,
                        ink=True,
                        on_click=make_m_handler(),
                    )
                )

            # Cash amount fields & Fast Denomination Chips
            received_field = ft.TextField(
                label="Monto Recibido en Efectivo (S/.)",
                value=f"{received_amount:.2f}" if received_amount else f"{selected_order.total:.2f}",
                text_style=ft.TextStyle(size=17, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                bgcolor=COLOR_SURFACE_LIGHT,
                border_color=COLOR_BORDER,
                focused_border_color=COLOR_PRIMARY,
                border_radius=8,
                width=240,
                height=48,
            )

            vuelto_text = ft.Text(
                f"S/ {max(0.0, received_amount - selected_order.total):.2f}",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=COLOR_SUCCESS if received_amount >= selected_order.total else COLOR_DANGER,
            )

            def on_amount_change(e):
                nonlocal received_amount
                try:
                    val = float(received_field.value.strip())
                    received_amount = val
                except ValueError:
                    received_amount = 0.0
                vuelto = max(0.0, received_amount - selected_order.total)
                vuelto_text.value = f"S/ {vuelto:.2f}"
                vuelto_text.color = COLOR_SUCCESS if received_amount >= selected_order.total else COLOR_DANGER
                app_state.page.update()

            received_field.on_change = on_amount_change

            def set_quick_cash(amount: float):
                nonlocal received_amount
                received_amount = amount
                received_field.value = f"{amount:.2f}"
                on_amount_change(None)

            quick_cash_row = ft.Row(
                [
                    ft.Container(
                        content=ft.Text("Exacto", size=12, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        border=ft.border.all(1, COLOR_BORDER),
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=12, vertical=8),
                        ink=True,
                        on_click=lambda _: set_quick_cash(selected_order.total),
                    ),
                    ft.Container(
                        content=ft.Text("S/ 20", size=12, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        border=ft.border.all(1, COLOR_BORDER),
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=12, vertical=8),
                        ink=True,
                        on_click=lambda _: set_quick_cash(20.0),
                    ),
                    ft.Container(
                        content=ft.Text("S/ 50", size=12, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        border=ft.border.all(1, COLOR_BORDER),
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=12, vertical=8),
                        ink=True,
                        on_click=lambda _: set_quick_cash(50.0),
                    ),
                    ft.Container(
                        content=ft.Text("S/ 100", size=12, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        border=ft.border.all(1, COLOR_BORDER),
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=12, vertical=8),
                        ink=True,
                        on_click=lambda _: set_quick_cash(100.0),
                    ),
                    ft.Container(
                        content=ft.Text("S/ 200", size=12, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        border=ft.border.all(1, COLOR_BORDER),
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=12, vertical=8),
                        ink=True,
                        on_click=lambda _: set_quick_cash(200.0),
                    ),
                ],
                spacing=6,
                wrap=True,
            )

            # Order items breakdown
            items_list = []
            for it in selected_order.items:
                items_list.append(
                    ft.Row(
                        [
                            ft.Text(f"{it.cantidad}x", size=12, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY),
                            ft.Text(it.nombre_producto, size=12, color=COLOR_TEXT_PRIMARY, expand=True),
                            ft.Text(f"S/ {it.subtotal:.2f}", size=12, weight=ft.FontWeight.W_600, color=COLOR_TEXT_PRIMARY),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    )
                )

            # Digital payment method guidance cards
            digital_info = ft.Container()
            if selected_method == PaymentMethod.TARJETA:
                digital_info = ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.CREDIT_CARD, color=COLOR_INFO, size=18),
                            ft.Text("Cobro POS (Izipay / Niubiz): Ingrese monto en el POS y confirme aprobación.", size=11, color=COLOR_TEXT_SECONDARY),
                        ],
                        spacing=8,
                    ),
                    bgcolor=COLOR_SURFACE_LIGHT,
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                    border_radius=6,
                    border=ft.border.all(1, COLOR_INFO),
                )
            elif selected_method in (PaymentMethod.YAPE, PaymentMethod.PLIN):
                digital_info = ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.QR_CODE_ROUNDED, color=COLOR_PRIMARY, size=18),
                            ft.Text(f"Cobro con {selected_method.value}: Verifique la constancia en el teléfono del cliente.", size=11, color=COLOR_TEXT_SECONDARY),
                        ],
                        spacing=8,
                    ),
                    bgcolor=COLOR_SURFACE_LIGHT,
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                    border_radius=6,
                    border=ft.border.all(1, COLOR_PRIMARY),
                )
            elif selected_method == PaymentMethod.TRANSFERENCIA:
                digital_info = ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.ACCOUNT_BALANCE, color=COLOR_INFO, size=18),
                            ft.Text("Transferencia bancaria: Verifique el abono en la app de la empresa.", size=11, color=COLOR_TEXT_SECONDARY),
                        ],
                        spacing=8,
                    ),
                    bgcolor=COLOR_SURFACE_LIGHT,
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                    border_radius=6,
                    border=ft.border.all(1, COLOR_BORDER),
                )

            def handle_process_checkout(e):
                nonlocal selected_order
                if not selected_order:
                    app_state.show_snackbar("No hay ningún pedido seleccionado para cobrar.", is_error=True)
                    return

                try:
                    cajero_id = app_state.current_user.id if app_state.current_user else 1
                    current_order = selected_order
                    payment, closed_order, receipt_text = process_payment(
                        pedido_id=current_order.id,
                        cajero_id=cajero_id,
                        tipo_comprobante=selected_doc_type,
                        metodo_pago=selected_method,
                        monto_recibido=received_amount if selected_method == PaymentMethod.EFECTIVO else current_order.total,
                    )

                    selected_order = None
                    refresh_cashier()
                    app_state.emit("payment_completed", {"payment_id": payment.id, "order_id": closed_order.id})
                    app_state.show_snackbar(
                        f"¡Cobro exitoso! Comprobante {payment.numero_comprobante} emitido.",
                        is_success=True,
                    )
                    # Show ticket modal
                    show_receipt_modal(receipt_text, payment.numero_comprobante)

                except Exception as ex:
                    app_state.show_snackbar(f"Error al procesar pago: {ex}", is_error=True)

            # Middle content with smooth vertical scroll
            middle_scroll_body = ft.Column(
                [
                    # Items list
                    ft.Text("Detalle del Consumo:", size=12, weight=ft.FontWeight.W_600, color=COLOR_TEXT_SECONDARY),
                    ft.Container(
                        content=ft.Column(items_list, spacing=4, scroll=ft.ScrollMode.AUTO),
                        height=90,
                        padding=ft.padding.symmetric(horizontal=8, vertical=4),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        border_radius=8,
                        border=ft.border.all(1, COLOR_BORDER),
                    ),
                    # Totals bar
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(f"Op. Gravada: S/ {selected_order.subtotal:.2f}", size=11, color=COLOR_TEXT_MUTED),
                                        ft.Text(f"IGV (18%): S/ {selected_order.igv:.2f}", size=11, color=COLOR_TEXT_MUTED),
                                    ],
                                    spacing=1,
                                ),
                                ft.Row(
                                    [
                                        ft.Text("TOTAL A COBRAR:", size=14, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                        ft.Text(f"S/ {selected_order.total:.2f}", size=20, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY),
                                    ],
                                    spacing=8,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        padding=ft.padding.symmetric(horizontal=12, vertical=6),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        border_radius=8,
                        border=ft.border.all(1, COLOR_BORDER),
                    ),
                    # Payment Method Selector
                    ft.Text("Método de Pago:", size=12, weight=ft.FontWeight.W_600, color=COLOR_TEXT_SECONDARY),
                    ft.Row(method_buttons, wrap=True, spacing=6),
                    # Cash Input & Vuelto section with Touch Numpad (shown when Efectivo)
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Row(
                                            [
                                                received_field,
                                                ft.Column(
                                                    [
                                                        ft.Text("Vuelto a Entregar:", size=11, color=COLOR_TEXT_MUTED),
                                                        vuelto_text,
                                                    ],
                                                    spacing=1,
                                                ),
                                            ],
                                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        ),
                                        ft.Text("Billetes Rápidos:", size=11, color=COLOR_TEXT_MUTED),
                                        quick_cash_row,
                                    ],
                                    spacing=8,
                                    expand=True,
                                ),
                                create_touch_numpad(received_field, on_submit=lambda: handle_process_checkout(None)),
                            ],
                            spacing=14,
                            vertical_alignment=ft.CrossAxisAlignment.START,
                        ),
                        visible=selected_method == PaymentMethod.EFECTIVO,
                        padding=ft.padding.symmetric(vertical=4),
                    ),
                    digital_info,
                ],
                spacing=8,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
            )

            # Pinned Footer Pay Button: ALWAYS 100% VISIBLE & TOUCH FRIENDLY!
            footer_pay_button = ft.Container(
                content=ft.ElevatedButton(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.CHECK_CIRCLE, color="#FFFFFF", size=22),
                            ft.Text("PROCESAR PAGO Y EMITIR COMPROBANTE", weight=ft.FontWeight.BOLD, color="#FFFFFF", size=14),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    bgcolor=COLOR_SUCCESS,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=10),
                        overlay_color="#059669",
                    ),
                    height=52,
                    on_click=handle_process_checkout,
                ),
                padding=ft.padding.only(top=4),
            )

            checkout_panel = ft.Container(
                content=ft.Column(
                    [
                        # Fixed Header
                        ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(f"Liquidación: {selected_order.mesa_numero or 'Venta Directa'}", size=17, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                        ft.Text(f"Comanda {selected_order.codigo} | Mozo: {selected_order.usuario_nombre}", size=11, color=COLOR_TEXT_MUTED),
                                    ],
                                    spacing=1,
                                ),
                                ft.Row(doc_buttons, spacing=6),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Divider(color=COLOR_BORDER, height=8),
                        # Scrollable Middle Section
                        middle_scroll_body,
                        ft.Divider(color=COLOR_BORDER, height=8),
                        # Sticky Bottom Pay Button
                        footer_pay_button,
                    ],
                    spacing=4,
                    expand=True,
                ),
                bgcolor=COLOR_SURFACE,
                border=ft.border.all(1, COLOR_BORDER),
                border_radius=12,
                padding=14,
                expand=True,
            )
        else:
            checkout_panel = ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.POINT_OF_SALE_OUTLINED, size=54, color=COLOR_TEXT_MUTED),
                        ft.Text("Ninguna cuenta seleccionada para cobro.", size=16, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        ft.Text("Seleccione una orden abierta en la columna izquierda para iniciar la liquidación.", size=12, color=COLOR_TEXT_MUTED),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                ),
                alignment=ft.alignment.center,
                bgcolor=COLOR_SURFACE,
                border=ft.border.all(1, COLOR_BORDER),
                border_radius=12,
                expand=True,
            )

        def set_doc_type(d: InvoiceType):
            nonlocal selected_doc_type
            selected_doc_type = d
            refresh_cashier()

        def set_method(m: PaymentMethod):
            nonlocal selected_method
            selected_method = m
            refresh_cashier()

        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text("Módulo de Caja & Facturación", size=22, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                    ft.Text("Control de cobros por mesa, emisión de tickets/boletas y arqueo de caja", size=13, color=COLOR_TEXT_SECONDARY),
                                ],
                                spacing=2,
                            ),
                            kpi_row,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(color=COLOR_BORDER, height=20),
                    ft.Row(
                        [
                            unpaid_column,
                            checkout_panel,
                        ],
                        expand=True,
                        spacing=16,
                    ),
                ],
                spacing=10,
                expand=True,
            ),
            padding=20,
            bgcolor=COLOR_BG_DARK,
            expand=True,
        )

    view_container.content = build_cashier_layout()
    return view_container
