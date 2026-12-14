from typing import Any, Callable, Optional
import flet as ft
import utils.flet_compat

# Paleta Cromática Profesional para Pollería & Restaurante Gourmet
COLOR_BG_DARK = "#121316"
COLOR_SURFACE = "#1C1E24"
COLOR_SURFACE_LIGHT = "#252830"
COLOR_BORDER = "#2E323D"
COLOR_PRIMARY = "#FF7A00"        # Naranja Fuego Brasa
COLOR_PRIMARY_HOVER = "#FF9100"
COLOR_PRIMARY_LIGHT = "#3D2411"
COLOR_SECONDARY = "#E53935"      # Rojo Brasero
COLOR_SUCCESS = "#10B981"        # Verde Esmeralda (Listo / Pagado / Libre)
COLOR_SUCCESS_BG = "#0D3323"
COLOR_WARNING = "#F59E0B"        # Ámbar Alerta (En Preparación / Cuenta Pedida)
COLOR_WARNING_BG = "#3D2C0D"
COLOR_DANGER = "#EF4444"         # Rojo Ocupado / Cancelado
COLOR_DANGER_BG = "#3B1414"
COLOR_INFO = "#38BDF8"           # Celeste Informativo
COLOR_INFO_BG = "#0F2838"

COLOR_TEXT_PRIMARY = "#F8FAFC"
COLOR_TEXT_SECONDARY = "#94A3B8"
COLOR_TEXT_MUTED = "#64748B"

# Constantes Ergonomía Táctil (Touch Guidelines)
TOUCH_TARGET_MIN_HEIGHT = 48
TOUCH_TARGET_LARGE_HEIGHT = 54
TOUCH_BORDER_RADIUS = 10


def create_header_badge(text: str, bg_color: str, text_color: str = "#FFFFFF", icon: str | None = None) -> ft.Container:
    """Creates a modern rounded badge with optional icon."""
    controls = []
    if icon:
        controls.append(ft.Icon(icon, size=14, color=text_color))
    controls.append(ft.Text(text, size=12, weight=ft.FontWeight.W_600, color=text_color))

    return ft.Container(
        content=ft.Row(controls, spacing=4, alignment=ft.MainAxisAlignment.CENTER),
        bgcolor=bg_color,
        border_radius=12,
        padding=ft.padding.symmetric(horizontal=10, vertical=4),
    )


def create_card_container(
    content: ft.Control,
    padding: int | ft.Padding = 16,
    bg_color: str = COLOR_SURFACE,
    border_color: str = COLOR_BORDER,
    border_radius: int = 12,
    expand: bool = False,
    width: float | None = None,
    height: float | None = None,
) -> ft.Container:
    """Standardized elevated card container with modern border and subtle shadow."""
    return ft.Container(
        content=content,
        padding=padding,
        bgcolor=bg_color,
        border=ft.border.all(1, border_color),
        border_radius=border_radius,
        expand=expand,
        width=width,
        height=height,
        shadow=ft.BoxShadow(
            spread_radius=1,
            blur_radius=10,
            color="#14000000",
            offset=ft.Offset(0, 4),
        ),
    )


def create_touch_button(
    text: str,
    icon: Optional[str] = None,
    on_click: Optional[Callable[[Any], None]] = None,
    bg_color: str = COLOR_PRIMARY,
    text_color: str = "#FFFFFF",
    height: int = TOUCH_TARGET_MIN_HEIGHT,
    expand: bool = False,
    tooltip: Optional[str] = None,
) -> ft.ElevatedButton:
    """Creates a touch-first ergonomic button with large target area and crisp feedback."""
    row_controls = []
    if icon:
        row_controls.append(ft.Icon(icon, size=18, color=text_color))
    row_controls.append(ft.Text(text, size=14, weight=ft.FontWeight.BOLD, color=text_color))

    return ft.ElevatedButton(
        content=ft.Row(row_controls, spacing=8, alignment=ft.MainAxisAlignment.CENTER),
        bgcolor=bg_color,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=TOUCH_BORDER_RADIUS),
            padding=ft.padding.symmetric(horizontal=16, vertical=12),
        ),
        height=height,
        expand=expand,
        on_click=on_click,
        tooltip=tooltip,
    )


def create_touch_numpad(
    target_field: ft.TextField,
    on_submit: Optional[Callable[[], None]] = None,
    include_dot: bool = True,
) -> ft.Container:
    """
    Builds a touch-optimized on-screen numeric keypad (Numpad)
    for fast finger input in order taking and cash collection.
    """
    def handle_digit(d: str):
        val = target_field.value or ""
        if d == "C":
            target_field.value = ""
        elif d == "⌫":
            target_field.value = val[:-1]
        elif d == ".":
            if "." not in val:
                target_field.value = (val or "0") + "."
        else:
            # If default is "0.00" or single "0", replace
            if val in ("0", "0.00", "0.0"):
                target_field.value = d
            else:
                target_field.value = val + d

        if target_field.on_change:
            target_field.on_change(None)
        if target_field.page:
            target_field.page.update()

    keys = [
        ["1", "2", "3"],
        ["4", "5", "6"],
        ["7", "8", "9"],
        ["." if include_dot else "00", "0", "⌫"],
    ]

    key_rows = []
    for row in keys:
        row_buttons = []
        for key in row:
            is_backspace = key == "⌫"
            btn_bg = COLOR_SURFACE_LIGHT if not is_backspace else COLOR_DANGER_BG
            text_color = COLOR_TEXT_PRIMARY if not is_backspace else COLOR_DANGER

            def make_click(k=key):
                return lambda _: handle_digit(k)

            btn = ft.Container(
                content=ft.Text(
                    key,
                    size=20,
                    weight=ft.FontWeight.BOLD,
                    color=text_color,
                    text_align=ft.TextAlign.CENTER,
                ),
                bgcolor=btn_bg,
                border=ft.border.all(1, COLOR_BORDER),
                border_radius=8,
                alignment=ft.alignment.center,
                height=52,
                expand=True,
                ink=True,
                on_click=make_click(),
            )
            row_buttons.append(btn)
        key_rows.append(ft.Row(row_buttons, spacing=6, expand=True))

    if on_submit:
        submit_btn = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.CHECK_CIRCLE, color="#FFFFFF", size=20),
                    ft.Text("ACEPTAR", size=14, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
            ),
            bgcolor=COLOR_SUCCESS,
            border_radius=8,
            height=50,
            alignment=ft.alignment.center,
            ink=True,
            on_click=lambda _: on_submit(),
        )
        key_rows.append(submit_btn)

    return ft.Container(
        content=ft.Column(key_rows, spacing=6, tight=True),
        bgcolor=COLOR_SURFACE,
        border=ft.border.all(1, COLOR_BORDER),
        border_radius=12,
        padding=10,
        width=250,
    )
