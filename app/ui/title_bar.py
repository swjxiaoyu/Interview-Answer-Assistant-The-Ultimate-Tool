"""自定义无边框标题栏：拖动移动、双击最大化、最小化/最大化/关闭。"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QStyle, QWidget

from app.core.i18n import _


class TitleBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("titleBar")
        self.setFixedHeight(42)
        self._drag_offset: QPoint | None = None
        self._maximized = False
        self._normal_geometry = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 10, 0)
        layout.setSpacing(8)

        self.title_label = QLabel()
        self.title_label.setObjectName("titleLabel")
        layout.addWidget(self.title_label)
        layout.addSpacing(6)
        self.subtitle_label = QLabel("By Kirishima Sawa")
        self.subtitle_label.setObjectName("titleSubLabel")
        layout.addWidget(self.subtitle_label)
        layout.addStretch(1)

        self.btn_theme = QPushButton()
        self.btn_theme.setObjectName("winButton")
        self.btn_theme.setFixedSize(64, 30)
        layout.addWidget(self.btn_theme)

        self.btn_lang = QPushButton()
        self.btn_lang.setObjectName("winButton")
        self.btn_lang.setFixedSize(44, 30)
        layout.addWidget(self.btn_lang)

        style = self.style()
        self.btn_min = QPushButton()
        self.btn_min.setObjectName("winButton")
        self.btn_min.setIcon(style.standardIcon(QStyle.SP_TitleBarMinButton))

        self.btn_max = QPushButton()
        self.btn_max.setObjectName("winButton")
        self.btn_max.setIcon(style.standardIcon(QStyle.SP_TitleBarMaxButton))

        self.btn_close = QPushButton()
        self.btn_close.setObjectName("winCloseButton")
        self.btn_close.setIcon(style.standardIcon(QStyle.SP_TitleBarCloseButton))

        for btn in (self.btn_min, self.btn_max, self.btn_close):
            btn.setFixedSize(36, 30)
            btn.setFocusPolicy(Qt.NoFocus)
            layout.addWidget(btn)

        self.btn_min.clicked.connect(self._minimize)
        self.btn_max.clicked.connect(self._toggle_maximize)
        self.btn_close.clicked.connect(self._close_window)
        self.retranslate()

    def retranslate(self) -> None:
        self.title_label.setText(_("app_title"))
        self.btn_min.setToolTip(_("tb_min"))
        self.btn_max.setToolTip(_("tb_restore") if self._maximized else _("tb_max"))
        self.btn_close.setToolTip(_("tb_close"))

    def is_maximized(self) -> bool:
        return self._maximized

    def _window(self) -> QWidget:
        return self.window()

    def _minimize(self) -> None:
        self._window().showMinimized()

    def _toggle_maximize(self) -> None:
        win = self._window()
        if self._maximized:
            if self._normal_geometry is not None:
                win.setGeometry(self._normal_geometry)
            self._maximized = False
            self.btn_max.setToolTip(_("tb_max"))
            self.btn_max.setIcon(self.style().standardIcon(QStyle.SP_TitleBarMaxButton))
        else:
            self._normal_geometry = win.geometry()
            win.setGeometry(win.screen().availableGeometry())
            self._maximized = True
            self.btn_max.setToolTip(_("tb_restore"))
            self.btn_max.setIcon(self.style().standardIcon(QStyle.SP_TitleBarNormalButton))

    def _close_window(self) -> None:
        self._window().close()

    # ---------- 拖动移动 ----------
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self._maximized:
            self._drag_offset = (
                event.globalPosition().toPoint()
                - self._window().frameGeometry().topLeft()
            )
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and not self._maximized:
            self._window().move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._toggle_maximize()
        super().mouseDoubleClickEvent(event)
