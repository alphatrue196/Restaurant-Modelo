import os
import sys


def get_base_dir() -> str:
    """
    Returns the root directory of the application:
    - If running as a frozen executable (PyInstaller / Flet pack), returns the directory containing the .exe
    - If running from source code (.py), returns the project root directory
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    # File is in utils/paths.py -> parent is utils -> parent of utils is root
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


BASE_DIR = get_base_dir()
DB_NAME = "restaurant.db"
DB_PATH = os.path.join(BASE_DIR, DB_NAME)

ASSETS_DIR = os.path.join(BASE_DIR, "assets")
RECEIPTS_DIR = os.path.join(ASSETS_DIR, "receipts")
EXPORTS_DIR = os.path.join(ASSETS_DIR, "exports")

# Ensure required runtime folders exist
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(RECEIPTS_DIR, exist_ok=True)
os.makedirs(EXPORTS_DIR, exist_ok=True)
