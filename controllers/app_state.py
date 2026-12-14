import logging
from typing import Any, Callable, Dict, List, Optional
import flet as ft
from models.user import User
from utils.config import load_config, save_config, get_api_base_url
from services.network_client import NetworkClient, LiveEventListener

logger = logging.getLogger("ElBraseroAppState")


class AppState:
    """
    Central application state holding current session, navigation,
    LAN networking, and event publishing system for reactive cross-module updates.
    """

    def __init__(self, page: ft.Page):
        self.page: ft.Page = page
        self.current_user: Optional[User] = None
        self.current_route: str = "login"
        self._listeners: Dict[str, List[Callable[[str, Any], None]]] = {}

        # Multi-PC Configuration & Network state
        self.config: Dict[str, Any] = load_config()
        self.net_client: NetworkClient = NetworkClient(get_api_base_url())
        self.is_network_connected: bool = True
        self.live_listener: Optional[LiveEventListener] = None

        # Initialize network listener if configured
        self.init_network()

    def init_network(self):
        """Starts server and/or WebSocket listener based on app_mode config."""
        mode = self.config.get("app_mode", "standalone")

        # Stop existing listener if any
        if self.live_listener:
            try:
                self.live_listener.stop()
            except Exception:
                pass
            self.live_listener = None

        if mode == "server":
            # Start background FastAPI LAN server
            try:
                from services.api_server import start_server_background
                port = self.config.get("server_port", 8000)
                start_server_background(host="0.0.0.0", port=port)
                logger.info(f"Servidor central iniciado en segundo plano en puerto {port}")
            except Exception as ex:
                logger.error(f"Error iniciando servidor central: {ex}")

            # Connect local client to local server WebSocket
            self._start_ws_listener()

        elif mode == "client":
            # Connect remote client to server WebSocket
            self._start_ws_listener()

    def _start_ws_listener(self):
        """Initializes and launches the live WebSocket listener thread."""
        def handle_server_event(event_name: str, data: Any):
            # Translate incoming WebSocket LAN broadcast into local reactive event!
            self.emit(event_name, data)

        def handle_status_change(connected: bool):
            self.is_network_connected = connected
            self.emit("network_status_changed", {"connected": connected})

        self.live_listener = LiveEventListener(
            on_event_callback=handle_server_event,
            on_status_change=handle_status_change,
        )
        self.live_listener.start()

    def update_network_config(self, new_config: Dict[str, Any]) -> bool:
        """Saves new configuration and re-applies network connections."""
        success = save_config(new_config)
        if success:
            self.config = load_config()
            self.net_client.update_base_url(get_api_base_url())
            self.init_network()
            self.emit("config_updated", self.config)
        return success

    def subscribe(self, event_name: str, callback: Callable[[str, Any], None]):
        """Subscribes a callback to an event type."""
        if event_name not in self._listeners:
            self._listeners[event_name] = []
        if callback not in self._listeners[event_name]:
            self._listeners[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback: Callable[[str, Any], None]):
        """Unsubscribes a callback from an event type."""
        if event_name in self._listeners and callback in self._listeners[event_name]:
            self._listeners[event_name].remove(callback)

    def emit(self, event_name: str, data: Any = None):
        """Emits an event to all registered listeners."""
        if event_name in self._listeners:
            for callback in list(self._listeners[event_name]):
                try:
                    callback(event_name, data)
                except Exception as ex:
                    print(f"Error executing listener for {event_name}: {ex}")

    def show_snackbar(self, message: str, is_error: bool = False, is_success: bool = False, is_warning: bool = False):
        """Displays a modern toast notification with touch-friendly dimensions."""
        bg = "#D32F2F" if is_error else ("#F59E0B" if is_warning else ("#2E7D32" if is_success else "#37474F"))
        icon = (
            ft.Icons.ERROR_OUTLINE
            if is_error
            else (ft.Icons.WARNING_AMBER_ROUNDED if is_warning else (ft.Icons.CHECK_CIRCLE_OUTLINE if is_success else ft.Icons.INFO_OUTLINE))
        )
        snack = ft.SnackBar(
            content=ft.Row(
                [
                    ft.Icon(icon, color="#FFFFFF", size=22),
                    ft.Text(message, color="#FFFFFF", weight=ft.FontWeight.W_600, size=14),
                ],
                spacing=12,
            ),
            bgcolor=bg,
            duration=3500,
        )
        try:
            self.page.show_dialog(snack)
        except Exception:
            pass

    def show_dialog(self, dialog: ft.AlertDialog):
        """Shows a modal dialog."""
        self.page.show_dialog(dialog)

    def close_dialog(self):
        """Pops the most recent dialog."""
        try:
            self.page.pop_dialog()
        except Exception:
            pass

    def set_user(self, user: Optional[User]):
        """Sets the authenticated user."""
        self.current_user = user

    def logout(self, navigate_callback: Optional[Callable[[str], None]] = None):
        """Logs out the current user and clears session."""
        self.current_user = None
        if navigate_callback:
            navigate_callback("login")

    def shutdown(self):
        """Cleanly releases network listeners and background threads on exit."""
        if self.live_listener:
            try:
                self.live_listener.stop()
            except Exception:
                pass
            self.live_listener = None

