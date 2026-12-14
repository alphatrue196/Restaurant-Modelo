import json
import os
import socket
from typing import Any, Dict, List, Optional

from utils.paths import BASE_DIR

CONFIG_FILE_PATH = os.path.join(BASE_DIR, "config.json")

DEFAULT_CONFIG: Dict[str, Any] = {
    # Modes: "standalone" (monousuario local), "server" (servidor central LAN), "client" (cliente que conecta a servidor)
    "app_mode": "standalone",
    "server_host": "127.0.0.1",
    "server_port": 8000,
    "terminal_name": "TERMINAL-01",
    "touch_friendly": True,
    "auto_reconnect": True,
}


def get_local_lan_ip() -> str:
    """Discovers the active local IPv4 address within the local network (LAN) without requiring internet."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Does not actually establish external connection, just queries local routing table
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except Exception:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def load_config() -> Dict[str, Any]:
    """Loads configuration from config.json or initializes with defaults."""
    if not os.path.exists(CONFIG_FILE_PATH):
        config = DEFAULT_CONFIG.copy()
        # If initializing, pre-fill with local IP for convenience
        config["server_host"] = get_local_lan_ip()
        save_config(config)
        return config

    try:
        with open(CONFIG_FILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Ensure all keys from DEFAULT_CONFIG exist
            merged = DEFAULT_CONFIG.copy()
            merged.update(data)
            return merged
    except Exception as ex:
        print(f"Advertencia: No se pudo leer config.json: {ex}. Usando defaults.")
        return DEFAULT_CONFIG.copy()


def save_config(config: Dict[str, Any]) -> bool:
    """Saves configuration dict to config.json."""
    try:
        with open(CONFIG_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        return True
    except Exception as ex:
        print(f"Error guardando config.json: {ex}")
        return False


def get_api_base_url() -> str:
    """Returns the HTTP base URL for server API calls."""
    cfg = load_config()
    host = cfg.get("server_host", "127.0.0.1").strip()
    port = cfg.get("server_port", 8000)
    return f"http://{host}:{port}"


def get_ws_url() -> str:
    """Returns the WebSocket URL for real-time events."""
    cfg = load_config()
    host = cfg.get("server_host", "127.0.0.1").strip()
    port = cfg.get("server_port", 8000)
    return f"ws://{host}:{port}/ws"


def is_client_mode() -> bool:
    """Returns True if this terminal operates as a network client connected to a central server."""
    return load_config().get("app_mode") == "client"


def is_server_mode() -> bool:
    """Returns True if this machine operates as the central LAN server hosting the database."""
    return load_config().get("app_mode") == "server"


def is_standalone_mode() -> bool:
    """Returns True if this machine operates as a standalone single-PC installation."""
    return load_config().get("app_mode", "standalone") == "standalone"


def discover_lan_servers(port: int = 8000) -> List[str]:
    """Scans the local network (LAN) for running El Brasero Criollo servers."""
    import re
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    import httpx

    found: List[str] = []
    try:
        out = subprocess.check_output(["arp", "-a"], timeout=2.0).decode("latin1", errors="ignore")
        ips = list(set(re.findall(r"\b192\.168\.\d+\.\d+\b", out)))
    except Exception:
        ips = []

    def check_ip(ip: str) -> Optional[str]:
        if ip.endswith(".255") or ip.endswith(".1"):
            return None
        try:
            r = httpx.get(f"http://{ip}:{port}/health", timeout=0.8)
            if r.status_code == 200 and "El Brasero" in r.text:
                return ip
        except Exception:
            pass
        return None

    if ips:
        with ThreadPoolExecutor(max_workers=10) as executor:
            results = executor.map(check_ip, ips)
            found = [ip for ip in results if ip]

    return found


