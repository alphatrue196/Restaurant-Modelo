import asyncio
import json
import logging
import threading
from typing import Any, Dict, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import uvicorn.config
import uvicorn.lifespan.on
import uvicorn.loops.asyncio
import uvicorn.protocols.http.h11_impl
import uvicorn.protocols.http.httptools_impl
import uvicorn.protocols.websockets.websockets_impl

from database.connection import get_db
from models.order import InvoiceType, KitchenStatus, OrderStatus, PaymentMethod
from services.auth_service import authenticate_user, get_all_users
from services.billing_service import (
    get_cashier_shift_summary,
    get_daily_summary,
    get_sales_history,
    get_unpaid_orders,
    process_payment,
    register_cash_closure,
)
from services.kitchen_service import (
    get_kitchen_orders,
    get_kitchen_stats,
    update_kitchen_status,
)
from services.order_service import (
    cancel_order,
    create_order,
    get_active_order_by_table,
    get_categories,
    get_order_by_id,
    get_products,
    get_table_by_id,
    get_tables,
    update_table_status,
)

logger = logging.getLogger("ElBraseroServer")


# ==========================================
# WebSocket Connection Manager (LAN Events)
# ==========================================
class ConnectionManager:
    """Manages active WebSocket connections from all client PCs on the LAN."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        async with self._lock:
            self.active_connections.append(websocket)
        logger.info(f"Cliente conectado. Total activos: {len(self.active_connections)}")

    async def disconnect(self, websocket: WebSocket):
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
        logger.info(f"Cliente desconectado. Total activos: {len(self.active_connections)}")

    async def broadcast(self, event_name: str, data: Any = None):
        """Broadcasts an event message to all connected client PCs."""
        message = json.dumps({"event": event_name, "data": data}, default=str)
        async with self._lock:
            dead_connections = []
            for connection in self.active_connections:
                try:
                    await connection.send_text(message)
                except Exception:
                    dead_connections.append(connection)

            for dead in dead_connections:
                if dead in self.active_connections:
                    self.active_connections.remove(dead)


ws_manager = ConnectionManager()


# Global async event broadcaster for synchronous services
_main_event_loop: Optional[asyncio.AbstractEventLoop] = None


def broadcast_sync(event_name: str, data: Any = None):
    """Thread-safe trigger for broadcasting events across LAN WebSockets."""
    global _main_event_loop
    if _main_event_loop and _main_event_loop.is_running():
        asyncio.run_coroutine_threadsafe(
            ws_manager.broadcast(event_name, data), _main_event_loop
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _main_event_loop
    _main_event_loop = asyncio.get_running_loop()
    yield


app = FastAPI(
    title="El Brasero Criollo - Servidor Central LAN",
    description="API REST y WebSockets para arquitectura multi-PC en restaurante",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# Pydantic Schemas for Request Validation
# ==========================================
class LoginRequest(BaseModel):
    username: str
    password: str


class OrderItemPayload(BaseModel):
    producto_id: int
    cantidad: int
    notas: str = ""


class CreateOrderRequest(BaseModel):
    mesa_id: Optional[int] = None
    usuario_id: int
    items: List[OrderItemPayload]
    notas_orden: str = ""


class AddItemsRequest(BaseModel):
    items: List[OrderItemPayload]


class KitchenStatusRequest(BaseModel):
    new_status: str  # PENDIENTE, EN_PREPARACION, LISTO, ENTREGADO


class ProcessPaymentRequest(BaseModel):
    cajero_id: int
    tipo_comprobante: str  # BOLETA, FACTURA, TICKET
    metodo_pago: str  # EFECTIVO, TARJETA, YAPE, PLIN, TRANSFERENCIA
    monto_recibido: float


class CashClosureRequest(BaseModel):
    cajero_id: int
    efectivo_real: float
    observaciones: str = ""


# ==========================================
# REST API Endpoints
# ==========================================
@app.get("/health")
@app.get("/api/health")
def health_check():
    """Health check endpoint used by clients to verify connectivity."""
    return {"status": "ok", "service": "El Brasero Criollo LAN Server", "version": "2.0.0"}


@app.get("/api/status")
def server_status():
    return {
        "status": "online",
        "clients_connected": len(ws_manager.active_connections),
    }


# --- Autenticación ---
@app.post("/api/auth/login")
def login_endpoint(req: LoginRequest):
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
    return {
        "id": user.id,
        "username": user.username,
        "nombre_completo": user.nombre_completo,
        "rol_id": user.rol_id,
        "rol_nombre": user.rol_nombre,
        "activo": user.activo,
    }


@app.get("/api/users")
def get_users_endpoint():
    users = get_all_users()
    return [
        {
            "id": u.id,
            "username": u.username,
            "nombre_completo": u.nombre_completo,
            "rol_id": u.rol_id,
            "rol_nombre": u.rol_nombre,
            "activo": u.activo,
        }
        for u in users
    ]


# --- Mesas y Catálogo ---
@app.get("/api/tables")
def get_tables_endpoint():
    tables = get_tables()
    return [
        {
            "id": t.id,
            "numero": t.numero,
            "capacidad": t.capacidad,
            "ubicacion": t.ubicacion,
            "estado": t.estado.value,
            "pedido_activo_id": t.pedido_activo_id,
            "total_acumulado": t.total_acumulado,
        }
        for t in tables
    ]


@app.get("/api/categories")
def get_categories_endpoint():
    cats = get_categories()
    return [{"id": c.id, "nombre": c.nombre, "icono": c.icono} for c in cats]


@app.get("/api/products")
def get_products_endpoint(category_id: Optional[int] = None):
    prods = get_products(category_id)
    return [
        {
            "id": p.id,
            "categoria_id": p.categoria_id,
            "nombre": p.nombre,
            "descripcion": p.descripcion,
            "precio": p.precio,
            "disponible": p.disponible,
            "categoria_nombre": p.categoria_nombre,
        }
        for p in prods
    ]


# --- Pedidos / Comandas ---
@app.get("/api/tables/{table_id}/order")
def get_order_by_table_endpoint(table_id: int):
    order = get_active_order_by_table(table_id)
    if not order:
        return None
    return order_to_dict(order)


@app.get("/api/orders/{order_id}")
def get_order_endpoint(order_id: int):
    order = get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return order_to_dict(order)


@app.post("/api/orders")
async def create_order_endpoint(req: CreateOrderRequest):
    try:
        cart_dicts = []
        with get_db() as conn:
            cursor = conn.cursor()
            for it in req.items:
                cursor.execute("SELECT precio FROM productos WHERE id = ?", (it.producto_id,))
                row = cursor.fetchone()
                price = float(row["precio"]) if row else 0.0
                cart_dicts.append({
                    "producto_id": it.producto_id,
                    "cantidad": it.cantidad,
                    "precio": price,
                    "notas": it.notas,
                })

        order = create_order(
            mesa_id=req.mesa_id or 1,
            usuario_id=req.usuario_id,
            cart_items=cart_dicts,
            notas=req.notas_orden,
        )
        # Broadcast real-time event across LAN
        await ws_manager.broadcast("order_created", {"order_id": order.id, "mesa_id": order.mesa_id})
        await ws_manager.broadcast("table_updated", {"mesa_id": order.mesa_id})
        return order_to_dict(order)
    except Exception as ex:
        raise HTTPException(status_code=400, detail=str(ex))


@app.post("/api/orders/{order_id}/cancel")
async def cancel_order_endpoint(order_id: int):
    try:
        success = cancel_order(order_id)
        if not success:
            raise HTTPException(status_code=404, detail="Pedido no encontrado")
        await ws_manager.broadcast("order_cancelled", {"order_id": order_id})
        await ws_manager.broadcast("table_updated", {})
        return {"status": "cancelled", "order_id": order_id}
    except Exception as ex:
        raise HTTPException(status_code=400, detail=str(ex))


# --- Cocina KDS ---
@app.get("/api/kitchen/orders")
def get_kitchen_orders_endpoint():
    orders = get_kitchen_orders()
    return [order_to_dict(o) for o in orders]


@app.get("/api/kitchen/stats")
def get_kitchen_stats_endpoint():
    return get_kitchen_stats()


@app.post("/api/kitchen/orders/{order_id}/status")
async def update_kitchen_status_endpoint(order_id: int, req: KitchenStatusRequest):
    try:
        status_enum = KitchenStatus(req.new_status)
        success = update_kitchen_status(order_id, status_enum)
        if not success:
            raise HTTPException(status_code=404, detail="Pedido no encontrado")
        order = get_order_by_id(order_id)
        await ws_manager.broadcast("kitchen_updated", {"order_id": order_id, "new_status": status_enum.value})
        return order_to_dict(order) if order else {"status": "ok"}
    except Exception as ex:
        raise HTTPException(status_code=400, detail=str(ex))


# --- Caja y Facturación ---
@app.get("/api/billing/unpaid")
def get_unpaid_orders_endpoint():
    orders = get_unpaid_orders()
    return [order_to_dict(o) for o in orders]


@app.get("/api/billing/daily-summary")
def get_daily_summary_endpoint():
    return get_daily_summary()


@app.get("/api/billing/shift-summary")
def get_shift_summary_endpoint(cajero_id: Optional[int] = None):
    return get_cashier_shift_summary(cajero_id)


@app.get("/api/billing/sales-history")
def get_sales_history_endpoint(limit: int = 50):
    return get_sales_history(limit)


@app.post("/api/billing/orders/{order_id}/pay")
async def process_payment_endpoint(order_id: int, req: ProcessPaymentRequest):
    try:
        doc_enum = InvoiceType(req.tipo_comprobante)
        method_enum = PaymentMethod(req.metodo_pago)
        payment, closed_order, receipt_text = process_payment(
            pedido_id=order_id,
            cajero_id=req.cajero_id,
            tipo_comprobante=doc_enum,
            metodo_pago=method_enum,
            monto_recibido=req.monto_recibido,
        )

        await ws_manager.broadcast("payment_completed", {"payment_id": payment.id, "order_id": closed_order.id, "mesa_id": closed_order.mesa_id})
        await ws_manager.broadcast("table_updated", {"mesa_id": closed_order.mesa_id})

        return {
            "payment": {
                "id": payment.id,
                "numero_comprobante": payment.numero_comprobante,
                "tipo_comprobante": payment.tipo_comprobante.value,
                "metodo_pago": payment.metodo_pago.value,
                "monto_total": payment.monto_total,
                "monto_recibido": payment.monto_recibido,
                "vuelto": payment.vuelto,
            },
            "order": order_to_dict(closed_order),
            "receipt_text": receipt_text,
        }
    except Exception as ex:
        raise HTTPException(status_code=400, detail=str(ex))


@app.post("/api/billing/cash-closure")
async def cash_closure_endpoint(req: CashClosureRequest):
    try:
        summary, ticket_text = register_cash_closure(
            cajero_id=req.cajero_id,
            efectivo_real=req.efectivo_real,
            observaciones=req.observaciones,
        )
        await ws_manager.broadcast("cash_closure_completed", {"cajero_id": req.cajero_id})
        return {"summary": summary, "ticket_text": ticket_text}
    except Exception as ex:
        raise HTTPException(status_code=400, detail=str(ex))


# ==========================================
# WebSocket Endpoint (Live Events)
# ==========================================
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep-alive loop: clients can ping or send client info
            data = await websocket.receive_text()
            # Optional client ping response
            await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception:
        await ws_manager.disconnect(websocket)


# ==========================================
# Helpers
# ==========================================
def order_to_dict(order) -> Dict[str, Any]:
    return {
        "id": order.id,
        "codigo": order.codigo,
        "mesa_id": order.mesa_id,
        "mesa_numero": order.mesa_numero,
        "usuario_id": order.usuario_id,
        "usuario_nombre": order.usuario_nombre,
        "estado_pedido": order.estado_pedido.value,
        "estado_cocina": order.estado_cocina.value,
        "notas": order.notas,
        "subtotal": order.subtotal,
        "igv": order.igv,
        "total": order.total,
        "creado_en": str(order.creado_en),
        "actualizado_en": str(order.actualizado_en),
        "items": [
            {
                "id": it.id,
                "producto_id": it.producto_id,
                "nombre_producto": it.nombre_producto,
                "cantidad": it.cantidad,
                "precio_unitario": it.precio_unitario,
                "subtotal": it.subtotal,
                "notas_item": it.notas_item,
            }
            for it in order.items
        ],
    }


# ==========================================
# Background Server Runner
# ==========================================
_server_thread: Optional[threading.Thread] = None
_server_instance: Optional[uvicorn.Server] = None


def start_server_background(host: str = "0.0.0.0", port: int = 8000) -> bool:
    """Starts the FastAPI LAN server in a background daemon thread."""
    global _server_thread, _server_instance

    if _server_thread and _server_thread.is_alive():
        logger.info("El servidor ya se encuentra en ejecución.")
        return True

    config = uvicorn.Config(
        app=app,
        host=host,
        port=port,
        log_level="warning",
        access_log=False,
        log_config=None,
        loop="asyncio",
        http="h11",
        ws="websockets",
        lifespan="on",
    )
    _server_instance = uvicorn.Server(config)

    def run_server():
        try:
            logger.info(f"Iniciando Servidor Central El Brasero Criollo en {host}:{port}...")
            _server_instance.run()
        except Exception as ex:
            logger.error(f"Error fatal en el servidor LAN Uvicorn: {ex}")

    _server_thread = threading.Thread(target=run_server, daemon=True, name="ElBraseroLANServer")
    _server_thread.start()
    return True


def is_server_running() -> bool:
    global _server_thread
    return _server_thread is not None and _server_thread.is_alive()


def stop_server_background():
    global _server_instance
    if _server_instance:
        _server_instance.should_exit = True
