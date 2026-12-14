from typing import Optional
import flet as ft
from controllers.app_state import AppState
from models.user import User
from services.auth_service import (
    create_user,
    get_all_users,
    get_roles,
    toggle_user_active,
    update_user,
)
from views.theme import (
    COLOR_BG_DARK,
    COLOR_BORDER,
    COLOR_DANGER,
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
    create_header_badge,
)


def create_admin_view(app_state: AppState) -> ft.Control:
    """Builds the User Administration Panel (CRUD, roles and account activation)."""
    view_container = ft.Container(expand=True)

    def refresh_users():
        view_container.content = build_admin_layout()
        app_state.page.update()

    def show_user_modal(existing_user: Optional[User] = None):
        is_edit = existing_user is not None
        roles = get_roles()

        username_field = ft.TextField(
            label="Nombre de Usuario (Login)",
            value=existing_user.username if is_edit else "",
            disabled=is_edit,  # Username cannot be changed once created
            border_color=COLOR_BORDER,
            focused_border_color=COLOR_PRIMARY,
            text_style=ft.TextStyle(color=COLOR_TEXT_PRIMARY, size=13),
            bgcolor=COLOR_SURFACE_LIGHT,
            border_radius=8,
        )

        fullname_field = ft.TextField(
            label="Nombre Completo del Colaborador",
            value=existing_user.nombre_completo if is_edit else "",
            border_color=COLOR_BORDER,
            focused_border_color=COLOR_PRIMARY,
            text_style=ft.TextStyle(color=COLOR_TEXT_PRIMARY, size=13),
            bgcolor=COLOR_SURFACE_LIGHT,
            border_radius=8,
        )

        role_options = [ft.dropdown.Option(key=str(r.id), text=r.nombre) for r in roles]
        default_role_id = str(existing_user.rol_id) if is_edit else (str(roles[0].id) if roles else "1")

        role_dropdown = ft.Dropdown(
            label="Rol de Acceso",
            options=role_options,
            value=default_role_id,
            border_color=COLOR_BORDER,
            focused_border_color=COLOR_PRIMARY,
            text_style=ft.TextStyle(color=COLOR_TEXT_PRIMARY, size=13),
            bgcolor=COLOR_SURFACE_LIGHT,
            border_radius=8,
        )

        password_field = ft.TextField(
            label="Contraseña" + (" (dejar en blanco para conservar actual)" if is_edit else ""),
            password=True,
            can_reveal_password=True,
            border_color=COLOR_BORDER,
            focused_border_color=COLOR_PRIMARY,
            text_style=ft.TextStyle(color=COLOR_TEXT_PRIMARY, size=13),
            bgcolor=COLOR_SURFACE_LIGHT,
            border_radius=8,
        )

        error_text = ft.Text("", color=COLOR_DANGER, size=12, visible=False)

        def handle_save(e):
            u_name = username_field.value.strip()
            f_name = fullname_field.value.strip()
            r_id = int(role_dropdown.value)
            pwd = password_field.value.strip() if password_field.value else ""

            if not f_name:
                error_text.value = "El nombre completo es obligatorio."
                error_text.visible = True
                app_state.page.update()
                return

            try:
                if is_edit:
                    update_user(existing_user.id, f_name, r_id, pwd if pwd else None)
                    app_state.show_snackbar(f"Usuario {existing_user.username} actualizado con éxito.", is_success=True)
                else:
                    if not u_name or not pwd:
                        error_text.value = "Usuario y contraseña son requeridos para nuevos registros."
                        error_text.visible = True
                        app_state.page.update()
                        return
                    create_user(u_name, f_name, pwd, r_id)
                    app_state.show_snackbar(f"Usuario {u_name} registrado correctamente.", is_success=True)

                app_state.close_dialog()
                refresh_users()

            except Exception as ex:
                error_text.value = f"Error al guardar: {ex}"
                error_text.visible = True
                app_state.page.update()

        dialog = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.PERSON_ADD if not is_edit else ft.Icons.EDIT, color=COLOR_PRIMARY),
                    ft.Text("Editar Usuario" if is_edit else "Registrar Nuevo Usuario", size=16, weight=ft.FontWeight.BOLD),
                ],
                spacing=8,
            ),
            content=ft.Container(
                content=ft.Column(
                    [
                        error_text,
                        username_field,
                        fullname_field,
                        role_dropdown,
                        password_field,
                    ],
                    tight=True,
                    spacing=12,
                    width=380,
                ),
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda _: app_state.close_dialog()),
                ft.ElevatedButton(
                    content=ft.Row([ft.Icon(ft.Icons.SAVE, size=16, color="#FFFFFF"), ft.Text("Guardar", color="#FFFFFF")]),
                    bgcolor=COLOR_PRIMARY,
                    on_click=handle_save,
                ),
            ],
            bgcolor=COLOR_SURFACE,
        )
        app_state.show_dialog(dialog)

    def toggle_active(user: User):
        if app_state.current_user and app_state.current_user.id == user.id:
            app_state.show_snackbar("No puede desactivar su propia cuenta de administrador activa.", is_error=True)
            return

        try:
            toggle_user_active(user.id, not user.activo)
            app_state.show_snackbar(
                f"Cuenta de {user.username} {'activada' if not user.activo else 'desactivada'}.",
                is_success=True,
            )
            refresh_users()
        except Exception as ex:
            app_state.show_snackbar(f"Error al cambiar estado: {ex}", is_error=True)

    def build_admin_layout() -> ft.Control:
        users = get_all_users()
        roles = get_roles()

        total_users = len(users)
        active_users = sum(1 for u in users if u.activo)

        stats_row = ft.Row(
            [
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.GROUP, color=COLOR_PRIMARY, size=24),
                            ft.Column(
                                [
                                    ft.Text("Total Usuarios", size=11, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(total_users), size=18, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=10,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.CHECK_CIRCLE, color=COLOR_SUCCESS, size=24),
                            ft.Column(
                                [
                                    ft.Text("Usuarios Activos", size=11, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(active_users), size=18, weight=ft.FontWeight.BOLD, color=COLOR_SUCCESS),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=10,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.SECURITY, color=COLOR_TEXT_MUTED, size=24),
                            ft.Column(
                                [
                                    ft.Text("Roles Definidos", size=11, color=COLOR_TEXT_SECONDARY),
                                    ft.Text(str(len(roles)), size=18, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=10,
                    ),
                    bgcolor=COLOR_SURFACE,
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    border_radius=8,
                    border=ft.border.all(1, COLOR_BORDER),
                ),
                ft.ElevatedButton(
                    content=ft.Row([ft.Icon(ft.Icons.PERSON_ADD, size=16, color="#FFFFFF"), ft.Text("Nuevo Usuario", color="#FFFFFF", weight=ft.FontWeight.BOLD)]),
                    bgcolor=COLOR_PRIMARY,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        overlay_color=COLOR_PRIMARY_HOVER,
                    ),
                    height=44,
                    on_click=lambda _: show_user_modal(None),
                ),
            ],
            spacing=12,
        )

        # Users Data Table
        table_rows = []
        role_colors = {
            "Administrador": "#9333EA",
            "Cajero": "#0284C7",
            "Mesero": "#10B981",
            "Cocinero": "#F59E0B",
        }

        for user in users:
            def make_edit_handler(u=user):
                return lambda _: show_user_modal(u)

            def make_toggle_handler(u=user):
                return lambda _: toggle_active(u)

            role_bg = role_colors.get(user.rol_nombre, "#4B5563")

            status_badge = create_header_badge(
                "ACTIVO" if user.activo else "INACTIVO",
                COLOR_SUCCESS_BG if user.activo else "#331E1E",
                COLOR_SUCCESS if user.activo else COLOR_DANGER,
            )

            actions = ft.Row(
                [
                    ft.IconButton(
                        ft.Icons.EDIT_OUTLINED,
                        icon_color=COLOR_PRIMARY,
                        tooltip="Editar Usuario",
                        on_click=make_edit_handler(),
                    ),
                    ft.IconButton(
                        ft.Icons.BLOCK if user.activo else ft.Icons.CHECK_CIRCLE,
                        icon_color=COLOR_DANGER if user.activo else COLOR_SUCCESS,
                        tooltip="Desactivar" if user.activo else "Activar",
                        on_click=make_toggle_handler(),
                    ),
                ],
                spacing=4,
            )

            table_rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(user.id), color=COLOR_TEXT_MUTED)),
                        ft.DataCell(ft.Text(user.username, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY)),
                        ft.DataCell(ft.Text(user.nombre_completo, color=COLOR_TEXT_PRIMARY)),
                        ft.DataCell(create_header_badge(user.rol_nombre, role_bg)),
                        ft.DataCell(status_badge),
                        ft.DataCell(ft.Text(str(user.creado_en).split(" ")[0] if user.creado_en else "-", color=COLOR_TEXT_MUTED)),
                        ft.DataCell(actions),
                    ]
                )
            )

        users_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Usuario", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Nombre Completo", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Rol", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Estado", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Fecha Alta", color=COLOR_TEXT_SECONDARY)),
                ft.DataColumn(ft.Text("Acciones", color=COLOR_TEXT_SECONDARY)),
            ],
            rows=table_rows,
            border=ft.border.all(1, COLOR_BORDER),
            heading_row_color=COLOR_SURFACE_LIGHT,
            vertical_lines=ft.BorderSide(1, COLOR_BORDER),
        )

        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text("Gestión de Usuarios & Seguridad", size=22, weight=ft.FontWeight.BOLD, color=COLOR_TEXT_PRIMARY),
                                    ft.Text("Administración de colaboradores, credenciales y perfiles de acceso", size=13, color=COLOR_TEXT_SECONDARY),
                                ],
                                spacing=2,
                            ),
                            stats_row,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(color=COLOR_BORDER, height=20),
                    ft.Container(
                        content=ft.Column([users_table], scroll=ft.ScrollMode.AUTO),
                        bgcolor=COLOR_SURFACE,
                        border=ft.border.all(1, COLOR_BORDER),
                        border_radius=12,
                        padding=16,
                        expand=True,
                    ),
                ],
                spacing=10,
                expand=True,
            ),
            padding=20,
            bgcolor=COLOR_BG_DARK,
            expand=True,
        )

    view_container.content = build_admin_layout()
    return view_container
