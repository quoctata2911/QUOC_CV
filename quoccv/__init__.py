"""Motorcycle safety research on Vietnamese traffic footage."""

from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
CACHE.mkdir(exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(CACHE))
os.environ.setdefault("YOLO_AUTOINSTALL", "false")
os.environ.setdefault("YOLO_OFFLINE", "true")
os.environ.setdefault("MPLCONFIGDIR", str(CACHE / "matplotlib"))
os.environ.setdefault("YOLO_VERBOSE", "false")
