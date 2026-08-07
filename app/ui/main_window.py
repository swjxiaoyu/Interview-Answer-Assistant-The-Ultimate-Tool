"""主窗口。v0.1 阶段：界面骨架 + 模型配置管理。"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QRect, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from app.core.config import ConfigManager
from app.core import i18n
from app.core.history import HistoryManager
from app.core.hotkey import HotkeyManager
from app.core.i18n import _
from app.core.pipeline import AnswerWorker
from app.core.screenshot import capture_region
from app.ui.history_dialog import HistoryDialog
from app.ui.region_selector import RegionSelector
from app.ui.settings_dialog import SettingsDialog
from app.ui.title_bar import TitleBar
from app.ui.theme import apply_theme


class MainWindow(QWidget):
    def __init__(self, config_manager: ConfigManager, history_manager=None):
        super().__init__()
        self.cm = config_manager
        self.history = history_manager or HistoryManager()
        self.setWindowTitle(_("app_title"))
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setMinimumSize(720, 520)
        self.resize(780, 620)
        self._worker = None
        self._last_result: dict = {}
        self._last_capture_path = None
        self._hotkeys = HotkeyManager(self)
        self._resize_margin = 6
        self._resize_edge = None
        self._resize_origin = None
        self._resize_geom = None
        self._corners_applied = False

        self._build_ui()
        self._sync_config_combos()
        self._sync_checkboxes()
        self._refresh_region_ui()
        self._apply_ontop_from_config()
        self._hotkeys.capture_triggered.connect(self._capture_and_answer)
        self._hotkeys.edit_region_triggered.connect(self._select_region)
        self._start_hotkeys()
        self._sync_theme_button()
        self._sync_language_button()

    # ---------- 界面 ----------
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.title_bar = TitleBar(self)
        outer.addWidget(self.title_bar)

        content = QWidget()
        content.setObjectName("contentArea")
        content.setMouseTracking(True)
        content.installEventFilter(self)
        self._resize_area = content

        root = QVBoxLayout(content)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # 顶部卡片：模型配置切换 + 设置 + 置顶
        top_card = QFrame()
        top_card.setObjectName("toolbarCard")
        top = QHBoxLayout(top_card)
        top.setContentsMargins(12, 10, 12, 10)
        self.lbl_vision = QLabel(_("vision_model"))
        top.addWidget(self.lbl_vision)
        self.combo_vision = QComboBox()
        self.combo_vision.setMinimumWidth(210)
        top.addWidget(self.combo_vision)
        top.addSpacing(12)
        self.lbl_thinking = QLabel(_("thinking_model"))
        top.addWidget(self.lbl_thinking)
        self.combo_thinking = QComboBox()
        self.combo_thinking.setMinimumWidth(210)
        top.addWidget(self.combo_thinking)
        top.addStretch(1)
        self.btn_settings = QPushButton(_("btn_settings"))
        top.addWidget(self.btn_settings)
        self.btn_pin = QPushButton(_("btn_pin"))
        self.btn_pin.setCheckable(True)
        self.btn_pin.setToolTip(_("tip_pin"))
        top.addWidget(self.btn_pin)
        root.addWidget(top_card)

        # 按钮卡片
        btn_card = QFrame()
        btn_card.setObjectName("buttonCard")
        btn_row = QHBoxLayout(btn_card)
        btn_row.setContentsMargins(12, 10, 12, 10)
        self.btn_region = QPushButton(_("btn_select_region"))
        self.btn_region.setToolTip(_("tip_region"))

        self.btn_answer = QPushButton(_("btn_capture_answer"))
        self.btn_answer.setToolTip(_("tip_answer"))
        self.btn_answer.setObjectName("primaryButton")

        self.btn_cancel = QPushButton(_("btn_cancel"))
        self.btn_cancel.setToolTip(_("tip_cancel"))
        self.btn_cancel.setObjectName("dangerButton")
        self.btn_cancel.setEnabled(False)

        self.btn_clear = QPushButton(_("btn_clear"))
        self.btn_copy = QPushButton(_("btn_copy"))
        self.btn_history = QPushButton(_("btn_history"))
        for btn in (
            self.btn_region,
            self.btn_answer,
            self.btn_cancel,
            self.btn_clear,
            self.btn_copy,
            self.btn_history,
        ):
            btn_row.addWidget(btn)
        btn_row.addStretch(1)
        root.addWidget(btn_card)

        # 选项行
        opt_row = QHBoxLayout()
        self.chk_vision = QCheckBox(_("chk_vision"))
        self.chk_thinking = QCheckBox(_("chk_thinking"))
        opt_row.addWidget(self.chk_vision)
        opt_row.addWidget(self.chk_thinking)
        opt_row.addStretch(1)
        root.addLayout(opt_row)

        # 渐变装饰线
        accent_line = QFrame()
        accent_line.setObjectName("accentLine")
        accent_line.setFixedHeight(2)
        root.addWidget(accent_line)

        # 输出文本框
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setPlaceholderText(_("output_placeholder"))
        self.output.setFont(QFont("Microsoft YaHei", 11))
        root.addWidget(self.output, 1)

        # 状态栏
        status = QHBoxLayout()
        self.lbl_config = QLabel()
        self.lbl_region = QLabel(_("status_region_none"))
        self.lbl_state = QLabel()
        for label in (self.lbl_config, self.lbl_region, self.lbl_state):
            label.setObjectName("statusLabel")
        status.addWidget(self.lbl_config)
        status.addStretch(1)
        status.addWidget(self.lbl_region)
        status.addStretch(1)
        status.addWidget(self.lbl_state)
        root.addLayout(status)

        # 信号
        self.combo_vision.currentIndexChanged.connect(self._on_vision_changed)
        self.combo_thinking.currentIndexChanged.connect(self._on_thinking_changed)
        self.btn_region.clicked.connect(self._select_region)
        self.btn_answer.clicked.connect(self._capture_and_answer)
        self.btn_cancel.clicked.connect(self._cancel_request)
        self.btn_settings.clicked.connect(self._open_settings)
        self.btn_pin.toggled.connect(self._toggle_ontop)
        self.btn_history.clicked.connect(self._open_history)
        self.title_bar.btn_theme.clicked.connect(self._toggle_theme)
        self.title_bar.btn_lang.clicked.connect(self._toggle_language)
        self.btn_clear.clicked.connect(self._clear_output)
        self.btn_copy.clicked.connect(self._copy_answer)
        self.chk_vision.toggled.connect(self._toggle_vision_display)
        self.chk_thinking.toggled.connect(self._toggle_thinking_display)
        outer.addWidget(content, 1)

        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            self.move(
                avail.center().x() - self.width() // 2,
                avail.center().y() - self.height() // 2,
            )

    # ---------- 无边框窗口：边缘缩放 ----------
    def _edge_at(self, pos, rect=None) -> str | None:
        rect = rect or self.rect()
        margin = self._resize_margin
        x, y = pos.x(), pos.y()
        left = x <= margin
        right = x >= rect.width() - margin
        bottom = y >= rect.height() - margin
        if left and bottom:
            return "bl"
        if right and bottom:
            return "br"
        if left:
            return "l"
        if right:
            return "r"
        if bottom:
            return "b"
        return None

    def eventFilter(self, obj, event) -> bool:
        if obj is self._resize_area:
            if event.type() == QEvent.MouseButtonPress:
                if event.button() == Qt.LeftButton:
                    edge = self._edge_at(event.position().toPoint(), obj.rect())
                    if edge and not self.title_bar.is_maximized():
                        self._resize_edge = edge
                        self._resize_origin = event.globalPosition().toPoint()
                        self._resize_geom = self.geometry()
                        return True
            elif event.type() == QEvent.MouseMove:
                if self._resize_edge and self._resize_origin and self._resize_geom:
                    delta = event.globalPosition().toPoint() - self._resize_origin
                    geo = QRect(self._resize_geom)
                    min_w, min_h = self.minimumWidth(), self.minimumHeight()
                    if "r" in self._resize_edge:
                        geo.setWidth(max(min_w, self._resize_geom.width() + delta.x()))
                    if "b" in self._resize_edge:
                        geo.setHeight(max(min_h, self._resize_geom.height() + delta.y()))
                    if "l" in self._resize_edge:
                        new_left = min(
                            self._resize_geom.x() + delta.x(),
                            self._resize_geom.right() - min_w,
                        )
                        geo.setLeft(new_left)
                    self.setGeometry(geo)
                    return True
                edge = self._edge_at(event.position().toPoint(), obj.rect())
                cursors = {
                    "l": Qt.SizeHorCursor,
                    "r": Qt.SizeHorCursor,
                    "b": Qt.SizeVerCursor,
                    "bl": Qt.SizeBDiagCursor,
                    "br": Qt.SizeFDiagCursor,
                }
                self.setCursor(cursors.get(edge, Qt.ArrowCursor))
            elif event.type() == QEvent.MouseButtonRelease:
                self._resize_edge = None
                self._resize_origin = None
                self._resize_geom = None
                self.setCursor(Qt.ArrowCursor)
        return super().eventFilter(obj, event)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._corners_applied:
            self._corners_applied = True
            self._apply_round_corners()

    def _apply_round_corners(self) -> None:
        """Windows 11 下让无边框窗口四角圆润。"""
        try:
            import ctypes

            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            value = ctypes.c_int(2)  # DWMWCP_ROUND
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                int(self.winId()),
                DWMWA_WINDOW_CORNER_PREFERENCE,
                ctypes.byref(value),
                ctypes.sizeof(value),
            )
        except Exception:
            pass

    # ---------- 行为 ----------
    def _sync_config_combos(self) -> None:
        self.combo_vision.blockSignals(True)
        self.combo_thinking.blockSignals(True)
        self.combo_vision.clear()
        self.combo_thinking.clear()
        for config in self.cm.configs:
            self.combo_vision.addItem(f"{config.name}（{config.vision_model}）", config.id)
            self.combo_thinking.addItem(f"{config.name}（{config.thinking_model}）", config.id)
        idx = self.combo_vision.findData(self.cm.current_vision_config_id)
        self.combo_vision.setCurrentIndex(idx if idx >= 0 else 0)
        idx = self.combo_thinking.findData(self.cm.current_thinking_config_id)
        self.combo_thinking.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_vision.blockSignals(False)
        self.combo_thinking.blockSignals(False)

    def _sync_checkboxes(self) -> None:
        self.chk_vision.setChecked(bool(self.cm.ui.get("show_vision_text", False)))
        self.chk_thinking.setChecked(bool(self.cm.ui.get("show_thinking", False)))

    def _on_vision_changed(self, _index: int) -> None:
        config_id = self.combo_vision.currentData()
        if config_id:
            self.cm.set_vision_config(config_id)
        self._update_status(_("status_ready"))

    def _on_thinking_changed(self, _index: int) -> None:
        config_id = self.combo_thinking.currentData()
        if config_id:
            self.cm.set_thinking_config(config_id)
        self._update_status(_("status_ready"))

    def _open_settings(self) -> None:
        dialog = SettingsDialog(self.cm, self)
        dialog.exec()
        self._sync_config_combos()
        self._refresh_region_ui()
        self._start_hotkeys()

    # ---------- 选区与截图 ----------
    def _refresh_region_ui(self) -> None:
        region = self.cm.get_region()
        if region:
            self.btn_region.setText(_("btn_modify_region"))
            self.lbl_region.setText(
                _(
                    "status_region",
                    x=region["x"],
                    y=region["y"],
                    w=region["w"],
                    h=region["h"],
                )
            )
        else:
            self.btn_region.setText(_("btn_select_region"))
            self.lbl_region.setText(_("status_region_none"))

    def _select_region(self) -> None:
        selector = RegionSelector(self.cm.get_region(), self)

        def on_confirm(region_dict: dict) -> None:
            self.cm.set_region(
                region_dict["x"], region_dict["y"], region_dict["w"], region_dict["h"]
            )
            self._refresh_region_ui()
            self._update_status(_("status_region_locked"))

        def on_cancel() -> None:
            self._update_status(_("status_region_cancelled"))

        selector.region_confirmed.connect(on_confirm)
        selector.region_cancelled.connect(on_cancel)
        self._selector = selector
        selector.show()
        selector.activateWindow()

    def _capture_and_answer(self) -> None:
        if self._worker and self._worker.isRunning():
            return
        region = self.cm.get_region()
        if not region:
            self._update_status(_("status_please_select_region"))
            return
        self._update_status(_("status_capturing"))
        path = capture_region(region)
        if not path:
            self._update_status(_("status_capture_failed"))
            return
        self._last_capture_path = path

        self.output.clear()
        self._last_result = {}
        self._set_busy(True)
        worker = AnswerWorker(self.cm, path, self)
        self._worker = worker
        worker.status_changed.connect(self._update_status)
        worker.vision_ready.connect(self._on_vision_ready)
        worker.reasoning_ready.connect(self._on_reasoning_ready)
        worker.thinking_ready.connect(self._on_thinking_ready)
        worker.failed.connect(self._on_pipeline_failed)
        worker.finished_ok.connect(self._on_pipeline_done)
        worker.finished.connect(self._on_worker_finished)
        worker.start()

    def _cancel_request(self) -> None:
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._update_status(_("status_cancelling"))

    def _set_busy(self, busy: bool) -> None:
        self.btn_answer.setEnabled(not busy)
        self.btn_cancel.setEnabled(busy)
        self.btn_region.setEnabled(not busy)

    def _render_output(self) -> None:
        lines: list[str] = []
        result = self._last_result
        if self.cm.ui.get("show_vision_text", False) and result.get("vision_text"):
            lines.extend([_("section_vision"), result["vision_text"], ""])
        if self.cm.ui.get("show_thinking", False) and result.get("reasoning"):
            lines.extend([_("section_thinking"), result["reasoning"], ""])
        if result.get("answer"):
            lines.extend([_("section_answer"), result["answer"], ""])
        if result.get("error"):
            lines.append(_("section_error", msg=result["error"]))
        self.output.setPlainText("\n".join(lines))
        bar = self.output.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _on_vision_ready(self, text: str) -> None:
        self._last_result["vision_text"] = text
        self._render_output()

    def _on_reasoning_ready(self, text: str) -> None:
        self._last_result["reasoning"] = text
        self._render_output()

    def _on_thinking_ready(self, text: str) -> None:
        self._last_result["answer"] = text
        self._render_output()

    def _on_pipeline_failed(self, message: str) -> None:
        self._last_result["error"] = message
        self._render_output()
        self._update_status(_("status_error"))

    def _clear_output(self) -> None:
        self._last_result = {}
        self.output.clear()

    def _toggle_vision_display(self, on: bool) -> None:
        self._set_ui_pref("show_vision_text", on)
        self._render_output()

    def _toggle_thinking_display(self, on: bool) -> None:
        self._set_ui_pref("show_thinking", on)
        self._render_output()

    def _on_pipeline_done(self, result: dict) -> None:
        vision_cfg = self.cm.get_vision_config()
        thinking_cfg = self.cm.get_thinking_config()
        try:
            self.history.add(
                vision_config=vision_cfg.name if vision_cfg else "",
                thinking_config=thinking_cfg.name if thinking_cfg else "",
                source_image=self._last_capture_path,
                vision_text=result.get("vision_text", ""),
                reasoning=result.get("reasoning", ""),
                answer=result.get("answer", ""),
            )
        except Exception as exc:  # 历史保存失败不应影响主流程
            self._update_status(_("status_history_fail", err=exc))
            return
        self._update_status(_("status_done"))

    def _on_worker_finished(self) -> None:
        self._set_busy(False)

    def _toggle_ontop(self, on: bool) -> None:
        self.setWindowFlag(Qt.WindowStaysOnTopHint, on)
        self.show()
        self._set_ui_pref("always_on_top", on)

    def _apply_ontop_from_config(self) -> None:
        self.btn_pin.setChecked(bool(self.cm.ui.get("always_on_top", False)))

    def _start_hotkeys(self) -> None:
        self._hotkeys.start(self.cm.hotkeys)
        if self._hotkeys.last_error:
            self._update_status(_("status_hotkey_error", msg=self._hotkeys.last_error))
            QMessageBox.warning(
                self,
                _("hk_error_title"),
                _("hk_error_msg", err=self._hotkeys.last_error),
            )
            return
        active = []
        if self.cm.hotkeys.get("capture_and_answer"):
            active.append(_("hk_label_capture") + self.cm.hotkeys["capture_and_answer"])
        if self.cm.hotkeys.get("edit_region"):
            active.append(_("hk_label_region") + self.cm.hotkeys["edit_region"])
        if active:
            self._update_status(
                _(
                    "status_ready_hotkeys",
                    a=active[0],
                    b=active[1] if len(active) > 1 else "",
                )
            )
        else:
            self._update_status(_("status_ready"))

    def _open_history(self) -> None:
        dialog = HistoryDialog(self.history, self)
        dialog.exec()

    def _sync_theme_button(self) -> None:
        current = self.cm.ui.get("theme", "light")
        self.title_bar.btn_theme.setText(
            _("tb_theme_light") if current == "light" else _("tb_theme_dark")
        )
        self.title_bar.btn_theme.setToolTip(_("tb_tip_theme"))

    def _sync_language_button(self) -> None:
        self.title_bar.btn_lang.setText("中" if i18n.current_lang == "en" else "EN")
        self.title_bar.btn_lang.setToolTip(_("tb_tip_lang"))

    def retranslate(self) -> None:
        self.setWindowTitle(_("app_title"))
        self.lbl_vision.setText(_("vision_model"))
        self.lbl_thinking.setText(_("thinking_model"))
        self.btn_region.setText(
            _("btn_modify_region") if self.cm.get_region() else _("btn_select_region")
        )
        self.btn_region.setToolTip(_("tip_region"))
        self.btn_answer.setText(_("btn_capture_answer"))
        self.btn_answer.setToolTip(_("tip_answer"))
        self.btn_cancel.setText(_("btn_cancel"))
        self.btn_cancel.setToolTip(_("tip_cancel"))
        self.btn_clear.setText(_("btn_clear"))
        self.btn_copy.setText(_("btn_copy"))
        self.btn_history.setText(_("btn_history"))
        self.btn_settings.setText(_("btn_settings"))
        self.btn_pin.setText(_("btn_pin"))
        self.btn_pin.setToolTip(_("tip_pin"))
        self.chk_vision.setText(_("chk_vision"))
        self.chk_thinking.setText(_("chk_thinking"))
        self.output.setPlaceholderText(_("output_placeholder"))
        self.title_bar.retranslate()
        self._sync_theme_button()
        self._sync_language_button()
        self._refresh_region_ui()
        self._update_status(_("status_ready"))

    def _toggle_theme(self) -> None:
        current = self.cm.ui.get("theme", "light")
        new_theme = "dark" if current == "light" else "light"
        self.cm.ui["theme"] = new_theme
        self.cm.save()
        apply_theme(QApplication.instance(), new_theme)
        self._sync_theme_button()
        self._update_status(_("status_theme_switched"))

    def _toggle_language(self) -> None:
        new_lang = "en" if i18n.current_lang == "zh" else "zh"
        i18n.set_lang(new_lang)
        self.cm.ui["language"] = new_lang
        self.cm.save()
        self.retranslate()

    def closeEvent(self, event) -> None:
        self._hotkeys.stop()
        super().closeEvent(event)

    def _copy_answer(self) -> None:
        text = self.output.toPlainText()
        if not text:
            self._update_status(_("status_empty_box"))
            return
        self.output.copy()
        self._update_status(_("status_copied"))

    def _set_ui_pref(self, key: str, value: bool) -> None:
        self.cm.ui[key] = value
        self.cm.save()

    def _update_status(self, state: str = "") -> None:
        vision = self.cm.get_vision_config()
        thinking = self.cm.get_thinking_config()
        if vision and thinking:
            self.lbl_config.setText(
                _(
                    "status_models",
                    v=vision.name,
                    vm=vision.vision_model,
                    t=thinking.name,
                    tm=thinking.thinking_model,
                )
            )
        else:
            self.lbl_config.setText(_("status_no_config"))
        self.lbl_state.setText(state)
