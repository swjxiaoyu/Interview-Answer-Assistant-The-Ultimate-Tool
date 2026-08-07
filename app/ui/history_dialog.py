"""历史记录窗口：查看、复制回答、删除、清空。"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from app.core.history import HistoryManager
from app.core.i18n import _


class HistoryDialog(QDialog):
    def __init__(self, history: HistoryManager, parent=None):
        super().__init__(parent)
        self.history = history
        self.setWindowTitle(_("hd_title"))
        self.resize(860, 560)
        self._records: list[dict] = []
        self._build_ui()
        self._load()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        splitter = QSplitter()
        layout.addWidget(splitter, 1)

        self.list = QListWidget()
        splitter.addWidget(self.list)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        self.image_label = QLabel(_("hd_no_preview"))
        self.image_label.setFixedHeight(180)
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet(
            "background-color: #f0f0f0; border: 1px solid #cccccc;"
        )
        right_layout.addWidget(self.image_label)

        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        right_layout.addWidget(self.detail, 1)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        buttons = QHBoxLayout()
        self.btn_copy = QPushButton(_("hd_copy"))
        self.btn_delete = QPushButton(_("hd_delete"))
        self.btn_delete.setObjectName("dangerButton")
        self.btn_clear = QPushButton(_("hd_clear"))
        self.btn_refresh = QPushButton(_("hd_refresh"))
        self.btn_close = QPushButton(_("hd_close"))
        for btn in (self.btn_copy, self.btn_delete, self.btn_clear, self.btn_refresh):
            buttons.addWidget(btn)
        buttons.addStretch(1)
        buttons.addWidget(self.btn_close)
        layout.addLayout(buttons)

        self.list.currentRowChanged.connect(self._on_select)
        self.btn_copy.clicked.connect(self._copy_answer)
        self.btn_delete.clicked.connect(self._delete_selected)
        self.btn_clear.clicked.connect(self._clear_all)
        self.btn_refresh.clicked.connect(self._load)
        self.btn_close.clicked.connect(self.accept)

    def _load(self) -> None:
        self._records = self.history.list()
        self.list.blockSignals(True)
        self.list.clear()
        for record in self._records:
            preview = (record["answer"] or "").replace("\n", " ")[:40]
            self.list.addItem(
                _(
                    "hd_preview",
                    ts=record["ts"],
                    vc=record["vision_config"],
                    tc=record["thinking_config"],
                    preview=preview,
                )
            )
        self.list.blockSignals(False)
        if self._records:
            self.list.setCurrentRow(0)
        else:
            self.detail.clear()
            self.image_label.setPixmap(QPixmap())
            self.image_label.setText(_("hd_no_preview"))

    def _current(self) -> dict | None:
        row = self.list.currentRow()
        if row < 0 or row >= len(self._records):
            return None
        return self._records[row]

    def _on_select(self, _row: int) -> None:
        record = self._current()
        if not record:
            return
        lines = [
            _("hd_time") + record["ts"],
            _("hd_vision_cfg") + record["vision_config"],
            _("hd_thinking_cfg") + record["thinking_config"],
        ]
        if record["image_path"]:
            lines.append(_("hd_image") + record["image_path"])
        if record["vision_text"]:
            lines += ["", _("section_vision"), record["vision_text"]]
        if record["reasoning"]:
            lines += ["", _("section_thinking"), record["reasoning"]]
        if record["answer"]:
            lines += ["", _("section_answer"), record["answer"]]
        self.detail.setPlainText("\n".join(lines))

        image_path = record["image_path"]
        if image_path and Path(image_path).exists():
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    self.image_label.width(),
                    self.image_label.height(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
                self.image_label.setPixmap(scaled)
                self.image_label.setText("")
                return
        self.image_label.setPixmap(QPixmap())
        self.image_label.setText(_("hd_no_preview"))

    def _copy_answer(self) -> None:
        record = self._current()
        if record and record.get("answer"):
            QApplication.clipboard().setText(record["answer"])
        elif record:
            QMessageBox.information(self, _("hd_title"), _("hd_no_answer"))

    def _delete_selected(self) -> None:
        record = self._current()
        if not record:
            return
        answer = QMessageBox.question(
            self, _("hd_delete_q"), _("hd_delete_q_msg", ts=record["ts"])
        )
        if answer != QMessageBox.Yes:
            return
        self.history.delete(int(record["id"]))
        self._load()

    def _clear_all(self) -> None:
        if not self._records:
            return
        answer = QMessageBox.question(
            self, _("hd_clear_title"), _("hd_clear_msg")
        )
        if answer != QMessageBox.Yes:
            return
        self.history.clear()
        self._load()
