from typing import Callable
import flet as ft
from controllers.app_state import AppState
from services.auth_service import authenticate_user
from views.theme import (
    COLOR_BG_DARK,
    COLOR_BORDER,
    COLOR_PRIMARY,
    COLOR_PRIMARY_HOVER,
    COLOR_SURFACE,
    COLOR_SURFACE_LIGHT,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
)


def create_login_view(app_state: AppState, on_login_success: Callable[[str], None]) -> ft.Control:
    """Builds the modern desktop login screen with demo credentials helpers."""
    username_field = ft.TextField(
        label="Usuario",
        hint_text="Ingrese su usuario (ej. admin)",
        prefix_icon=ft.Icons.PERSON_OUTLINE,
        border_color=COLOR_BORDER,
        focused_border_color=COLOR_PRIMARY,
        text_style=ft.TextStyle(color=COLOR_TEXT_PRIMARY, size=14),
        label_style=ft.TextStyle(color=COLOR_TEXT_SECONDARY),
        bgcolor=COLOR_SURFACE_LIGHT,
        border_radius=8,
        width=360,
    )

    password_field = ft.TextField(
        label="Contraseña",
        hint_text="Ingrese su contraseña",
        prefix_icon=ft.Icons.LOCK_OUTLINE,
        password=True,
        can_reveal_password=True,
        border_color=COLOR_BORDER,
        focused_border_color=COLOR_PRIMARY,
        text_style=ft.TextStyle(color=COLOR_TEXT_PRIMARY, size=14),
        label_style=ft.TextStyle(color=COLOR_TEXT_SECONDARY),
        bgcolor=COLOR_SURFACE_LIGHT,
        border_radius=8,
        width=360,
    )

    error_banner = ft.Text(
        "",
        color="#EF4444",
        size=13,
        weight=ft.FontWeight.W_500,
        visible=False,
        text_align=ft.TextAlign.CENTER,
    )

    def fill_demo(u: str, p: str):
        username_field.value = u
        password_field.value = p
        error_banner.visible = False
        app_state.page.update()

    def handle_login(e):
        u = username_field.value.strip() if username_field.value else ""
        p = password_field.value.strip() if password_field.value else ""

        if not u or not p:
            error_banner.value = "Por favor ingrese usuario y contraseña."
            error_banner.visible = True
            app_state.page.update()
            return

        try:
            user = authenticate_user(u, p)
            if not user:
                error_banner.value = "Credenciales incorrectas. Verifique usuario y contraseña."
                error_banner.visible = True
                app_state.page.update()
                return

            # Login success
            app_state.set_user(user)
            app_state.show_snackbar(
                f"¡Bienvenido(a), {user.nombre_completo}! ({user.rol_nombre})",
                is_success=True,
            )

            # Determine initial view based on role
            if user.is_waiter:
                on_login_success("waiter")
            elif user.is_kitchen:
                on_login_success("kitchen")
            elif user.is_cashier:
                on_login_success("cashier")
            else:
                on_login_success("admin")

        except ValueError as val_err:
            msg = str(val_err)
            if any(term in msg.lower() for term in ["timed out", "connect", "10061", "denegó", "refused"]):
                cfg = app_state.config
                h = cfg.get("server_host", "")
                p = cfg.get("server_port", 8000)
                error_banner.value = (
                    f"⚠️ No se pudo conectar al Servidor Central ({h}:{p}).\n\n"
                    "• Si estás en Modo Cliente, asegúrate de haber ingresado la IP de la OTRA PC (no la de esta misma computadora).\n"
                    "• Verifica que la otra PC tenga el programa abierto en 'Modo Servidor'.\n"
                    "• Haz clic en el botón inferior '⚙️ Configuración de Red' y presiona 'Buscar Servidor' para detectarla automáticamente."
                )
            else:
                error_banner.value = msg
            error_banner.visible = True
            app_state.page.update()
        except Exception as ex:
            error_banner.value = f"Error del sistema: {ex}"
            error_banner.visible = True
            app_state.page.update()

    # Allow Enter key to trigger login
    username_field.on_submit = handle_login
    password_field.on_submit = handle_login

    login_button = ft.ElevatedButton(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.LOGIN_ROUNDED, color="#FFFFFF", size=18),
                ft.Text("INGRESAR AL SISTEMA", weight=ft.FontWeight.BOLD, color="#FFFFFF", size=14),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=COLOR_PRIMARY,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=8),
            overlay_color=COLOR_PRIMARY_HOVER,
        ),
        width=360,
        height=48,
        on_click=handle_login,
    )

    demo_chips = ft.Column(
        [
            ft.Text("Acceso rápido con usuarios de prueba:", size=11, color=COLOR_TEXT_MUTED, weight=ft.FontWeight.W_500),
            ft.Row(
                [
                    ft.ActionChip(
                        label=ft.Text("Admin", size=11),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        on_click=lambda _: fill_demo("admin", "admin123"),
                    ),
                    ft.ActionChip(
                        label=ft.Text("Mesero", size=11),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        on_click=lambda _: fill_demo("mesero", "mozo123"),
                    ),
                    ft.ActionChip(
                        label=ft.Text("Cocina", size=11),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        on_click=lambda _: fill_demo("cocina", "cocina123"),
                    ),
                    ft.ActionChip(
                        label=ft.Text("Cajero", size=11),
                        bgcolor=COLOR_SURFACE_LIGHT,
                        on_click=lambda _: fill_demo("cajero", "caja123"),
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=6,
    )

    # Network Status & Configuration Button right on the Login Screen
    def get_network_info():
        mode = app_state.config.get("app_mode", "standalone")
        host = app_state.config.get("server_host", "127.0.0.1")
        port = app_state.config.get("server_port", 8000)
        if mode == "client":
            return (
                ft.Icons.WIFI_ROUNDED,
                f"Modo Cliente LAN (Servidor: {host}:{port})",
                "#38BDF8",
                "#0F2838",
            )
        elif mode == "server":
            return (
                ft.Icons.ROUTER_ROUNDED,
                f"Modo Servidor Central ({host}:{port})",
                "#10B981",
                "#0D3323",
            )
        else:
            return (
                ft.Icons.COMPUTER_ROUNDED,
                "Modo Local / Monopuesto (Sin Red)",
                "#94A3B8",
                "#252830",
            )

    net_icon, net_label, net_fg, net_bg = get_network_info()
    net_icon_control = ft.Icon(net_icon, size=15, color=net_fg)
    net_text_control = ft.Text(net_label, size=11, color=net_fg, weight=ft.FontWeight.W_500)

    def refresh_net_pill(*args):
        i, l, fg, bg = get_network_info()
        net_icon_control.name = i
        net_icon_control.color = fg
        net_text_control.value = l
        net_text_control.color = fg
        net_pill_container.bgcolor = bg
        net_pill_container.border = ft.border.all(1, fg)
        if app_state.page:
            app_state.page.update()

    app_state.subscribe("config_updated", refresh_net_pill)

    def open_net_modal(_):
        from views.nav_bar import show_network_settings_modal
        show_network_settings_modal(app_state)

    net_pill_container = ft.Container(
        content=ft.Row(
            [
                net_icon_control,
                net_text_control,
                ft.Icon(ft.Icons.SETTINGS, size=14, color=net_fg),
            ],
            spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=net_bg,
        border=ft.border.all(1, net_fg),
        border_radius=20,
        padding=ft.padding.symmetric(horizontal=12, vertical=8),
        tooltip="Clic para cambiar entre Modo Local, Servidor o configurar IP del Servidor",
        ink=True,
        on_click=open_net_modal,
    )

    card = ft.Container(
        content=ft.Column(
            [
                # Brand Logo & Title
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Container(
                                content=ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, size=48, color=COLOR_PRIMARY),
                                bgcolor=COLOR_SURFACE_LIGHT,
                                border_radius=50,
                                padding=12,
                                border=ft.border.all(2, COLOR_PRIMARY),
                            ),
                            ft.Text(
                                "EL BRASERO CRIOLLO",
                                size=24,
                                weight=ft.FontWeight.BOLD,
                                color=COLOR_TEXT_PRIMARY,
                                style=ft.TextStyle(letter_spacing=1.2),
                            ),
                            ft.Text(
                                "Sistema Integral para Restaurantes & Pollerías",
                                size=12,
                                color=COLOR_TEXT_SECONDARY,
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    margin=ft.margin.only(bottom=10),
                ),
                error_banner,
                username_field,
                password_field,
                login_button,
                ft.Divider(color=COLOR_BORDER, height=16),
                demo_chips,
                ft.Divider(color=COLOR_BORDER, height=14),
                net_pill_container,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
            tight=True,
        ),
        bgcolor=COLOR_SURFACE,
        border=ft.border.all(1, COLOR_BORDER),
        border_radius=16,
        padding=ft.padding.all(32),
        width=450,
        shadow=ft.BoxShadow(
            spread_radius=2,
            blur_radius=24,
            color="#30000000",
            offset=ft.Offset(0, 8),
        ),
    )

    return ft.Container(
        content=card,
        alignment=ft.alignment.center,
        expand=True,
        bgcolor=COLOR_BG_DARK,
    )
