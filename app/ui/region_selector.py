"""屏幕选区遮罩：拖拽画框 → 移动 / 缩放编辑 → 确定锁定。"""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from app.ui import theme as theme_mod
from app.core.i18n import _

HANDLE_SIZE = 10
MIN_SIZE = 20

HANDLES = (
    ("tl", -1, -1),
    ("tm", 0, -1),
    ("tr", 1, -1),
    ("ml", -1, 0),
    ("mr", 1, 0),
    ("bl", -1, 1),
    ("bm", 0, 1),
    ("br", 1, 1),
)


class RegionSelector(QWidget):
    region_confirmed = Signal(dict)
    region_cancelled = Signal()

    def __init__(self, initial_region: dict | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        screen = QApplication.primaryScreen()
        geo = screen.geometry() if screen else QRect(0, 0, 800, 600)
        self.setGeometry(geo)
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.CrossCursor)

        self.region: QRect | None = None
        if initial_region and int(initial_region.get("w", 0)) > 0 and int(
            initial_region.get("h", 0)
        ) > 0:
            rect = QRect(
                int(initial_region["x"]),
                int(initial_region["y"]),
                int(initial_region["w"]),
                int(initial_region["h"]),
            ).intersected(self.rect()).normalized()
            if rect.width() >= MIN_SIZE and rect.height() >= MIN_SIZE:
                self.region = rect

        self._interaction: str | None = None  # "draw" / "move" / 手柄名称
        self._origin = None
        self._start_rect: QRect | None = None

        # 顶部工具条
        self.toolbar = QWidget(self)
        palette = theme_mod.current_palette
        self.toolbar.setStyleSheet(
            f"background-color: {palette['panel']}; border-radius: 8px;"
        )
        bar_layout = QHBoxLayout(self.toolbar)
        bar_layout.setContentsMargins(14, 10, 14, 10)
        bar_layout.setSpacing(10)
        self.coord_label = QLabel(_("rs_draw_hint"))
        self.coord_label.setStyleSheet(f"color: {palette['text']};")
        self.coord_label.setFont(QFont("Microsoft YaHei", 10))
        self.btn_ok = QPushButton(_("rs_ok"))
        # 半透明遮罩窗口里渐变背景可能渲染不出来，这里用实色
        self.btn_ok.setStyleSheet(
            f"QPushButton {{ background-color: {palette['accent']}; color: #ffffff;"
            " border: none; border-radius: 8px; padding: 6px 18px; font-weight: 600; }"
            f"QPushButton:hover {{ background-color: {palette['accent_hover']}; }}"
            f"QPushButton:disabled {{ background-color: {palette['disabled_bg']};"
            f" color: {palette['disabled_text']}; }}"
        )
        self.btn_ok.setEnabled(self.region is not None)
        self.btn_cancel = QPushButton(_("rs_cancel"))
        self.btn_cancel.setStyleSheet(
            f"QPushButton {{ background-color: {palette['danger_bg']};"
            f" color: {palette['danger_text']}; border: 1px solid {palette['danger_border']};"
            " border-radius: 8px; padding: 6px 18px; }"
            f"QPushButton:hover {{ background-color: {palette['danger_hover_bg']};"
            f" border-color: {palette['danger']}; }}"
        )
        bar_layout.addWidget(self.coord_label)
        bar_layout.addSpacing(20)
        bar_layout.addWidget(self.btn_ok)
        bar_layout.addWidget(self.btn_cancel)
        self.toolbar.adjustSize()
        self.btn_ok.clicked.connect(self._confirm)
        self.btn_cancel.clicked.connect(self._cancel)
        self._update_coords()
        self._place_toolbar()

    # ---------- 布局与绘制 ----------
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._place_toolbar()

    def _place_toolbar(self) -> None:
        self.toolbar.adjustSize()
        x = max(8, (self.width() - self.toolbar.width()) // 2)
        self.toolbar.move(x, 12)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 110))
        if self.region is None:
            return
        rect = self.region
        painter.fillRect(rect, QColor(255, 255, 255, 0))
        painter.setPen(QPen(QColor(0, 180, 255), 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(rect)
        painter.setBrush(QColor(0, 180, 255))
        painter.setPen(Qt.NoPen)
        for hx, hy, _name in self._handle_points():
            painter.drawRect(
                QRect(hx - HANDLE_SIZE // 2, hy - HANDLE_SIZE // 2, HANDLE_SIZE, HANDLE_SIZE)
            )

    def _handle_points(self):
        if self.region is None:
            return []
        x0, y0 = self.region.x(), self.region.y()
        x1, y1 = self.region.right(), self.region.bottom()
        xm, ym = (x0 + x1) // 2, (y0 + y1) // 2
        points = {
            "tl": (x0, y0),
            "tm": (xm, y0),
            "tr": (x1, y0),
            "ml": (x0, ym),
            "mr": (x1, ym),
            "bl": (x0, y1),
            "bm": (xm, y1),
            "br": (x1, y1),
        }
        return [(px, py, name) for name, (px, py) in points.items()]

    def _hit_handle(self, pos) -> str | None:
        tolerance = HANDLE_SIZE // 2 + 4
        for px, py, name in self._handle_points():
            if abs(pos.x() - px) <= tolerance and abs(pos.y() - py) <= tolerance:
                return name
        return None

    # ---------- 鼠标交互 ----------
    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.LeftButton:
            return
        pos = event.position().toPoint()
        if self.region is None:
            self._interaction = "draw"
            self._origin = pos
            self.region = QRect(pos, pos)
        else:
            handle = self._hit_handle(pos)
            if handle:
                self._interaction = handle
                self._start_rect = QRect(self.region)
            elif self.region.contains(pos):
                self._interaction = "move"
                self._origin = pos
                self._start_rect = QRect(self.region)
        self._update_coords()
        self.update()

    def mouseMoveEvent(self, event) -> None:
        pos = event.position().toPoint()
        if self._interaction == "draw":
            self.region = QRect(self._origin, pos).normalized().intersected(self.rect())
        elif self._interaction == "move" and self._start_rect and self._origin:
            dx = pos.x() - self._origin.x()
            dy = pos.y() - self._origin.y()
            x = max(0, min(self._start_rect.x() + dx, self.width() - self._start_rect.width()))
            y = max(0, min(self._start_rect.y() + dy, self.height() - self._start_rect.height()))
            self.region = QRect(x, y, self._start_rect.width(), self._start_rect.height())
        elif self._interaction and self._start_rect:
            self.region = self._resize_rect(self._start_rect, self._interaction, pos)
        else:
            # 悬停时光标提示
            if self.region is not None:
                handle = self._hit_handle(pos)
                if handle in ("tl", "br"):
                    self.setCursor(Qt.SizeFDiagCursor)
                elif handle in ("tr", "bl"):
                    self.setCursor(Qt.SizeBDiagCursor)
                elif handle in ("tm", "bm"):
                    self.setCursor(Qt.SizeVerCursor)
                elif handle in ("ml", "mr"):
                    self.setCursor(Qt.SizeHorCursor)
                elif self.region.contains(pos):
                    self.setCursor(Qt.SizeAllCursor)
                else:
                    self.setCursor(Qt.CrossCursor)
        self._update_coords()
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._interaction:
            self._interaction = None
            self._origin = None
            self._start_rect = None
            self._update_coords()
            self.update()

    def _resize_rect(self, base: QRect, handle: str, pos) -> QRect:
        x0, y0 = base.x(), base.y()
        x1, y1 = base.x() + base.width(), base.y() + base.height()
        if "l" in handle:
            x0 = pos.x()
        if "r" in handle:
            x1 = pos.x()
        if "t" in handle:
            y0 = pos.y()
        if "b" in handle:
            y1 = pos.y()
        rect = QRect(x0, y0, x1 - x0, y1 - y0).normalized().intersected(self.rect())
        if rect.width() < MIN_SIZE:
            rect = QRect(rect.x(), rect.y(), MIN_SIZE, rect.height())
        if rect.height() < MIN_SIZE:
            rect = QRect(rect.x(), rect.y(), rect.width(), MIN_SIZE)
        return rect.normalized().intersected(self.rect())

    # ---------- 状态与确认 ----------
    def _update_coords(self) -> None:
        if self.region is None:
            self.coord_label.setText(_("rs_draw_hint"))
            self.btn_ok.setEnabled(False)
            return
        rect = self.region
        self.coord_label.setText(
            _(
                "rs_hint",
                x=rect.x(),
                y=rect.y(),
                w=rect.width(),
                h=rect.height(),
            )
        )
        self._place_toolbar()
        self.btn_ok.setEnabled(
            rect.width() >= MIN_SIZE and rect.height() >= MIN_SIZE
        )

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self._cancel()
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter) and self.region is not None:
            self._confirm()
        else:
            super().keyPressEvent(event)

    def _confirm(self) -> None:
        if self.region is None:
            return
        self.region_confirmed.emit(
            {
                "x": self.region.x(),
                "y": self.region.y(),
                "w": self.region.width(),
                "h": self.region.height(),
            }
        )
        self.close()

    def _cancel(self) -> None:
        self.region_cancelled.emit()
        self.close()
