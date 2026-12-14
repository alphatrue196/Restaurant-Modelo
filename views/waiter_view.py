from typing import Any, Dict, List, Optional
import flet as ft
from controllers.app_state import AppState
from models.order import Order
from models.product import Category, Product
from models.table import Table, TableStatus
from services.order_service import (
    cancel_order,
    create_order,
    get_active_order_by_table,
    get_categories,
    get_products,
    get_tables,
)
from services.printer_service import format_kitchen_ticket
from views.theme import (
    COLOR_BG_DARK,
    COLOR_BORDER,
    COLOR_DANGER,
    COLOR_DANGER_BG,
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


def create_waiter_view(app_state: AppState) -> ft.Control:
    """Builds the waiter view: Table Map + Interactive Order Creator."""
    # State variables for this view
    current_mode = "MAP"  # 'MAP' or 'ORDER'
    selected_table: Optional[Table] = None
    cart_items: List[Dict[str, Any]] = []  # [{'product': Product, 'qty': int, 'notes': str}]
    selected_cat_id: Optional[int] = None
    search_query: str = ""

    # Containers to swap between Map and Order Builder
    main_container = ft.Container(expand=True)

    def refresh_view():
        if current_mode == "MAP":
            main_container.content = build_table_map()
        else:
            main_container.content = build_order_builder()
        app_state.page.update()

    def return_to_map(e=None):
        nonlocal current_mode
        current_mode = "MAP"
        refresh_view()

    def add_to_cart(prod: Product):
        for item in cart_items:
            if item["product"].id == prod.id:
                item["qty"] += 1
                refresh_view()
                return
        cart_items.append({"product": prod, "qty": 1, "notes": ""})
        refresh_view()

    def change_qty(index: int, delta: int):
        if 0 <= index < len(cart_items):
            cart_items[index]["qty"] += delta
            if cart_items[index]["qty"] <= 0:
                cart_items.pop(index)
            refresh_view()

    def remove_from_cart(index: int):
        if 0 <= index < len(cart_items):
            cart_items.pop(index)
            refresh_view()

    def update_item_notes(index: int, notes: str):
        if 0 <= index < len(cart_items):
            cart_items[index]["notes"] = notes

    # Event listener to update tables when orders change in cashier or kitchen
    def on_global_event(event_name: str, data: Any):
        if current_mode == "MAP":
            refresh_view()

    app_state.subscribe("order_created", on_global_event)
    app_state.subscribe("payment_completed", on_global_event)
    app_state.subscribe("kitchen_updated", on_global_event)

    # ----------------------------------------------------
    # 1. MAPA DE MESAS
    # ----------------------------------------------------
    def build_table_map() -> ft.Control:
        try:
            tables = get_tables()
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
                            on_click=lambda _: refresh_view(),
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

        # Stats counters
        total_tables = len(tables)
        free_tables = sum(1 for t in tables if t.is_free)
        occupied_tables = sum(1 for t in tables if t.is_occupied)

        stats_bar = ft.Row(
            [
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.TABLE_RESTAURANT, color=COLOR_PRIMARY, size=24),
                            ft.Column(
                                [
                                    ft.Text("Total Mesas", size=12, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(total_tables), size=18, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=12,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=10,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.CHECK_CIRCLE, color=COLOR_SUCCESS, size=24),
                            ft.Column(
                                [
                                    ft.Text("Mesas Libres", size=12, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(free_tables), size=18, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=12,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=10,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.PEOPLE_ALT, color=COLOR_DANGER, size=24),
                            ft.Column(
                                [
                                    ft.Text("Mesas Ocupadas", size=12, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(occupied_tables), size=18, weight=ft.FontWeight.BOLD, color=COLOR_DANGER),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=12,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=10,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
            ],
            spacing=16,
        )

        # Table cards grid
        table_cards = []
        for table in tables:
            is_free = table.is_free

            card_border = COLOR_SUCCESS if is_free else COLOR_DANGER
            card_bg = COLOR_SURFACE
            badge_bg = COLOR_SUCCESS_BG if is_free else COLOR_DANGER_BG
            badge_text = "LIBRE" if is_free else "OCUPADA"
            badge_color = COLOR_SUCCESS if is_free else COLOR_DANGER

            def handle_table_click(e, tbl=table):
                nonlocal selected_table, current_mode, cart_items
                selected_table = tbl
                cart_items = []
                current_mode = "ORDER"
                refresh_view()

            def view_active_order(e, tbl=table):
                show_active_order_dialog(tbl)

            actions = []
            if is_free:
                actions.append(
                    ft.ElevatedButton(
                        content=ft.Row(
                            [ft.Icon(ft.Icons.ADD_SHOPPING_CART, size=18, color="#FFFFFF"), ft.Text("Tomar Pedido", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF")],
                            spacing=8,
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                        bgcolor=COLOR_PRIMARY,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                        on_click=handle_table_click,
                        height=44,
                    )
                )
            else:
                actions.append(
                    ft.Row(
                        [
                            ft.OutlinedButton(
                                content=ft.Row([ft.Icon(ft.Icons.RECEIPT_LONG, size=15), ft.Text("Cuenta", size=12, weight=ft.FontWeight.W_600)]),
                                on_click=view_active_order,
                                height=44,
                                expand=True,
                            ),
                            ft.ElevatedButton(
                                content=ft.Row([ft.Icon(ft.Icons.ADD, size=16, color="#FFFFFF"), ft.Text("+ Plato", size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF")]),
                                bgcolor=COLOR_PRIMARY,
                                on_click=handle_table_click,
                                height=44,
                                expand=True,
                            ),
                        ],
                        spacing=6,
                        alignment=ft.MainAxisAlignment.CENTER,
                    )
                )

            card_content = ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(table.numero, size=16, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                            create_header_badge(badge_text, badge_bg, badge_color),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.LOCATION_ON, size=14, color=COLOR_TEXT_MUTED),
                            ft.Text(table.ubicacion, size=12, color=COLOR_TEXT_SECONDARY),
                            ft.Icon(ft.Icons.PEOPLE, size=14, color=COLOR_TEXT_MUTED),
                            ft.Text(f"{table.capacidad} pers.", size=12, color=COLOR_TEXT_SECONDARY),
                        ],
                        spacing=6,
                    ),
                    ft.Divider(color=COLOR_BORDER, height=12),
                    ft.Row(
                        [
                            ft.Text("Total Actual:", size=12, color=COLOR_TEXT_MUTED),
                            ft.Text(
                                f"S/ {table.total_acumulado:.2f}",
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=COLOR_SUCCESS if table.total_acumulado > 0 else COLOR_TEXT_MUTED,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(margin=ft.margin.only(top=4), content=actions[0]),
                ],
                spacing=8,
            )

            card = ft.Container(
                content=card_content,
                bgcolor=card_bg,
                border=ft.border.all(1.5, card_border),
                border_radius=12,
                padding=16,
                width=245,
                shadow=ft.BoxShadow(spread_radius=1, blur_radius=8, color="#12000000", offset=ft.Offset(0, 3)),
                ink=True,
                on_click=handle_table_click,
            )
            table_cards.append(card)

        grid = ft.Row(
            table_cards,
            wrap=True,
            spacing=16,
            run_spacing=16,
            alignment=ft.MainAxisAlignment.START,
        )

        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text("Plano de Mesas & Salones", size=22, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                    ft.Text("Seleccione una mesa disponible para abrir comanda o gestionar cuenta", size=13, color=COLOR_TEXT_SECONDARY),
                                ],
                                spacing=2,
                            ),
                            stats_bar,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(color=COLOR_BORDER, height=20),
                    ft.Container(
                        content=grid,
                        padding=ft.padding.symmetric(vertical=10),
                    ),
                ],
                scroll=ft.ScrollMode.AUTO,
                spacing=10,
                expand=True,
            ),
            padding=20,
            bgcolor=COLOR_BG_DARK,
            expand=True,
        )

    # ----------------------------------------------------
    # 2. DIALOGO VER PEDIDO ACTIVO DE MESA OCUPADA
    # ----------------------------------------------------
    def show_active_order_dialog(table: Table):
        order = get_active_order_by_table(table.id)
        if not order:
            app_state.show_snackbar("No se encontró pedido activo para esta mesa.", is_error=True)
            return

        items_rows = []
        for it in order.items:
            items_rows.append(
                ft.Row(
                    [
                        ft.Text(f"{it.cantidad}x", size=13, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY),
                        ft.Column(
                            [
                                ft.Text(it.nombre_producto, size=13, weight=ft.FontWeight.W_500, color=COLOR_TEXT_PRIMARY),
                                ft.Text(it.notas_item or "Sin notas", size=11, color=COLOR_TEXT_MUTED) if it.notas_item else ft.Container(),
                            ],
                            spacing=0,
                            expand=True,
                        ),
                        ft.Text(f"S/ {it.subtotal:.2f}", size=13, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            )

        def handle_cancel_active_order(e):
            try:
                cancel_order(order.id)
                app_state.emit("order_created", None)
                app_state.show_snackbar(f"Pedido {order.codigo} cancelado y {table.numero} liberada con éxito.", is_success=True)
                app_state.close_dialog()
                refresh_view()
            except Exception as ex:
                app_state.show_snackbar(f"Error al cancelar pedido: {ex}", is_error=True)

        dialog = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.RECEIPT_LONG, color=COLOR_PRIMARY),
                    ft.Text(f"Cuenta Activa: {table.numero}", weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                ],
                spacing=8,
            ),
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(f"Código: {order.codigo} | Mozo: {order.usuario_nombre}", size=12, color=COLOR_TEXT_SECONDARY),
                        ft.Text(f"Estado Cocina: {order.estado_cocina.value}", size=12, color=COLOR_WARNING),
                        ft.Divider(color=COLOR_BORDER),
                        ft.Column(items_rows, spacing=8, scroll=ft.ScrollMode.AUTO, height=220),
                        ft.Divider(color=COLOR_BORDER),
                        ft.Row(
                            [
                                ft.Text("TOTAL CUENTA:", size=15, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                ft.Text(f"S/ {order.total:.2f}", size=18, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    ],
                    tight=True,
                    width=420,
                ),
            ),
            actions=[
                ft.Row(
                    [
                        ft.ElevatedButton(
                            content=ft.Row([ft.Icon(ft.Icons.CANCEL_OUTLINED, size=15, color="#FFFFFF"), ft.Text("Cancelar Pedido", size=12, color="#FFFFFF")]),
                            bgcolor=COLOR_DANGER,
                            on_click=handle_cancel_active_order,
                        ),
                        ft.TextButton("Cerrar", on_click=lambda _: app_state.close_dialog()),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            bgcolor=COLOR_SURFACE,
        )
        app_state.show_dialog(dialog)

    # ----------------------------------------------------
    # 3. CONSTRUCTOR DE COMANDA / PEDIDO (ORDER BUILDER)
    # ----------------------------------------------------
    def build_order_builder() -> ft.Control:
        nonlocal selected_cat_id, search_query
        try:
            categories = get_categories()
            all_products = get_products(selected_cat_id)
        except Exception as ex:
            return ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.WIFI_OFF_ROUNDED, size=56, color=COLOR_DANGER),
                        ft.Text("Error al Cargar Catálogo desde el Servidor", size=18, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                        ft.Text(f"No se pudo comunicar con el Servidor LAN: {ex}", size=13, color=COLOR_TEXT_SECONDARY, text_align=ft.TextAlign.CENTER),
                        ft.Row(
                            [
                                ft.OutlinedButton("Volver a Mesas", on_click=return_to_map),
                                ft.ElevatedButton(
                                    content=ft.Row([ft.Icon(ft.Icons.REFRESH), ft.Text("Reintentar")]),
                                    bgcolor=COLOR_PRIMARY,
                                    on_click=lambda _: refresh_view(),
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=12,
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

        # Filter products by search query
        if search_query:
            filtered_products = [
                p for p in all_products if search_query.lower() in p.nombre.lower() or (p.descripcion and search_query.lower() in p.descripcion.lower())
            ]
        else:
            filtered_products = all_products

        # Category Buttons
        cat_buttons = []
        is_all = selected_cat_id is None
        cat_buttons.append(
            ft.Container(
                content=ft.Text("Todas las Categorías", size=13, color="#FFFFFF" if is_all else COLOR_TEXT_SECONDARY, weight=ft.FontWeight.BOLD if is_all else ft.FontWeight.NORMAL),
                bgcolor=COLOR_PRIMARY if is_all else COLOR_SURFACE_LIGHT,
                border_radius=10,
                padding=ft.padding.symmetric(horizontal=16, vertical=12),
                border=ft.border.all(1, COLOR_PRIMARY if is_all else COLOR_BORDER),
                ink=True,
                on_click=lambda _: set_category(None),
            )
        )
        for cat in categories:
            is_active = selected_cat_id == cat.id

            def make_cat_handler(cid=cat.id):
                return lambda _: set_category(cid)

            cat_buttons.append(
                ft.Container(
                    content=ft.Text(cat.nombre, size=13, color="#FFFFFF" if is_active else COLOR_TEXT_SECONDARY, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL),
                    bgcolor=COLOR_PRIMARY if is_active else COLOR_SURFACE_LIGHT,
                    border_radius=10,
                    padding=ft.padding.symmetric(horizontal=16, vertical=12),
                    border=ft.border.all(1, COLOR_PRIMARY if is_active else COLOR_BORDER),
                    ink=True,
                    on_click=make_cat_handler(),
                )
            )

        def set_category(cid: Optional[int]):
            nonlocal selected_cat_id
            selected_cat_id = cid
            refresh_view()

        def handle_search(e):
            nonlocal search_query
            search_query = e.control.value.strip()
            refresh_view()

        search_box = ft.TextField(
            hint_text="Buscar plato o bebida (ej. pollo, chaufa, chicha)...",
            prefix_icon=ft.Icons.SEARCH,
            border_color=COLOR_BORDER,
            focused_border_color=COLOR_PRIMARY,
            text_style=ft.TextStyle(color=COLOR_TEXT_PRIMARY, size=13),
            bgcolor=COLOR_SURFACE_LIGHT,
            border_radius=8,
            height=44,
            content_padding=ft.padding.symmetric(horizontal=12, vertical=10),
            on_change=handle_search,
            value=search_query,
            expand=True,
        )

        # Products grid
        product_cards = []
        for prod in filtered_products:
            def make_add_handler(p=prod):
                return lambda _: add_to_cart(p)

            p_card = ft.Container(
                content=ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.RESTAURANT, color=COLOR_PRIMARY, size=22),
                                ft.Text(f"S/ {prod.precio:.2f}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Text(prod.nombre, size=14, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(prod.descripcion or "", size=11, color=COLOR_TEXT_MUTED, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Container(
                            content=ft.ElevatedButton(
                                content=ft.Row([ft.Icon(ft.Icons.ADD_SHOPPING_CART, size=16, color="#FFFFFF"), ft.Text("Agregar", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF")], alignment=ft.MainAxisAlignment.CENTER),
                                bgcolor=COLOR_PRIMARY,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                                on_click=make_add_handler(),
                                height=40,
                            ),
                            margin=ft.margin.only(top=4),
                        ),
                    ],
                    spacing=4,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                bgcolor=COLOR_SURFACE,
                border=ft.border.all(1, COLOR_BORDER),
                border_radius=12,
                padding=12,
                width=205,
                height=165,
                ink=True,
                on_click=make_add_handler(),
                shadow=ft.BoxShadow(spread_radius=1, blur_radius=6, color="#10000000", offset=ft.Offset(0, 2)),
            )
            product_cards.append(p_card)

        # Right Cart Panel
        cart_rows = []
        subtotal = 0.0
        for idx, item in enumerate(cart_items):
            prod: Product = item["product"]
            qty = item["qty"]
            item_sub = prod.precio * qty
            subtotal += item_sub

            def make_inc_handler(i=idx):
                return lambda _: change_qty(i, 1)

            def make_dec_handler(i=idx):
                return lambda _: change_qty(i, -1)

            def make_remove_handler(i=idx):
                return lambda _: remove_from_cart(i)

            def make_notes_change(i=idx):
                return lambda e: update_item_notes(i, e.control.value)

            note_field = ft.TextField(
                hint_text="Instrucción (ej. pecho, papas doradas)...",
                value=item.get("notes", ""),
                border_color=COLOR_BORDER,
                text_style=ft.TextStyle(size=11, color=COLOR_TEXT_PRIMARY),
                bgcolor=COLOR_SURFACE_LIGHT,
                height=34,
                content_padding=ft.padding.symmetric(horizontal=8, vertical=4),
                border_radius=6,
                on_change=make_notes_change(),
            )

            cart_rows.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Text(prod.nombre, size=13, weight=ft.FontWeight.W_600, color=COLOR_TEXT_PRIMARY, expand=True),
                                    ft.Text(f"S/ {item_sub:.2f}", size=13, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                                    ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=COLOR_SECONDARY, icon_size=20, tooltip="Quitar de la comanda", on_click=make_remove_handler()),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.Row(
                                [
                                    ft.Container(
                                        content=ft.Icon(ft.Icons.REMOVE, size=18, color=COLOR_TEXT_PRIMARY),
                                        bgcolor=COLOR_SURFACE,
                                        border=ft.border.all(1, COLOR_BORDER),
                                        border_radius=8,
                                        width=38,
                                        height=38,
                                        alignment=ft.alignment.center,
                                        ink=True,
                                        on_click=make_dec_handler(),
                                    ),
                                    ft.Container(
                                        content=ft.Text(str(qty), size=15, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                        padding=ft.padding.symmetric(horizontal=8),
                                    ),
                                    ft.Container(
                                        content=ft.Icon(ft.Icons.ADD, size=18, color="#FFFFFF"),
                                        bgcolor=COLOR_PRIMARY,
                                        border_radius=8,
                                        width=38,
                                        height=38,
                                        alignment=ft.alignment.center,
                                        ink=True,
                                        on_click=make_inc_handler(),
                                    ),
                                    ft.Container(content=note_field, expand=True, margin=ft.margin.only(left=8)),
                                ],
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        ],
                        spacing=6,
                    ),
                    bgcolor=COLOR_SURFACE_LIGHT,
                    padding=10,
                    border_radius=8,
                    border=ft.border.all(1, COLOR_BORDER),
                )
            )

        igv = round(subtotal * 0.18, 2)
        total = round(subtotal, 2)

        order_notes_field = ft.TextField(
            label="Observaciones generales para cocina",
            hint_text="Ej: Servir todo al mismo tiempo / Cliente alérgico a maní",
            border_color=COLOR_BORDER,
            focused_border_color=COLOR_PRIMARY,
            text_style=ft.TextStyle(size=12, color=COLOR_TEXT_PRIMARY),
            bgcolor=COLOR_SURFACE_LIGHT,
            multiline=True,
            min_lines=2,
            max_lines=3,
            border_radius=8,
        )

        def handle_clear_cart(e):
            cart_items.clear()
            app_state.show_snackbar("Comanda vaciada.", is_success=True)
            refresh_view()

        def handle_send_order(e):
            nonlocal current_mode, cart_items
            if not cart_items:
                app_state.show_snackbar("Agregue al menos un plato a la comanda antes de enviar.", is_error=True)
                return

            if not selected_table:
                app_state.show_snackbar("Seleccione una mesa válida.", is_error=True)
                return

            try:
                formatted_items = [
                    {
                        "producto_id": it["product"].id,
                        "cantidad": it["qty"],
                        "precio": it["product"].precio,
                        "notas": it.get("notes", ""),
                    }
                    for it in cart_items
                ]
                user_id = app_state.current_user.id if app_state.current_user else 1
                notas_gen = order_notes_field.value or ""

                new_order = create_order(
                    mesa_id=selected_table.id,
                    usuario_id=user_id,
                    cart_items=formatted_items,
                    notas=notas_gen,
                )

                # Simulate kitchen ticket print
                ticket_str = format_kitchen_ticket(new_order)

                app_state.emit("order_created", new_order)
                app_state.show_snackbar(
                    f"¡Comanda {new_order.codigo} enviada con éxito a Cocina!",
                    is_success=True,
                )

                # Return to table map
                cart_items = []
                current_mode = "MAP"
                refresh_view()

            except Exception as ex:
                app_state.show_snackbar(f"Error al enviar comanda: {ex}", is_error=True)

        cart_panel = ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Row(
                                [
                                    ft.Icon(ft.Icons.SHOPPING_BAG_ROUNDED, color=COLOR_PRIMARY, size=20),
                                    ft.Text("Comanda Actual", size=16, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                ],
                                spacing=8,
                            ),
                            ft.TextButton(
                                content=ft.Row([ft.Icon(ft.Icons.DELETE_SWEEP, size=15, color=COLOR_SECONDARY), ft.Text("Vaciar", size=11, color=COLOR_SECONDARY)]),
                                on_click=handle_clear_cart,
                                tooltip="Vaciar toda la comanda",
                            ) if cart_items else ft.Container(),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(f"Mesa: {selected_table.numero if selected_table else 'N/A'}", size=12, color=COLOR_TEXT_MUTED),
                    ft.Divider(color=COLOR_BORDER, height=10),
                    ft.Column(
                        cart_rows if cart_rows else [
                            ft.Container(
                                content=ft.Column(
                                    [
                                        ft.Icon(ft.Icons.SHOPPING_CART_OUTLINED, size=40, color=COLOR_TEXT_MUTED),
                                        ft.Text("La comanda está vacía.", size=12, color=COLOR_TEXT_MUTED),
                                        ft.Text("Seleccione platos del menú para añadir.", size=11, color=COLOR_TEXT_MUTED),
                                    ],
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=4,
                                ),
                                padding=ft.padding.symmetric(vertical=40),
                                alignment=ft.alignment.center,
                            )
                        ],
                        scroll=ft.ScrollMode.AUTO,
                        expand=True,
                        spacing=8,
                    ),
                    order_notes_field,
                    ft.Divider(color=COLOR_BORDER, height=12),
                    ft.Row(
                        [
                            ft.Text("Subtotal:", size=13, color=COLOR_TEXT_SECONDARY),
                            ft.Text(f"S/ {(total - igv):.2f}", size=13, color=COLOR_TEXT_SECONDARY),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Text("I.G.V. (18% inc):", size=13, color=COLOR_TEXT_SECONDARY),
                            ft.Text(f"S/ {igv:.2f}", size=13, color=COLOR_TEXT_SECONDARY),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Text("TOTAL A PAGAR:", size=16, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                            ft.Text(f"S/ {total:.2f}", size=18, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.OutlinedButton(
                                content=ft.Row([ft.Icon(ft.Icons.ARROW_BACK, size=16), ft.Text("Cancelar", size=13, weight=ft.FontWeight.W_600)]),
                                on_click=return_to_map,
                                height=52,
                            ),
                            ft.ElevatedButton(
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.SEND_ROUNDED, color="#FFFFFF", size=20),
                                        ft.Text("ENVIAR A COCINA", weight=ft.FontWeight.BOLD, color="#FFFFFF", size=14),
                                    ],
                                    alignment=ft.MainAxisAlignment.CENTER,
                                ),
                                bgcolor=COLOR_PRIMARY,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=10),
                                    overlay_color=COLOR_PRIMARY_HOVER,
                                ),
                                height=52,
                                on_click=handle_send_order,
                                expand=True,
                            ),
                        ],
                        spacing=8,
                    ),
                ],
                spacing=10,
                expand=True,
            ),
            bgcolor=COLOR_SURFACE,
            border=ft.border.all(1, COLOR_BORDER),
            border_radius=12,
            padding=16,
            width=360,
        )

        top_bar = ft.Row(
            [
                ft.OutlinedButton(
                    content=ft.Row([ft.Icon(ft.Icons.ARROW_BACK, size=18), ft.Text("Volver al Plano de Mesas", size=13, weight=ft.FontWeight.W_600)]),
                    on_click=return_to_map,
                    height=44,
                ),
                ft.Row(
                    [
                        ft.Text("Mesa Seleccionada:", size=14, color=COLOR_TEXT_SECONDARY),
                        create_header_badge(selected_table.numero if selected_table else "", COLOR_PRIMARY),
                        ft.Text(f"({selected_table.ubicacion if selected_table else ''})", size=13, color=COLOR_TEXT_MUTED),
                    ],
                    spacing=8,
                ),
                ft.Container(content=search_box, width=320),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        return ft.Container(
            content=ft.Column(
                [
                    top_bar,
                    ft.Row(cat_buttons, scroll=ft.ScrollMode.AUTO),
                    ft.Divider(color=COLOR_BORDER, height=10),
                    ft.Row(
                        [
                            # Left menu dishes list
                            ft.Container(
                                content=ft.Row(
                                    product_cards,
                                    wrap=True,
                                    spacing=12,
                                    run_spacing=12,
                                    scroll=ft.ScrollMode.AUTO,
                                ),
                                expand=True,
                            ),
                            # Right cart panel
                            cart_panel,
                        ],
                        expand=True,
                        spacing=16,
                    ),
                ],
                spacing=12,
                expand=True,
            ),
            padding=20,
            bgcolor=COLOR_BG_DARK,
            expand=True,
        )

    # Initial view load
    main_container.content = build_table_map()
    return main_container
