import os
import sys

# Ensure valid stdout/stderr in PyInstaller --noconsole mode and capture diagnostics
base_dir = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
log_file_path = os.path.join(base_dir, "elbrasero_runtime.log")

class ResilientWriter:
    def __init__(self, path):
        self._f = None
        self._path = path
    def write(self, s):
        try:
            if self._f is None:
                self._f = open(self._path, "a", encoding="utf-8", buffering=1)
            self._f.write(s)
        except Exception:
            pass
    def flush(self):
        try:
            if self._f:
                self._f.flush()
        except Exception:
            pass

if sys.stdout is None:
    sys.stdout = ResilientWriter(log_file_path)
if sys.stderr is None:
    sys.stderr = ResilientWriter(log_file_path)

import flet as ft
import utils.flet_compat
from controllers.app_state import AppState
from database.seed_data import seed_database
from views import (
    COLOR_BG_DARK,
    create_admin_view,
    create_cashier_view,
    create_kitchen_view,
    create_login_view,
    create_navigation_header,
    create_waiter_view,
)


def main(page: ft.Page):
    # Window and Page Configuration (Responsive Full Screen Adaptation)
    page.title = "El Brasero Criollo - Sistema de Gestión de Restaurantes y Pollerías"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = COLOR_BG_DARK
    page.padding = 0
    page.spacing = 0
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.vertical_alignment = ft.MainAxisAlignment.START
    # Initialize SQLite database with relational tables and seed data
    try:
        seed_database()
    except Exception as ex:
        print(f"Error inicializando base de datos: {ex}", file=sys.stderr)

    # Initialize State Controller
    app_state = AppState(page)

    def handle_window_event(e):
        if getattr(e, "data", "") == "close":
            app_state.shutdown()

    try:
        page.window.on_event = handle_window_event
    except Exception:
        pass

    # Root Layout Container with Full Horizontal Stretch
    root_container = ft.Column(expand=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    page.add(root_container)

    def navigate_to(route_name: str):
        app_state.current_route = route_name
        render_current_view()

    def render_current_view():
        root_container.controls.clear()

        # If user is not logged in, enforce login view
        if not app_state.current_user:
            login_screen = create_login_view(app_state, on_login_success=navigate_to)
            root_container.controls.append(login_screen)
            page.update()
            return

        # If logged in, display persistent Header + Selected View
        header = create_navigation_header(
            app_state=app_state,
            current_route=app_state.current_route,
            on_route_change=navigate_to,
        )
        root_container.controls.append(header)

        # Route matching with role authorization
        user = app_state.current_user
        route = app_state.current_route

        # Role fallback
        if route == "admin" and not user.is_admin:
            route = "waiter" if user.is_waiter else ("kitchen" if user.is_kitchen else "cashier")

        if route == "waiter":
            view_control = create_waiter_view(app_state)
        elif route == "kitchen":
            view_control = create_kitchen_view(app_state)
        elif route == "cashier":
            view_control = create_cashier_view(app_state)
        elif route == "admin":
            view_control = create_admin_view(app_state)
        else:
            view_control = create_waiter_view(app_state)

        root_container.controls.append(view_control)
        page.update()

    # Initial Render (Login view)
    render_current_view()


if __name__ == "__main__":
    # Launch Desktop Application
    try:
        ft.run(main)
    except AttributeError:
        ft.app(target=main)
