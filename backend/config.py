from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"


class Config:
    """Configuración base; los tests reemplazan las rutas por unas temporales."""

    SQLALCHEMY_DATABASE_URI = f"sqlite:///{(BACKEND_DIR / 'taller.db').as_posix()}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = str(PROJECT_ROOT / "uploads")
