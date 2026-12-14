import asyncio
import json
import logging
import threading
import time
from typing import Any, Callable, Dict, List, Optional

import httpx
import websockets

from utils.config import get_api_base_url, get_ws_url, load_config

logger = logging.getLogger("ElBraseroClient")


class NetworkClient:
    """HTTP Client for communicating with the central LAN server."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or get_api_base_url()).rstrip("/")
        self._client = httpx.Client(timeout=5.0)

    def update_base_url(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def is_server_reachable(self) -> bool:
        """Verifies if the central LAN server responds to health check."""
        try:
            r = self._client.get(f"{self.base_url}/health", timeout=2.5)
            return r.status_code == 200
        except Exception:
            return False

    # --- Autenticación ---
    def login(self, username: str, password: str) -> Dict[str, Any]:
        r = self._client.post(
            f"{self.base_url}/api/auth/login",
            json={"username": username, "password": password},
        )
        r.raise_for_status()
        return r.json()

    def get_users(self) -> List[Dict[str, Any]]:
        r = self._client.get(f"{self.base_url}/api/users")
        r.raise_for_status()
        return r.json()

    # --- Mesas y Catálogo ---
    def get_tables(self) -> List[Dict[str, Any]]:
        r = self._client.get(f"{self.base_url}/api/tables")
        r.raise_for_status()
        return r.json()

    def get_categories(self) -> List[Dict[str, Any]]:
        r = self._client.get(f"{self.base_url}/api/categories")
        r.raise_for_status()
        return r.json()

    def get_products(self, category_id: Optional[int] = None) -> List[Dict[str, Any]]:
        params = {"category_id": category_id} if category_id else {}
        r = self._client.get(f"{self.base_url}/api/products", params=params)
        r.raise_for_status()
        return r.json()

    # --- Pedidos ---
    def get_table_order(self, table_id: int) -> Optional[Dict[str, Any]]:
        r = self._client.get(f"{self.base_url}/api/tables/{table_id}/order")
        if r.status_code == 404 or r.text == "null":
            return None
        r.raise_for_status()
        return r.json()

    def create_order(
        self,
        mesa_id: int,
        usuario_id: int,
        items: List[Dict[str, Any]],
        notas: str = "",
    ) -> Dict[str, Any]:
        payload = {
            "mesa_id": mesa_id,
            "usuario_id": usuario_id,
            "items": items,
            "notas_orden": notas,
        }
        r = self._client.post(f"{self.base_url}/api/orders", json=payload)
        r.raise_for_status()
        return r.json()

    def cancel_order(self, order_id: int) -> Dict[str, Any]:
        r = self._client.post(f"{self.base_url}/api/orders/{order_id}/cancel")
        r.raise_for_status()
        return r.json()

    # --- Cocina ---
    def get_kitchen_orders(self) -> List[Dict[str, Any]]:
        r = self._client.get(f"{self.base_url}/api/kitchen/orders")
        r.raise_for_status()
        return r.json()

    def get_kitchen_stats(self) -> Dict[str, int]:
        r = self._client.get(f"{self.base_url}/api/kitchen/stats")
        r.raise_for_status()
        return r.json()

    def update_kitchen_status(self, order_id: int, new_status: str) -> Dict[str, Any]:
        r = self._client.post(
            f"{self.base_url}/api/kitchen/orders/{order_id}/status",
            json={"new_status": new_status},
        )
        r.raise_for_status()
        return r.json()

    # --- Caja y Facturación ---
    def get_unpaid_orders(self) -> List[Dict[str, Any]]:
        r = self._client.get(f"{self.base_url}/api/billing/unpaid")
        r.raise_for_status()
        return r.json()

    def get_daily_summary(self) -> Dict[str, Any]:
        r = self._client.get(f"{self.base_url}/api/billing/daily-summary")
        r.raise_for_status()
        return r.json()

    def get_shift_summary(self, cajero_id: Optional[int] = None) -> Dict[str, Any]:
        params = {"cajero_id": cajero_id} if cajero_id else {}
        r = self._client.get(f"{self.base_url}/api/billing/shift-summary", params=params)
        r.raise_for_status()
        return r.json()

    def get_sales_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        r = self._client.get(f"{self.base_url}/api/billing/sales-history", params={"limit": limit})
        r.raise_for_status()
        return r.json()

    def process_payment(
        self,
        order_id: int,
        cajero_id: int,
        tipo_comprobante: str,
        metodo_pago: str,
        monto_recibido: float,
    ) -> Dict[str, Any]:
        payload = {
            "cajero_id": cajero_id,
            "tipo_comprobante": tipo_comprobante,
            "metodo_pago": metodo_pago,
            "monto_recibido": monto_recibido,
        }
        r = self._client.post(f"{self.base_url}/api/billing/orders/{order_id}/pay", json=payload)
        r.raise_for_status()
        return r.json()

    def register_cash_closure(
        self,
        cajero_id: int,
        efectivo_real: float,
        observaciones: str = "",
    ) -> Dict[str, Any]:
        payload = {
            "cajero_id": cajero_id,
            "efectivo_real": efectivo_real,
            "observaciones": observaciones,
        }
        r = self._client.post(f"{self.base_url}/api/billing/cash-closure", json=payload)
        r.raise_for_status()
        return r.json()


# ==========================================
# WebSocket Real-Time Listener Service
# ==========================================
class LiveEventListener:
    """
    Background worker that connects to the central server via WebSocket.
    When server broadcasts an event, this worker translates it into local app_state.emit()
    so all views update reactively across PCs!
    """

    def __init__(self, on_event_callback: Callable[[str, Any], None], on_status_change: Optional[Callable[[bool], None]] = None):
        self.on_event_callback = on_event_callback
        self.on_status_change = on_status_change
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="ElBraseroWSClient")
        self._thread.start()

    def stop(self):
        self._running = False

    def _run_loop(self):
        asyncio.run(self._ws_loop())

    async def _ws_loop(self):
        while self._running:
            ws_url = get_ws_url()
            try:
                async with websockets.connect(ws_url, ping_interval=20, ping_timeout=10) as ws:
                    self._connected = True
                    if self.on_status_change:
                        self.on_status_change(True)

                    logger.info(f"Conectado a WebSockets del servidor: {ws_url}")

                    while self._running:
                        try:
                            msg_str = await asyncio.wait_for(ws.recv(), timeout=30.0)
                            msg = json.loads(msg_str)
                            event_name = msg.get("event")
                            data = msg.get("data")
                            if event_name and self.on_event_callback:
                                self.on_event_callback(event_name, data)
                        except asyncio.TimeoutError:
                            # Send keepalive ping
                            try:
                                await ws.send(json.dumps({"type": "ping"}))
                            except Exception:
                                break
                        except Exception as e:
                            logger.warning(f"Error recibiendo mensaje WS: {e}")
                            break
            except Exception as ex:
                if self._connected:
                    self._connected = False
                    if self.on_status_change:
                        self.on_status_change(False)
                # Retry in 3 seconds
                await asyncio.sleep(3.0)
