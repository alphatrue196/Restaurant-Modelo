from dataclasses import dataclass
from typing import Optional


@dataclass
class Role:
    id: int
    nombre: str
    descripcion: Optional[str] = None


@dataclass
class User:
    id: int
    username: str
    nombre_completo: str
    rol_id: int
    rol_nombre: str
    activo: bool = True
    password_hash: Optional[str] = None
    salt: Optional[str] = None
    creado_en: Optional[str] = None

    @property
    def is_admin(self) -> bool:
        return self.rol_nombre.lower() == "administrador"

    @property
    def is_cashier(self) -> bool:
        return self.rol_nombre.lower() in ("cajero", "administrador")

    @property
    def is_waiter(self) -> bool:
        return self.rol_nombre.lower() in ("mesero", "administrador")

    @property
    def is_kitchen(self) -> bool:
        return self.rol_nombre.lower() in ("cocinero", "administrador")
