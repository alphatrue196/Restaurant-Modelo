from dataclasses import dataclass
from enum import Enum


class TableStatus(str, Enum):
    LIBRE = "LIBRE"
    OCUPADA = "OCUPADA"
    CUENTA_PEDIDA = "CUENTA_PEDIDA"
    RESERVADA = "RESERVADA"


@dataclass
class Table:
    id: int
    numero: str
    capacidad: int = 4
    ubicacion: str = "Salón Principal"
    estado: TableStatus = TableStatus.LIBRE
    pedido_activo_id: int | None = None
    total_acumulado: float = 0.0

    @property
    def is_free(self) -> bool:
        return self.estado == TableStatus.LIBRE

    @property
    def is_occupied(self) -> bool:
        return self.estado in (TableStatus.OCUPADA, TableStatus.CUENTA_PEDIDA)
