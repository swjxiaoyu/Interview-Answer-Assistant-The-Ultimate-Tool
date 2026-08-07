"""主题系统：亮色 / 暗色两套调色板 + 按钮悬浮发光动画。"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QEvent, QObject, QPointF, QPropertyAnimation, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QPushButton

LIGHT = {
    "bg": "#eef1f6",
    "panel": "#ffffff",
    "surface": "#ffffff",
    "surface_alt": "#f1f4f9",
    "border": "#d7dde8",
    "border_hover": "#b9c4d8",
    "text": "#1f2733",
    "text_dim": "#5b6677",
    "accent": "#4f46e5",
    "accent_hover": "#6366f1",
    "accent_pressed": "#4338ca",
    "grad_a": "#38bdf8",
    "grad_b": "#a78bfa",
    "grad_a_hover": "#4cc4f9",
    "grad_b_hover": "#b39dfc",
    "grad_a_pressed": "#2ea8e8",
    "grad_b_pressed": "#8b7cf8",
    "button_bg": "#ffffff",
    "button_border": "#d0d7e4",
    "button_hover_bg": "#eef2fb",
    "button_pressed_bg": "#e2e8f4",
    "disabled_bg": "#e6eaf1",
    "disabled_text": "#9aa3b2",
    "disabled_border": "#dbe0ea",
    "checked_bg": "#4f46e5",
    "checked_border": "#7c75f0",
    "danger": "#e5484d",
    "danger_hover": "#d93641",
    "danger_bg": "#fdeef0",
    "danger_hover_bg": "#fbdde1",
    "danger_border": "#f0b9c0",
    "danger_text": "#d93a4a",
    "list_hover": "#eef2fb",
    "scroll_handle": "#c2cad9",
    "scroll_hover": "#4f46e5",
    "splitter": "#d7dde8",
    "tooltip_bg": "#ffffff",
    "tooltip_border": "#c3cbd9",
    "win_hover": "rgba(31, 39, 51, 0.12)",
    "win_pressed": "rgba(31, 39, 51, 0.20)",
    "title_text": "#1f2733",
    "title_sub_color": "rgba(31, 39, 51, 0.72)",
    "title_grad_a": "#38bdf8",
    "title_grad_b": "#a78bfa",
    "card_bg": "#ffffff",
    "card_border": "#dde3ee",
    "glow_alpha": 110,
}

DARK = {
    "bg": "#0f1117",
    "panel": "#171a23",
    "surface": "#20242f",
    "surface_alt": "#262b3a",
    "border": "#2a3040",
    "border_hover": "#3d4560",
    "text": "#e8eaf2",
    "text_dim": "#8b93a7",
    "accent": "#6366f1",
    "accent_hover": "#818cf8",
    "accent_pressed": "#4f46e5",
    "grad_a": "#4f46e5",
    "grad_b": "#8b5cf6",
    "grad_a_hover": "#6366f1",
    "grad_b_hover": "#9d6ff7",
    "grad_a_pressed": "#4338ca",
    "grad_b_pressed": "#7c3aed",
    "button_bg": "#262b3a",
    "button_border": "#333a4d",
    "button_hover_bg": "#2e3447",
    "button_pressed_bg": "#20242f",
    "disabled_bg": "#191c26",
    "disabled_text": "#5d6478",
    "disabled_border": "#242836",
    "checked_bg": "#6366f1",
    "checked_border": "#a78bfa",
    "danger": "#ef5350",
    "danger_hover": "#f0574f",
    "danger_bg": "#2e1f2b",
    "danger_hover_bg": "#42243a",
    "danger_border": "#5a2b44",
    "danger_text": "#f0a8bd",
    "list_hover": "#262c40",
    "scroll_handle": "#333a4d",
    "scroll_hover": "#6366f1",
    "splitter": "#262c3a",
    "tooltip_bg": "#20242f",
    "tooltip_border": "#3d4560",
    "win_hover": "rgba(255, 255, 255, 0.25)",
    "win_pressed": "rgba(255, 255, 255, 0.35)",
    "title_text": "#ffffff",
    "title_sub_color": "rgba(255, 255, 255, 0.72)",
    "title_grad_a": "#4f46e5",
    "title_grad_b": "#8b5cf6",
    "card_bg": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #191d29, stop:1 #151924)",
    "card_border": "#262c3a",
    "glow_alpha": 150,
}

PALETTES = {"light": LIGHT, "dark": DARK}
current_palette = LIGHT
glow_filter = None


def build_qss(p: dict) -> str:
    return f"""
* {{
    font-family: "Microsoft YaHei UI";
    font-size: 13px;
    color: {p['text']};
}}
QWidget {{
    background-color: {p['bg']};
}}
QDialog, QMessageBox {{
    background-color: {p['panel']};
}}
RegionSelector {{
    background-color: transparent;
}}
QComboBox, QLineEdit, QPlainTextEdit, QListWidget, QDoubleSpinBox, QKeySequenceEdit {{
    background-color: {p['surface']};
    border: 1px solid {p['border']};
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: {p['accent']};
    selection-color: #ffffff;
}}
QComboBox {{
    padding-right: 26px;
}}
QComboBox:hover, QLineEdit:hover, QPlainTextEdit:hover, QListWidget:hover,
QDoubleSpinBox:hover, QKeySequenceEdit:hover {{
    border-color: {p['border_hover']};
}}
QComboBox:focus, QLineEdit:focus, QPlainTextEdit:focus, QListWidget:focus,
QDoubleSpinBox:focus, QKeySequenceEdit:focus {{
    border-color: {p['accent']};
}}
QComboBox QAbstractItemView {{
    background-color: {p['surface']};
    border: 1px solid {p['border']};
    border-radius: 8px;
    selection-background-color: {p['accent']};
    selection-color: #ffffff;
}}
QListWidget::item {{
    padding: 8px 10px;
    border-radius: 6px;
    margin: 2px;
}}
QListWidget::item:selected {{
    background-color: {p['accent']};
    color: #ffffff;
}}
QListWidget::item:hover:!selected {{
    background-color: {p['list_hover']};
}}
QPlainTextEdit {{
    padding: 10px;
}}
QPushButton {{
    background-color: {p['button_bg']};
    border: 1px solid {p['button_border']};
    border-radius: 9px;
    padding: 8px 16px;
    color: {p['text']};
}}
QPushButton:hover {{
    background-color: {p['button_hover_bg']};
    border-color: {p['accent']};
    color: {p['text']};
}}
QPushButton:pressed {{
    background-color: {p['button_pressed_bg']};
    padding-top: 9px;
    padding-bottom: 7px;
}}
QPushButton:disabled {{
    background-color: {p['disabled_bg']};
    color: {p['disabled_text']};
    border-color: {p['disabled_border']};
}}
QPushButton:checked {{
    background-color: {p['checked_bg']};
    border-color: {p['checked_border']};
    color: #ffffff;
}}
QPushButton:checked:hover {{
    background-color: {p['accent_hover']};
}}
QPushButton#primaryButton {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {p['grad_a']}, stop:1 {p['grad_b']});
    border: none;
    color: #ffffff;
    font-weight: 600;
}}
QPushButton#primaryButton:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {p['grad_a_hover']}, stop:1 {p['grad_b_hover']});
}}
QPushButton#primaryButton:pressed {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {p['grad_a_pressed']}, stop:1 {p['grad_b_pressed']});
}}
QPushButton#primaryButton:disabled {{
    background: {p['disabled_bg']};
    color: {p['disabled_text']};
}}
QPushButton#dangerButton {{
    background-color: {p['danger_bg']};
    border-color: {p['danger_border']};
    color: {p['danger_text']};
}}
QPushButton#dangerButton:hover {{
    background-color: {p['danger_hover_bg']};
    border-color: {p['danger']};
    color: {p['danger_hover']};
}}
QPushButton#dangerButton:pressed {{
    background-color: {p['button_pressed_bg']};
}}
QCheckBox {{
    spacing: 8px;
    color: {p['text']};
    background: transparent;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid {p['border_hover']};
    background-color: {p['surface']};
}}
QCheckBox::indicator:hover {{
    border-color: {p['accent']};
}}
QCheckBox::indicator:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {p['grad_a']}, stop:1 {p['grad_b']});
    border-color: {p['grad_b']};
}}
QCheckBox::indicator:disabled {{
    background-color: {p['disabled_bg']};
    border-color: {p['disabled_border']};
}}
QLabel {{
    background: transparent;
}}
QLabel#statusLabel {{
    color: {p['text_dim']};
    font-size: 12px;
}}
QFrame#toolbarCard, QFrame#buttonCard {{
    background: {p['card_bg']};
    border: 1px solid {p['card_border']};
    border-radius: 12px;
}}
QFrame#toolbarCard QLabel {{
    color: {p['text_dim']};
    font-size: 12px;
    font-weight: 600;
}}
QWidget#titleBar {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {p['title_grad_a']}, stop:1 {p['title_grad_b']});
    border: none;
}}
QLabel#titleLabel {{
    color: {p['title_text']};
    font-size: 14px;
    font-weight: 600;
}}
QLabel#titleSubLabel {{
    color: {p['title_sub_color']};
    font-size: 11px;
    font-weight: 400;
}}
QPushButton#winButton, QPushButton#winCloseButton {{
    background: transparent;
    border: none;
    border-radius: 6px;
    color: {p['title_text']};
    padding: 0 12px;
}}
QPushButton#winButton:hover {{
    background: {p['win_hover']};
}}
QPushButton#winButton:pressed {{
    background: {p['win_pressed']};
}}
QPushButton#winCloseButton:hover {{
    background: {p['danger']};
}}
QPushButton#winCloseButton:pressed {{
    background: {p['danger_hover']};
}}
QFrame#accentLine {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {p['grad_a']}, stop:1 {p['grad_b']});
    border: none;
    border-radius: 1px;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {p['scroll_handle']};
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {p['scroll_hover']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: {p['scroll_handle']};
    border-radius: 5px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {p['scroll_hover']};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}
QSplitter::handle {{
    background: {p['splitter']};
}}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}
QToolTip {{
    background-color: {p['tooltip_bg']};
    color: {p['text']};
    border: 1px solid {p['tooltip_border']};
    border-radius: 6px;
    padding: 6px 8px;
}}
QMessageBox QPushButton {{
    min-width: 80px;
}}
"""


def apply_theme(app, theme: str) -> str:
    """应用主题，返回实际生效的主题名。"""
    global current_palette
    theme = theme if theme in PALETTES else "light"
    current_palette = PALETTES[theme]
    app.setStyleSheet(build_qss(current_palette))
    if glow_filter is not None:
        glow_filter.set_accent(
            QColor(current_palette["accent"]), current_palette["glow_alpha"]
        )
    return theme


class ButtonGlowFilter(QObject):
    """鼠标悬停时给按钮加发光上浮效果（全局事件过滤器）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        global glow_filter
        if glow_filter is None:
            glow_filter = self
        self._accent = QColor(99, 102, 241, 150)
        self._data = {}

    def set_accent(self, color: QColor, alpha: int) -> None:
        color = QColor(color)
        color.setAlpha(alpha)
        self._accent = color
        for effect, _blur, _offset in self._data.values():
            effect.setColor(color)

    def eventFilter(self, obj, event) -> bool:
        if isinstance(obj, QPushButton):
            if obj.objectName() in ("winButton", "winCloseButton"):
                return False
            if event.type() == QEvent.Enter:
                self._animate(obj, True)
            elif event.type() == QEvent.Leave:
                self._animate(obj, False)
        return False

    def _ensure(self, btn) -> tuple:
        key = id(btn)
        if key not in self._data:
            btn.setCursor(Qt.PointingHandCursor)
            effect = QGraphicsDropShadowEffect(btn)
            effect.setColor(self._accent)
            effect.setBlurRadius(0)
            effect.setOffset(0, 0)
            btn.setGraphicsEffect(effect)
            blur_anim = QPropertyAnimation(effect, b"blurRadius", btn)
            blur_anim.setDuration(160)
            blur_anim.setEasingCurve(QEasingCurve.OutCubic)
            offset_anim = QPropertyAnimation(effect, b"offset", btn)
            offset_anim.setDuration(160)
            offset_anim.setEasingCurve(QEasingCurve.OutCubic)
            self._data[key] = (effect, blur_anim, offset_anim)
        return self._data[key]

    def _animate(self, btn, on: bool) -> None:
        # 半透明遮罩窗口（选区画框）里不叠加发光，避免合成异常
        if btn.window().testAttribute(Qt.WA_TranslucentBackground):
            return
        effect, blur_anim, offset_anim = self._ensure(btn)
        if on:
            target_blur, target_offset = 22, QPointF(0, 4)
        else:
            target_blur, target_offset = 0, QPointF(0, 0)
        blur_anim.stop()
        blur_anim.setStartValue(effect.blurRadius())
        blur_anim.setEndValue(target_blur)
        blur_anim.start()
        offset_anim.stop()
        offset_anim.setStartValue(effect.offset())
        offset_anim.setEndValue(target_offset)
        offset_anim.start()
