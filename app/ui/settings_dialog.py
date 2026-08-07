"""模型配置管理窗口：新建 / 复制 / 编辑 / 删除 / 切换多套配置。"""

from __future__ import annotations

from typing import Optional

from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QKeySequenceEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.core.config import ConfigManager, ModelConfig
from app.core.i18n import _
from app.core.providers import CUSTOM_PRESET, PROVIDERS, get_preset


class SettingsDialog(QDialog):
    def __init__(self, config_manager: ConfigManager, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.cm = config_manager
        self.setWindowTitle(_("sd_title"))
        self.resize(880, 660)

        self._current_id: Optional[str] = None
        self._dirty = False
        self._snapshot: dict = {}

        self._build_ui()
        self._reload_list()

    # ---------- 界面 ----------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        middle = QHBoxLayout()
        layout.addLayout(middle)

        self.config_list = QListWidget()
        self.config_list.setMaximumWidth(250)
        middle.addWidget(self.config_list)

        form_box = QWidget()
        form = QFormLayout(form_box)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(form_box)
        middle.addWidget(self.scroll_area, 1)

        self.name_edit = QLineEdit()

        self.preset_combo = QComboBox()
        self.preset_combo.setToolTip(_("sd_preset_tip"))
        self.preset_combo.addItem(_("preset_custom"), CUSTOM_PRESET.id)
        for preset in PROVIDERS:
            label = _("preset_ollama") if preset.id == "ollama" else preset.label
            self.preset_combo.addItem(label, preset.id)

        self.base_url_edit = QLineEdit()
        self.base_url_edit.setPlaceholderText(_("placeholder_base_url"))
        self.vision_edit = QLineEdit()
        self.vision_edit.setPlaceholderText(_("placeholder_vision"))
        self.thinking_edit = QLineEdit()
        self.thinking_edit.setPlaceholderText(_("placeholder_thinking"))

        key_row = QHBoxLayout()
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.key_visible_check = QCheckBox(_("sd_show"))
        key_row.addWidget(self.api_key_edit, 1)
        key_row.addWidget(self.key_visible_check)

        self.temp_spin = QDoubleSpinBox()
        self.temp_spin.setRange(-1, 2)
        self.temp_spin.setDecimals(1)
        self.temp_spin.setSingleStep(0.1)
        self.temp_spin.setSpecialValueText(_("sd_temp_default"))
        self.temp_spin.setValue(-1)

        key_answer_row = QHBoxLayout()
        self.hotkey_answer_edit = QKeySequenceEdit()
        self.btn_clear_key_answer = QPushButton(_("sd_clear"))
        key_answer_row.addWidget(self.hotkey_answer_edit, 1)
        key_answer_row.addWidget(self.btn_clear_key_answer)

        key_region_row = QHBoxLayout()
        self.hotkey_region_edit = QKeySequenceEdit()
        self.btn_clear_key_region = QPushButton(_("sd_clear"))
        key_region_row.addWidget(self.hotkey_region_edit, 1)
        key_region_row.addWidget(self.btn_clear_key_region)

        self.note_label = QLabel()
        self.note_label.setWordWrap(True)

        warning_label = QLabel(_("sd_warning"))
        warning_label.setStyleSheet("color: #b45309;")
        warning_label.setWordWrap(True)

        form.addRow(_("sd_name"), self.name_edit)
        form.addRow(_("sd_preset"), self.preset_combo)
        form.addRow(_("sd_base_url"), self.base_url_edit)
        form.addRow(_("sd_vision"), self.vision_edit)
        form.addRow(_("sd_thinking"), self.thinking_edit)
        form.addRow(_("sd_api_key"), key_row)
        form.addRow(_("sd_temp"), self.temp_spin)
        form.addRow(_("sd_hk_answer"), key_answer_row)
        form.addRow(_("sd_hk_region"), key_region_row)
        form.addRow("", self.note_label)
        form.addRow("", warning_label)

        buttons = QHBoxLayout()
        self.btn_new = QPushButton(_("sd_new"))
        self.btn_dup = QPushButton(_("sd_dup"))
        self.btn_save = QPushButton(_("sd_save"))
        self.btn_save.setObjectName("primaryButton")
        self.btn_del = QPushButton(_("sd_delete"))
        self.btn_del.setObjectName("dangerButton")
        self.btn_close = QPushButton(_("sd_close"))
        for btn in (self.btn_new, self.btn_dup, self.btn_save, self.btn_del):
            buttons.addWidget(btn)
        buttons.addStretch(1)
        buttons.addWidget(self.btn_close)
        layout.addLayout(buttons)

        self.status_label = QLabel(_("sd_ready"))
        layout.addWidget(self.status_label)

        # 信号
        self.config_list.currentItemChanged.connect(self._on_select)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        self.name_edit.textChanged.connect(self._mark_dirty)
        self.base_url_edit.textChanged.connect(self._mark_dirty)
        self.vision_edit.textChanged.connect(self._mark_dirty)
        self.thinking_edit.textChanged.connect(self._mark_dirty)
        self.api_key_edit.textChanged.connect(self._mark_dirty)
        self.temp_spin.valueChanged.connect(self._mark_dirty)
        self.key_visible_check.toggled.connect(
            lambda on: self.api_key_edit.setEchoMode(
                QLineEdit.Normal if on else QLineEdit.Password
            )
        )
        self.btn_new.clicked.connect(self._on_new)
        self.btn_dup.clicked.connect(self._on_duplicate)
        self.btn_save.clicked.connect(self._on_save)
        self.btn_del.clicked.connect(self._on_delete)
        self.btn_close.clicked.connect(self._on_close)
        self.btn_clear_key_answer.clicked.connect(
            lambda: self.hotkey_answer_edit.setKeySequence(QKeySequence())
        )
        self.btn_clear_key_region.clicked.connect(
            lambda: self.hotkey_region_edit.setKeySequence(QKeySequence())
        )

        self.hotkey_answer_edit.setKeySequence(
            QKeySequence(self.cm.hotkeys.get("capture_and_answer") or "")
        )
        self.hotkey_region_edit.setKeySequence(
            QKeySequence(self.cm.hotkeys.get("edit_region") or "")
        )

    # ---------- 列表与表单 ----------
    def _reload_list(self, select_id: Optional[str] = None) -> None:
        self.config_list.blockSignals(True)
        self.config_list.clear()
        for config in self.cm.configs:
            self.config_list.addItem(config.name)
        target = select_id or self._current_id or self.cm.current_config_id
        row = next(
            (i for i, c in enumerate(self.cm.configs) if c.id == target), 0
        )
        self.config_list.blockSignals(False)
        self.config_list.setCurrentRow(row)

    def _on_select(self, current, previous) -> None:
        if current is None:
            return
        if self._dirty:
            answer = QMessageBox.question(
                self,
                _("sd_unsaved"),
                _("sd_unsaved_msg"),
            )
            if answer != QMessageBox.Yes:
                self.config_list.blockSignals(True)
                self.config_list.setCurrentItem(previous)
                self.config_list.blockSignals(False)
                return
        config = self.cm.configs[self.config_list.row(current)]
        self._current_id = config.id
        self._load_config(config)

    def _load_config(self, config: ModelConfig) -> None:
        self.name_edit.setText(config.name)
        idx = self.preset_combo.findData(config.preset)
        self.preset_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.base_url_edit.setText(config.base_url)
        self.vision_edit.setText(config.vision_model)
        self.thinking_edit.setText(config.thinking_model)
        self.api_key_edit.setText(config.api_key)
        self.temp_spin.setValue(config.temperature if config.temperature is not None else -1)
        preset = get_preset(config.preset)
        self.note_label.setText(preset.note if preset else "")
        self._dirty = False
        self._snapshot = self._snapshot_of_form()

    def _snapshot_of_form(self) -> dict:
        return {
            "name": self.name_edit.text().strip(),
            "base_url": self.base_url_edit.text().strip(),
            "vision_model": self.vision_edit.text().strip(),
            "thinking_model": self.thinking_edit.text().strip(),
            "api_key": self.api_key_edit.text(),
            "temperature": self.temp_spin.value(),
        }

    def _current_config_from_form(self) -> ModelConfig:
        config = self.cm.get_config(self._current_id) if self._current_id else None
        if config is None:
            preset = get_preset(self.preset_combo.currentData()) or CUSTOM_PRESET
            config = ModelConfig.from_preset(preset)
        config.name = self.name_edit.text().strip()
        config.preset = self.preset_combo.currentData()
        config.provider_type = (
            get_preset(config.preset).provider_type if get_preset(config.preset) else "openai"
        )
        config.base_url = self.base_url_edit.text().strip()
        config.vision_model = self.vision_edit.text().strip()
        config.thinking_model = self.thinking_edit.text().strip()
        config.api_key = self.api_key_edit.text()
        temp = self.temp_spin.value()
        config.temperature = None if temp == -1 else temp
        return config

    def _mark_dirty(self, *_args) -> None:
        self._dirty = True

    def _on_preset_changed(self, index: int) -> None:
        preset = get_preset(self.preset_combo.itemData(index)) or CUSTOM_PRESET
        self.base_url_edit.setText(preset.base_url)
        self.vision_edit.setText(preset.default_vision_model)
        self.thinking_edit.setText(preset.default_thinking_model)
        self.note_label.setText(preset.note)
        self._dirty = True

    # ---------- 操作 ----------
    def _on_new(self) -> None:
        preset = get_preset(self.preset_combo.currentData()) or CUSTOM_PRESET
        config = ModelConfig.from_preset(preset)
        if not config.name:
            config.name = _("preset_custom")
        self.cm.upsert(config)
        self._current_id = config.id
        self._reload_list(config.id)
        self.status_label.setText(_("sd_newed", name=config.name))

    def _on_duplicate(self) -> None:
        if not self._current_id:
            return
        copy = self.cm.duplicate(self._current_id)
        if copy:
            self._current_id = copy.id
            self._reload_list(copy.id)
            self._load_config(copy)
            self.status_label.setText(_("sd_duped"))

    def _on_save(self) -> None:
        config = self._current_config_from_form()
        if not config.name:
            QMessageBox.warning(self, _("sd_missing"), _("sd_name_required"))
            return
        if not config.base_url or not config.vision_model or not config.thinking_model:
            QMessageBox.warning(self, _("sd_missing"), _("sd_fields_required"))
            return
        preset = get_preset(config.preset)
        if preset and preset.needs_key and not config.api_key:
            answer = QMessageBox.question(
                self, _("sd_key_empty"), _("sd_key_empty_msg")
            )
            if answer != QMessageBox.Yes:
                return
        self.cm.upsert(config)
        self._current_id = config.id
        self._dirty = False
        self._snapshot = self._snapshot_of_form()
        self._reload_list(config.id)
        self._apply_hotkeys()
        self.status_label.setText(_("sd_saved", name=config.name))

    def _on_delete(self) -> None:
        if len(self.cm.configs) <= 1:
            QMessageBox.warning(self, _("sd_min_one"), _("sd_min_one_msg"))
            return
        config = self.cm.get_config(self._current_id) if self._current_id else None
        if not config:
            return
        answer = QMessageBox.question(
            self, _("sd_delete_q"), _("sd_delete_q_msg", name=config.name)
        )
        if answer != QMessageBox.Yes:
            return
        self.cm.delete(config.id)
        self._current_id = self.cm.current_config_id
        self._reload_list()
        self.status_label.setText(_("sd_deleted"))

    def _on_close(self) -> None:
        if self._dirty:
            answer = QMessageBox.question(
                self, _("sd_unsaved"), _("sd_close_q")
            )
            if answer != QMessageBox.Yes:
                return
        self._apply_hotkeys()
        self.accept()

    def _apply_hotkeys(self) -> None:
        self.cm.hotkeys["capture_and_answer"] = self.hotkey_answer_edit.keySequence().toString()
        self.cm.hotkeys["edit_region"] = self.hotkey_region_edit.keySequence().toString()
        self.cm.save()
