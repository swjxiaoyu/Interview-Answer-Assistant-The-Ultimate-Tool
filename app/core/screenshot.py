"""屏幕截图：截取锁定选区并保存为 PNG。"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication

from app.core.paths import app_root

SCREENSHOT_DIR = app_root() / "screenshots"


def capture_region(region: dict) -> str | None:
    """截取主屏幕上 (x, y, w, h) 区域，保存 PNG，返回路径；失败返回 None。"""
    x = int(region.get("x", 0))
    y = int(region.get("y", 0))
    w = int(region.get("w", 0))
    h = int(region.get("h", 0))
    if w <= 0 or h <= 0:
        return None

    screen = QApplication.primaryScreen()
    if not screen:
        return None

    # 抓取整个主屏幕后裁剪，避免不同坐标系换算出错
    pixmap = screen.grabWindow(0)
    if pixmap.isNull():
        return None

    dpr = pixmap.devicePixelRatio()
    crop = QRect(int(x * dpr), int(y * dpr), int(w * dpr), int(h * dpr))
    cropped = pixmap.copy(crop)
    if cropped.isNull():
        return None
    cropped.setDevicePixelRatio(1.0)

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    path = SCREENSHOT_DIR / "last_capture.png"
    if not cropped.save(str(path), "PNG"):
        return None
    return str(path)
