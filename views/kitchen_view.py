from typing import Any, List
import flet as ft
from controllers.app_state import AppState
from models.order import KitchenStatus, Order
from services.kitchen_service import (
    get_kitchen_orders,
    get_kitchen_stats,
    update_kitchen_status,
)
from services.printer_service import format_kitchen_ticket
from views.theme import (
    COLOR_BG_DARK,
    COLOR_BORDER,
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
    COLOR_WARNING_BG,
    create_card_container,
    create_header_badge,
)


def create_kitchen_view(app_state: AppState) -> ft.Control:
    """Builds the Kitchen Display System (KDS) and kitchen printer simulator."""
    filter_status = "ALL"  # 'ALL', 'PENDIENTE', 'EN_PREPARACION', 'LISTO'
    content_area = ft.Container(expand=True)

    def refresh_kitchen():
        content_area.content = render_kds()
        app_state.page.update()

    def on_global_order_event(event_name: str, data: Any):
        refresh_kitchen()

    app_state.subscribe("order_created", on_global_order_event)
    app_state.subscribe("payment_completed", on_global_order_event)

    def set_filter(st: str):
        nonlocal filter_status
        filter_status = st
        refresh_kitchen()

    def show_simulated_ticket_dialog(order: Order):
        ticket_text = format_kitchen_ticket(order)

        dialog = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.PRINT_ROUNDED, color=COLOR_PRIMARY),
                    ft.Text("Simulador de Tiquetera de Cocina (ESC/POS 80mm)", size=16, weight=ft.FontWeight.BOLD),
                ],
                spacing=8,
            ),
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Container(
                            content=ft.Text(
                                ticket_text,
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
                            "Archivo generado automáticamente en: assets/receipts/",
                            size=11,
                            color=COLOR_TEXT_MUTED,
                        ),
                    ],
                    tight=True,
                    spacing=8,
                    width=400,
                ),
            ),
            actions=[
                ft.ElevatedButton(
                    content=ft.Row([ft.Icon(ft.Icons.CHECK, size=16, color="#FFFFFF"), ft.Text("Entendido", color="#FFFFFF")]),
                    bgcolor=COLOR_PRIMARY,
                    on_click=lambda _: app_state.close_dialog(),
                ),
            ],
            bgcolor=COLOR_SURFACE,
        )
        app_state.show_dialog(dialog)

    def change_status(order: Order, new_st: KitchenStatus):
        try:
            update_kitchen_status(order.id, new_st)
            app_state.emit("kitchen_updated", {"order_id": order.id, "new_status": new_st.value})
            app_state.show_snackbar(
                f"Pedido {order.codigo} actualizado a {new_st.value}",
                is_success=True,
            )
            refresh_kitchen()
        except Exception as ex:
            app_state.show_snackbar(f"Error al actualizar estado: {ex}", is_error=True)

    def render_kds() -> ft.Control:
        try:
            orders = get_kitchen_orders()
            stats = get_kitchen_stats()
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
                            on_click=lambda _: refresh_kitchen(),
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

        # Filter
        if filter_status != "ALL":
            orders = [o for o in orders if o.estado_cocina.value == filter_status]

        # Stats Cards
        stat_cards = ft.Row(
            [
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.HOURGLASS_EMPTY_ROUNDED, color=COLOR_WARNING, size=24),
                            ft.Column(
                                [
                                    ft.Text("Pendientes", size=11, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(stats["PENDIENTE"]), size=18, weight=ft.FontWeight.BOLD, color=COLOR_WARNING),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=10,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_WARNING if filter_status == "PENDIENTE" else COLOR_BORDER),
                    on_click=lambda _: set_filter("PENDIENTE"),
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.OUTDOOR_GRILL, color=COLOR_INFO, size=24),
                            ft.Column(
                                [
                                    ft.Text("En Preparación", size=11, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(stats["EN_PREPARACION"]), size=18, weight=ft.FontWeight.BOLD, color=COLOR_INFO),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=10,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_INFO if filter_status == "EN_PREPARACION" else COLOR_BORDER),
                    on_click=lambda _: set_filter("EN_PREPARACION"),
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=COLOR_SUCCESS, size=24),
                            ft.Column(
                                [
                                    ft.Text("Listos para Servir", size=11, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(stats["LISTO"]), size=18, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=10,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_SUCCESS if filter_status == "LISTO" else COLOR_BORDER),
                    on_click=lambda _: set_filter("LISTO"),
                ),
                ft.IconButton(
                    icon=ft.Icons.REFRESH_ROUNDED,
                    tooltip="Actualizar Pantalla de Cocina",
                    icon_color=COLOR_PRIMARY,
                    on_click=lambda _: refresh_kitchen(),
                ),
            ],
            spacing=12,
        )

        # Filters
        filter_tabs = ft.Row(
            [
                ft.Container(
                    content=ft.Text("Todos los Pedidos", size=12, color="#FFFFFF" if filter_status == "ALL" else COLOR_TEXT_SECONDARY),
                    bgcolor=COLOR_PRIMARY if filter_status == "ALL" else COLOR_SURFACE_LIGHT,
                    padding=ft.padding.symmetric(horizontal=14, vertical=6),
                    border_radius=6,
                    border=ft.border.all(1, COLOR_PRIMARY if filter_status == "ALL" else COLOR_BORDER),
                    on_click=lambda _: set_filter("ALL"),
                ),
            ],
            spacing=6,
        )

        # Order cards
        order_cards = []
        for order in orders:
            status_config = {
                KitchenStatus.PENDIENTE: (COLOR_WARNING_BG, COLOR_WARNING, "PENDIENTE", ft.Icons.HOURGLASS_EMPTY),
                KitchenStatus.EN_PREPARACION: (COLOR_INFO_BG, COLOR_INFO, "EN PREPARACIÓN", ft.Icons.OUTDOOR_GRILL),
                KitchenStatus.LISTO: (COLOR_SUCCESS_BG, COLOR_SUCCESS, "LISTO PARA SERVIR", ft.Icons.CHECK_CIRCLE),
            }.get(order.estado_cocina, (COLOR_SURFACE_LIGHT, COLOR_TEXT_MUTED, order.estado_cocina.value, ft.Icons.INFO))

            badge_bg, badge_color, badge_text, badge_icon = status_config

            # Items rows
            item_widgets = []
            for item in order.items:
                item_widgets.append(
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Container(
                                            content=ft.Text(f"{item.cantidad}x", size=13, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY),
                                            bgcolor=COLOR_SURFACE_LIGHT,
                                            padding=ft.padding.symmetric(horizontal=6, vertical=2),
                                            border_radius=4,
                                        ),
                                        ft.Text(item.nombre_producto, size=13, weight=ft.FontWeight.W_600, color=COLOR_TEXT_PRIMARY, expand=True),
                                    ],
                                    spacing=8,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                ft.Container(
                                    content=ft.Row(
                                        [
                                            ft.Icon(ft.Icons.NOTES, size=12, color=COLOR_WARNING),
                                            ft.Text(f"Nota: {item.notas_item}", size=11, color=COLOR_WARNING, italic=True),
                                        ],
                                        spacing=4,
                                    ),
                                    padding=ft.padding.only(left=28),
                                ) if item.notas_item else ft.Container(),
                            ],
                            spacing=2,
                        ),
                        padding=ft.padding.symmetric(vertical=4),
                    )
                )

            # Action Buttons according to state
            action_buttons = []

            def make_ticket_handler(ord=order):
                return lambda _: show_simulated_ticket_dialog(ord)

            action_buttons.append(
                ft.IconButton(
                    icon=ft.Icons.PRINT_OUTLINED,
                    tooltip="Simular Imprimir Ticket de Cocina",
                    icon_color=COLOR_TEXT_SECONDARY,
                    on_click=make_ticket_handler(),
                )
            )

            if order.estado_cocina == KitchenStatus.PENDIENTE:
                def make_start_handler(ord=order):
                    return lambda _: change_status(ord, KitchenStatus.EN_PREPARACION)

                action_buttons.append(
                    ft.ElevatedButton(
                        content=ft.Row([ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, size=16, color="#FFFFFF"), ft.Text("Preparar", size=12, color="#FFFFFF")]),
                        bgcolor=COLOR_PRIMARY,
                        on_click=make_start_handler(),
                        height=36,
                    )
                )
            elif order.estado_cocina == KitchenStatus.EN_PREPARACION:
                def make_ready_handler(ord=order):
                    return lambda _: change_status(ord, KitchenStatus.LISTO)

                action_buttons.append(
                    ft.ElevatedButton(
                        content=ft.Row([ft.Icon(ft.Icons.CHECK, size=16, color="#FFFFFF"), ft.Text("Marcar Listo", size=12, color="#FFFFFF")]),
                        bgcolor=COLOR_SUCCESS,
                        on_click=make_ready_handler(),
                        height=36,
                    )
                )
            elif order.estado_cocina == KitchenStatus.LISTO:
                def make_delivered_handler(ord=order):
                    return lambda _: change_status(ord, KitchenStatus.ENTREGADO)

                action_buttons.append(
                    ft.ElevatedButton(
                        content=ft.Row([ft.Icon(ft.Icons.DELIVERY_DINING, size=16, color="#FFFFFF"), ft.Text("Entregado", size=12, color="#FFFFFF")]),
                        bgcolor=COLOR_INFO,
                        on_click=make_delivered_handler(),
                        height=36,
                    )
                )

            card = ft.Container(
                content=ft.Column(
                    [
                        # Header
                        ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(f"MESA: {order.mesa_numero or 'LLEVAR'}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                        ft.Text(f"Comanda: {order.codigo}", size=11, color=COLOR_TEXT_MUTED),
                                    ],
                                    spacing=0,
                                ),
                                create_header_badge(badge_text, badge_bg, badge_color, icon=badge_icon),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.PERSON, size=12, color=COLOR_TEXT_MUTED),
                                ft.Text(f"Mozo: {order.usuario_nombre}", size=11, color=COLOR_TEXT_SECONDARY),
                                ft.Icon(ft.Icons.ACCESS_TIME, size=12, color=COLOR_TEXT_MUTED),
                                ft.Text(f"Hora: {order.creado_en.split(' ')[1] if order.creado_en and ' ' in order.creado_en else order.creado_en or ''}", size=11, color=COLOR_TEXT_SECONDARY),
                            ],
                            spacing=6,
                        ),
                        ft.Divider(color=COLOR_BORDER, height=10),
                        # Items
                        ft.Column(
                            item_widgets,
                            scroll=ft.ScrollMode.AUTO,
                            expand=True,
                            spacing=2,
                        ),
                        # Observations
                        ft.Container(
                            content=ft.Row(
                                [
                                    ft.Icon(ft.Icons.INFO_OUTLINE, size=14, color=COLOR_TEXT_MUTED),
                                    ft.Text(f"Obs: {order.notas}", size=11, color=COLOR_TEXT_MUTED, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                                ],
                                spacing=4,
                            ),
                            visible=bool(order.notas),
                            padding=ft.padding.symmetric(vertical=2),
                        ),
                        ft.Divider(color=COLOR_BORDER, height=10),
                        # Actions
                        ft.Row(
                            action_buttons,
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    ],
                    spacing=8,
                    expand=True,
                ),
                bgcolor=COLOR_SURFACE,
                border=ft.border.all(1.5, badge_color),
                border_radius=12,
                padding=14,
                width=300,
                height=380,
                shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color="#16000000", offset=ft.Offset(0, 4)),
            )
            order_cards.append(card)

        no_orders_placeholder = ft.Container(
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.SOUP_KITCHEN_ROUNDED, size=54, color=COLOR_TEXT_MUTED),
                    ft.Text("¡Cocina al día! No hay pedidos pendientes.", size=16, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                    ft.Text("Las nuevas comandas tomadas por los meseros aparecerán aquí en tiempo real.", size=12, color=COLOR_TEXT_MUTED),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            alignment=ft.alignment.center,
            padding=ft.padding.symmetric(vertical=80),
            expand=True,
        )

        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text("Pantalla de Cocina (KDS)", size=22, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                    ft.Text("Gestión de comandas y control de tiempos de preparación", size=13, color=COLOR_TEXT_SECONDARY),
                                ],
                                spacing=2,
                            ),
                            stat_cards,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(color=COLOR_BORDER, height=20),
                    filter_tabs,
                    ft.Container(
                        content=ft.Row(
                            order_cards,
                            wrap=True,
                            spacing=16,
                            run_spacing=16,
                            scroll=ft.ScrollMode.AUTO,
                        ) if order_cards else no_orders_placeholder,
                        expand=True,
                        padding=ft.padding.symmetric(vertical=10),
                    ),
                ],
                spacing=10,
                expand=True,
            ),
            padding=20,
            bgcolor=COLOR_BG_DARK,
            expand=True,
        )

    content_area.content = render_kds()
    return content_area
