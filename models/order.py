from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class OrderStatus(str, Enum):
    EN_PROCESO = "EN_PROCESO"
    PAGADO = "PAGADO"
    CANCELADO = "CANCELADO"


class KitchenStatus(str, Enum):
    PENDIENTE = "PENDIENTE"
    EN_PREPARACION = "EN_PREPARACION"
    LISTO = "LISTO"
    ENTREGADO = "ENTREGADO"


class PaymentMethod(str, Enum):
    EFECTIVO = "EFECTIVO"
    TARJETA = "TARJETA"
    YAPE = "YAPE"
    PLIN = "PLIN"
    TRANSFERENCIA = "TRANSFERENCIA"
    MIXTO = "MIXTO"


class InvoiceType(str, Enum):
    TICKET = "TICKET"
    BOLETA = "BOLETA"
    FACTURA = "FACTURA"


@dataclass
class OrderItem:
    id: Optional[int]
    pedido_id: Optional[int]
    producto_id: int
    nombre_producto: str
    cantidad: int
    precio_unitario: float
    subtotal: float
    notas_item: Optional[str] = None


@dataclass
class Order:
    id: Optional[int]
    codigo: str
    mesa_id: Optional[int]
    mesa_numero: Optional[str]
    usuario_id: int
    usuario_nombre: str
    estado_pedido: OrderStatus = OrderStatus.EN_PROCESO
    estado_cocina: KitchenStatus = KitchenStatus.PENDIENTE
    notas: Optional[str] = None
    subtotal: float = 0.0
    igv: float = 0.0
    total: float = 0.0
    creado_en: Optional[str] = None
    actualizado_en: Optional[str] = None
    items: List[OrderItem] = field(default_factory=list)


@dataclass
class Payment:
    id: Optional[int]
    pedido_id: int
    numero_comprobante: str
    tipo_comprobante: InvoiceType
    metodo_pago: PaymentMethod
    monto_total: float
    monto_recibido: float
    vuelto: float
    cajero_id: int
    cajero_nombre: Optional[str] = None
    fecha_pago: Optional[str] = None
