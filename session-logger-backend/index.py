"""Vercel entrypoint. Puts src/ on the path so main.py's flat imports resolve."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from main import app

__all__ = ["app"]
