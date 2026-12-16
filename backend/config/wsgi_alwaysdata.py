"""
Alwaysdata WSGI config.

Alwaysdata panelda:
- Sites -> Add a site -> Python WSGI
- Application path: /home/<account>/Server_boshqaruv_paneli/backend/config/wsgi_alwaysdata.py
- Working directory: /home/<account>/Server_boshqaruv_paneli/backend
- Virtualenv: /home/<account>/Server_boshqaruv_paneli/.venv
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
PROJECT_ROOT = BASE_DIR.parent

# Alwaysdata env vars ba'zan WSGI kontekstida ko'rinmasligi mumkin; .env dan yuklaymiz.
try:
    from dotenv import load_dotenv

    load_dotenv(PROJECT_ROOT / ".env")
    load_dotenv(BASE_DIR / ".env")
except Exception:
    pass

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
