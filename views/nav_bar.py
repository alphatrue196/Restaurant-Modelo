from typing import Callable, Optional
import flet as ft
from controllers.app_state import AppState
from utils.config import get_local_lan_ip, save_config
from views.theme import (
    COLOR_BORDER,
    COLOR_DANGER,
    COLOR_DANGER_BG,
    COLOR_INFO,
    COLOR_INFO_BG,
    COLOR_PRIMARY,
    COLOR_PRIMARY_LIGHT,
    COLOR_SECONDARY,
    COLOR_SUCCESS,
    COLOR_SUCCESS_BG,
    COLOR_SURFACE,
    COLOR_SURFACE_LIGHT,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    COLOR_WARNING,
    create_header_badge,
)


def show_network_settings_modal(app_state: AppState):
    """Modal dialog allowing configuration of multi-PC LAN role (Standalone / Server / Client)."""
    cfg = app_state.config.copy()
    current_mode = cfg.get("app_mode", "standalone")
    local_ip = get_local_lan_ip()

    mode_dropdown = ft.Dropdown(
        label="Modo de Operación en Red Local",
        value=current_mode,
        options=[
            ft.dropdown.Option("standalone", "1. Modo Local (1 sola PC - Monousuario)"),
            ft.dropdown.Option("server", "2. Servidor Central LAN (Aloja Base de Datos)"),
            ft.dropdown.Option("client", "3. Terminal Cliente (Conecta a otra PC Servidor)"),
        ],
        border_color=COLOR_BORDER,
        bgcolor=COLOR_SURFACE_LIGHT,
        border_radius=8,
    )

    server_ip_field = ft.TextField(
        label="IP del Servidor Central",
        value=cfg.get("server_host", local_ip),
        border_color=COLOR_BORDER,
        bgcolor=COLOR_SURFACE_LIGHT,
        border_radius=8,
        hint_text="Ej. 192.168.1.50",
    )

    server_port_field = ft.TextField(
        label="Puerto de Red",
        value=str(cfg.get("server_port", 8000)),
        border_color=COLOR_BORDER,
        bgcolor=COLOR_SURFACE_LIGHT,
        border_radius=8,
        width=120,
    )

    terminal_name_field = ft.TextField(
        label="Nombre de esta Terminal / PC",
        value=cfg.get("terminal_name", "CAJA-01"),
        border_color=COLOR_BORDER,
        bgcolor=COLOR_SURFACE_LIGHT,
        border_radius=8,
    )

    info_container = ft.Container()

    def update_info_text():
        selected = mode_dropdown.value
        if selected == "server":
            info_container.content = ft.Container(
                content=ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.ROUTER_ROUNDED, color=COLOR_SUCCESS, size=22),
                                ft.Text("Configuración de Servidor Central", size=14, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                            ],
                            spacing=8,
                        ),
                        ft.Text(f"Esta computadora alojará la base de datos central.", size=12, color=COLOR_TEXT_PRIMARY),
                        ft.Text(f"IP Local de esta PC: {local_ip}", size=13, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARY),
                        ft.Text(f"Las otras PCs clientes deben conectarse indicando esta IP: {local_ip}:{server_port_field.value}", size=11, color=COLOR_TEXT_SECONDARY),
                    ],
                    spacing=4,
                ),
                bgcolor=COLOR_SUCCESS_BG,
                padding=12,
                border_radius=8,
                border=ft.border.all(1, COLOR_SUCCESS),
            )
            server_ip_field.disabled = True
        elif selected == "client":
            info_container.content = ft.Container(
                content=ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.CONNECT_WITHOUT_CONTACT, color=COLOR_INFO, size=22),
                                ft.Text("Configuración de Terminal Cliente", size=14, weight=ft.FontWeight.BOLD, color=COLOR_INFO),
                            ],
                            spacing=8,
                        ),
                        ft.Text("Esta PC se conectará a la PC Servidor en la misma red Wi-Fi o cableada.", size=12, color=COLOR_TEXT_PRIMARY),
                        ft.Text("Ingresa la IP de la PC donde está instalado el Servidor central.", size=11, color=COLOR_TEXT_SECONDARY),
                    ],
                    spacing=4,
                ),
                bgcolor=COLOR_INFO_BG,
                padding=12,
                border_radius=8,
                border=ft.border.all(1, COLOR_INFO),
            )
            server_ip_field.disabled = False
        else:
            info_container.content = ft.Container(
                content=ft.Text("Modo estándar: la base de datos funciona localmente en esta sola PC sin red.", size=12, color=COLOR_TEXT_MUTED),
                padding=8,
            )
            server_ip_field.disabled = True
        app_state.page.update()

    mode_dropdown.on_change = lambda _: update_info_text()
    update_info_text()

    test_result_text = ft.Text("", size=12)

    def auto_discover(_):
        test_result_text.value = "🔍 Buscando Servidor Central en la red local..."
        test_result_text.color = COLOR_INFO
        app_state.page.update()

        try:
            test_port = int(server_port_field.value.strip() or 8000)
        except ValueError:
            test_port = 8000

        from utils.config import discover_lan_servers
        servers = discover_lan_servers(test_port)
        if servers:
            found_ip = servers[0]
            server_ip_field.value = found_ip
            test_result_text.value = f"✅ ¡Servidor detectado en {found_ip}:{test_port}!"
            test_result_text.color = COLOR_SUCCESS
        else:
            test_result_text.value = "ℹ️ No se detectó un servidor activo automáticamente. Ingrésalo manualmente."
            test_result_text.color = COLOR_TEXT_MUTED
        app_state.page.update()

    def test_connection(_):
        selected = mode_dropdown.value
        test_ip = server_ip_field.value.strip()
        try:
            test_port = int(server_port_field.value.strip() or 8000)
        except ValueError:
            test_port = 8000

        if selected == "client" and (test_ip == local_ip or test_ip in ("127.0.0.1", "localhost")):
            test_result_text.value = (
                f"⚠️ Estás indicando la IP de esta misma PC ({test_ip}). "
                f"En Modo Cliente debes indicar la IP de la OTRA PC donde pusiste el Servidor (ej. 192.168.1.39). "
                f"Haz clic en 'Buscar Servidor' para detectarla."
            )
            test_result_text.color = COLOR_WARNING
            app_state.page.update()
            return

        from services.network_client import NetworkClient
        target_host = "127.0.0.1" if selected == "server" else test_ip
        client = NetworkClient(f"http://{target_host}:{test_port}")
        is_up = client.is_server_reachable()
        if is_up:
            test_result_text.value = f"✅ ¡Conexión exitosa con el Servidor ({test_ip}:{test_port})!"
            test_result_text.color = COLOR_SUCCESS
        else:
            if selected == "server":
                test_result_text.value = "ℹ️ El servidor aún no está activo. Haz clic en 'Guardar y Aplicar' para iniciarlo en esta PC."
                test_result_text.color = COLOR_INFO
            else:
                test_result_text.value = f"❌ No se pudo conectar a {test_ip}:{test_port}. Verifica que la otra PC tenga el programa abierto en 'Modo Servidor'."
                test_result_text.color = COLOR_DANGER
        app_state.page.update()

    def save_and_apply(_):
        try:
            port_val = int(server_port_field.value.strip() or 8000)
        except ValueError:
            port_val = 8000

        selected_mode = mode_dropdown.value
        new_cfg = {
            "app_mode": selected_mode,
            "server_host": server_ip_field.value.strip(),
            "server_port": port_val,
            "terminal_name": terminal_name_field.value.strip() or "TERMINAL-01",
            "touch_friendly": True,
            "auto_reconnect": True,
        }
        app_state.update_network_config(new_cfg)
        app_state.close_dialog()
        if selected_mode == "server":
            app_state.show_snackbar(f"✅ Servidor Central activado en {local_ip}:{port_val}", is_success=True)
        elif selected_mode == "client":
            app_state.show_snackbar(f"✅ Conectado como Cliente al Servidor {server_ip_field.value.strip()}:{port_val}", is_success=True)
        else:
            app_state.show_snackbar("Configuración de red guardada en Modo Local.", is_success=True)

    dialog = ft.AlertDialog(
        title=ft.Row(
            [
                ft.Icon(ft.Icons.SETTINGS_ETHERNET, color=COLOR_PRIMARY, size=24),
                ft.Text("Configuración de Red Local (Multi-PC)", size=18, weight=ft.FontWeight.BOLD),
            ],
            spacing=8,
        ),
        content=ft.Container(
            content=ft.Column(
                [
                    mode_dropdown,
                    info_container,
                    ft.Row([server_ip_field, server_port_field], spacing=8),
                    terminal_name_field,
                    ft.Row(
                        [
                            ft.OutlinedButton(
                                content=ft.Row([ft.Icon(ft.Icons.WIFI_FIND, size=16), ft.Text("Probar Conexión", size=12)]),
                                on_click=test_connection,
                                height=40,
                            ),
                            ft.OutlinedButton(
                                content=ft.Row([ft.Icon(ft.Icons.SEARCH, size=16), ft.Text("Buscar Servidor", size=12)]),
                                on_click=auto_discover,
                                height=40,
                            ),
                        ],
                        spacing=8,
                    ),
                    test_result_text,
                ],
                spacing=12,
                tight=True,
                width=480,
            ),
        ),
        actions=[
            ft.Row(
                [
                    ft.TextButton("Cancelar", on_click=lambda _: app_state.close_dialog()),
                    ft.ElevatedButton(
                        content=ft.Row([ft.Icon(ft.Icons.SAVE, size=16, color="#FFFFFF"), ft.Text("Guardar y Aplicar", color="#FFFFFF", size=13)]),
                        bgcolor=COLOR_PRIMARY,
                        on_click=save_and_apply,
                        height=42,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        ],
        bgcolor=COLOR_SURFACE,
    )
    app_state.show_dialog(dialog)


def create_navigation_header(
    app_state: AppState,
    current_route: str,
    on_route_change: Callable[[str], None],
) -> ft.Container:
    """Builds the persistent desktop top navigation bar with network status indicator and touch-sized buttons."""
    user = app_state.current_user
    cfg = app_state.config
    app_mode = cfg.get("app_mode", "standalone")

    # Role-based tab definitions
    tabs_data = []
    if user:
        if user.is_waiter:
            tabs_data.append(("waiter", "Mesas y Pedidos", ft.Icons.RESTAURANT_MENU_ROUNDED))
        if user.is_kitchen:
            tabs_data.append(("kitchen", "Cocina KDS", ft.Icons.SOUP_KITCHEN_ROUNDED))
        if user.is_cashier:
            tabs_data.append(("cashier", "Caja y Facturación", ft.Icons.POINT_OF_SALE_ROUNDED))
        if user.is_admin:
            tabs_data.append(("admin", "Gestión de Usuarios", ft.Icons.ADMIN_PANEL_SETTINGS_ROUNDED))

    nav_buttons = []
    for route_key, label, icon in tabs_data:
        is_active = current_route == route_key

        btn_bg = COLOR_PRIMARY if is_active else COLOR_SURFACE_LIGHT
        text_color = "#FFFFFF" if is_active else COLOR_TEXT_SECONDARY
        icon_color = "#FFFFFF" if is_active else COLOR_TEXT_MUTED

        def make_click_handler(r=route_key):
            return lambda _: on_route_change(r)

        btn = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(icon, size=20, color=icon_color),
                    ft.Text(label, size=13, weight=ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL, color=text_color),
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            bgcolor=btn_bg,
            border_radius=8,
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            on_click=make_click_handler(),
            ink=True,
            border=ft.border.all(1, COLOR_PRIMARY if is_active else COLOR_BORDER),
            height=44,
        )
        nav_buttons.append(btn)

    # Multi-PC Network Status Badge
    local_lan_ip = get_local_lan_ip()
    if app_mode == "server":
        net_icon = ft.Icons.ROUTER
        net_text = f"Servidor LAN ({local_lan_ip}:{cfg.get('server_port', 8000)})"
        net_color = COLOR_SUCCESS
        net_bg = COLOR_SUCCESS_BG
    elif app_mode == "client":
        if app_state.is_network_connected:
            net_icon = ft.Icons.CLOUD_DONE
            net_text = f"Conectado: {cfg.get('server_host')}"
            net_color = COLOR_INFO
            net_bg = COLOR_INFO_BG
        else:
            net_icon = ft.Icons.CLOUD_OFF
            net_text = "Reconectando al Servidor..."
            net_color = COLOR_DANGER
            net_bg = COLOR_DANGER_BG
    else:
        net_icon = ft.Icons.DESKTOP_WINDOWS
        net_text = "Modo Local"
        net_color = COLOR_TEXT_MUTED
        net_bg = COLOR_SURFACE_LIGHT

    network_badge = ft.Container(
        content=ft.Row(
            [
                ft.Icon(net_icon, size=16, color=net_color),
                ft.Text(net_text, size=11, weight=ft.FontWeight.W_600, color=net_color),
                ft.Icon(ft.Icons.SETTINGS, size=14, color=COLOR_TEXT_MUTED),
            ],
            spacing=6,
        ),
        bgcolor=net_bg,
        border_radius=8,
        border=ft.border.all(1, net_color),
        padding=ft.padding.symmetric(horizontal=10, vertical=6),
        on_click=lambda _: show_network_settings_modal(app_state),
        tooltip="Click para configurar modo Multi-PC en Red Local",
        ink=True,
    )

    # User profile widget
    user_badge = ft.Container()
    if user:
        role_colors = {
            "Administrador": "#9333EA",
            "Cajero": "#0284C7",
            "Mesero": "#10B981",
            "Cocinero": "#F59E0B",
        }
        badge_bg = role_colors.get(user.rol_nombre, "#4B5563")

        user_badge = ft.Row(
            [
                network_badge,
                ft.CircleAvatar(
                    content=ft.Text(
                        user.nombre_completo[:2].upper(),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color="#FFFFFF",
                    ),
                    bgcolor=COLOR_PRIMARY,
                    radius=16,
                ),
                ft.Column(
                    [
                        ft.Text(
                            user.nombre_completo,
                            size=13,
                            weight=ft.FontWeight.W_600,
                            color=COLOR_TEXT_PRIMARY,
                        ),
                        create_header_badge(user.rol_nombre, badge_bg),
                    ],
                    spacing=2,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.IconButton(
                    icon=ft.Icons.LOGOUT_ROUNDED,
                    tooltip="Cerrar Sesión",
                    icon_color=COLOR_SECONDARY,
                    on_click=lambda _: app_state.logout(on_route_change),
                ),
            ],
            spacing=12,
            alignment=ft.MainAxisAlignment.END,
        )

    # Brand Title
    brand_logo = ft.Row(
        [
            ft.Container(
                content=ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, size=24, color=COLOR_PRIMARY),
                bgcolor=COLOR_PRIMARY_LIGHT,
                border_radius=8,
                padding=6,
            ),
            ft.Column(
                [
                    ft.Text(
                        "EL BRASERO CRIOLLO",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_TEXT_PRIMARY,
                        style=ft.TextStyle(letter_spacing=0.5),
                    ),
                    ft.Text(
                        "Sistema Multi-PC LAN",
                        size=10,
                        color=COLOR_TEXT_MUTED,
                    ),
                ],
                spacing=0,
            ),
        ],
        spacing=10,
        alignment=ft.MainAxisAlignment.START,
    )

    return ft.Container(
        content=ft.Row(
            [
                brand_logo,
                ft.Row(nav_buttons, spacing=8),
                user_badge,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=COLOR_SURFACE,
        border=ft.border.only(bottom=ft.BorderSide(1, COLOR_BORDER)),
        padding=ft.padding.symmetric(horizontal=20, vertical=10),
    )
