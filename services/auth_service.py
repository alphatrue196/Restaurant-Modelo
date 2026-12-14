from typing import List, Optional
from database.connection import get_db
from models.user import Role, User
from utils.config import is_client_mode
from utils.security import generate_salt, hash_password, verify_password


def authenticate_user(username: str, password: str) -> Optional[User]:
    """Authenticates a user against local database or central LAN server."""
    if is_client_mode():
        from services.network_client import NetworkClient
        client = NetworkClient()
        try:
            data = client.login(username, password)
            return User(
                id=data["id"],
                username=data["username"],
                nombre_completo=data["nombre_completo"],
                rol_id=data["rol_id"],
                rol_nombre=data["rol_nombre"],
                activo=bool(data["activo"]),
            )
        except Exception as ex:
            raise ValueError(f"Error conectando al Servidor Central: {ex}")

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT u.id, u.username, u.nombre_completo, u.password_hash, u.salt, 
                   u.rol_id, r.nombre as rol_nombre, u.activo, u.creado_en
            FROM usuarios u
            INNER JOIN roles r ON u.rol_id = r.id
            WHERE LOWER(u.username) = LOWER(?)
            """,
            (username.strip(),),
        )
        row = cursor.fetchone()
        if not row:
            return None

        if not row["activo"]:
            raise ValueError("El usuario se encuentra desactivado. Consulte con el Administrador.")

        if verify_password(password, row["salt"], row["password_hash"]):
            return User(
                id=row["id"],
                username=row["username"],
                nombre_completo=row["nombre_completo"],
                rol_id=row["rol_id"],
                rol_nombre=row["rol_nombre"],
                activo=bool(row["activo"]),
                creado_en=str(row["creado_en"]),
            )
        return None


def get_roles() -> List[Role]:
    """Fetches all system roles."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre, descripcion FROM roles ORDER BY id ASC")
        return [Role(id=r["id"], nombre=r["nombre"], descripcion=r["descripcion"]) for r in cursor.fetchall()]


def get_all_users() -> List[User]:
    """Fetches all users with role information."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT u.id, u.username, u.nombre_completo, u.rol_id, r.nombre as rol_nombre, 
                   u.activo, u.creado_en
            FROM usuarios u
            INNER JOIN roles r ON u.rol_id = r.id
            ORDER BY u.id ASC
            """
        )
        return [
            User(
                id=r["id"],
                username=r["username"],
                nombre_completo=r["nombre_completo"],
                rol_id=r["rol_id"],
                rol_nombre=r["rol_nombre"],
                activo=bool(r["activo"]),
                creado_en=str(r["creado_en"]),
            )
            for r in cursor.fetchall()
        ]


def create_user(username: str, nombre_completo: str, password: str, rol_id: int) -> int:
    """Creates a new user with salted hashed password."""
    username = username.strip().lower()
    salt = generate_salt()
    pwd_hash = hash_password(password, salt)

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO usuarios (username, nombre_completo, password_hash, salt, rol_id, activo)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (username, nombre_completo.strip(), pwd_hash, salt, rol_id),
        )
        return cursor.lastrowid


def update_user(user_id: int, nombre_completo: str, rol_id: int, password: Optional[str] = None) -> bool:
    """Updates user details and optionally resets password."""
    with get_db() as conn:
        cursor = conn.cursor()
        if password and password.strip():
            salt = generate_salt()
            pwd_hash = hash_password(password.strip(), salt)
            cursor.execute(
                """
                UPDATE usuarios
                SET nombre_completo = ?, rol_id = ?, password_hash = ?, salt = ?
                WHERE id = ?
                """,
                (nombre_completo.strip(), rol_id, pwd_hash, salt, user_id),
            )
        else:
            cursor.execute(
                """
                UPDATE usuarios
                SET nombre_completo = ?, rol_id = ?
                WHERE id = ?
                """,
                (nombre_completo.strip(), rol_id, user_id),
            )
        return cursor.rowcount > 0


def toggle_user_active(user_id: int, active: bool) -> bool:
    """Activates or deactivates a user account."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE usuarios SET activo = ? WHERE id = ?", (1 if active else 0, user_id))
        return cursor.rowcount > 0
