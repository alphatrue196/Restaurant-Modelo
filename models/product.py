from dataclasses import dataclass
from typing import Optional


@dataclass
class Category:
    id: int
    nombre: str
    icono: str = "fastfood"


@dataclass
class Product:
    id: int
    categoria_id: int
    nombre: str
    descripcion: Optional[str] = None
    precio: float = 0.0
    disponible: bool = True
    categoria_nombre: Optional[str] = None
