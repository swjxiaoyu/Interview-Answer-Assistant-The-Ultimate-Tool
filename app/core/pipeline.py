"""回答管线：后台线程执行 视觉转写 → 思考作答。"""

from __future__ import annotations

import threading

from PySide6.QtCore import QThread, Signal

from app.core.api_client import ApiError, Cancelled, call_thinking, call_vision
from app.core.config import ConfigManager
from app.core.i18n import _
from app.core.providers import get_preset


def check_config_ready(cfg, stage_key: str) -> str | None:
    """检查配置是否可用，返回错误信息（None 表示可用）。"""
    display = _("stage_vision") if stage_key == "vision" else _("stage_thinking")
    if cfg is None:
        return _("pipe_no_config", stage=display)
    model = cfg.vision_model if stage_key == "vision" else cfg.thinking_model
    if not cfg.base_url or not model:
        return _("pipe_incomplete", stage=display)
    preset = get_preset(cfg.preset)
    if preset is None or preset.needs_key:
        if not cfg.api_key:
            return _("pipe_no_key", stage=display)
    return None


class AnswerWorker(QThread):
    """在后台线程中完成一次完整的回答流程。"""

    status_changed = Signal(str)
    vision_ready = Signal(str)
    reasoning_ready = Signal(str)
    thinking_ready = Signal(str)
    failed = Signal(str)
    finished_ok = Signal(dict)

    def __init__(self, config_manager: ConfigManager, image_path: str, parent=None):
        super().__init__(parent)
        self.cm = config_manager
        self.image_path = image_path
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def is_cancelled(self) -> bool:
        return self._cancel.is_set()

    def run(self) -> None:
        try:
            vision_cfg = self.cm.get_vision_config()
            thinking_cfg = self.cm.get_thinking_config()
            for cfg, stage_key in (
                (vision_cfg, "vision"),
                (thinking_cfg, "thinking"),
            ):
                error = check_config_ready(cfg, stage_key)
                if error:
                    self.failed.emit(error)
                    return

            self.status_changed.emit(_("status_vision"))
            vision_text = call_vision(vision_cfg, self.image_path, self._cancel)
            self._check_cancel()
            if not vision_text.strip():
                raise ApiError(_("api_no_vision_text"))
            self.vision_ready.emit(vision_text)

            self.status_changed.emit(_("status_thinking"))
            answer, reasoning = call_thinking(thinking_cfg, vision_text, self._cancel)
            self._check_cancel()
            if reasoning and reasoning.strip():
                self.reasoning_ready.emit(reasoning.strip())
            if not answer.strip():
                raise ApiError(_("api_no_answer"))
            self.thinking_ready.emit(answer.strip())
            self.finished_ok.emit(
                {
                    "vision_text": vision_text,
                    "reasoning": reasoning.strip() if reasoning else "",
                    "answer": answer.strip(),
                }
            )
        except Cancelled:
            self.status_changed.emit(_("status_cancelled"))
        except ApiError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # 兜底，避免后台线程静默崩溃
            self.failed.emit(_("err_generic", err=f"{exc.__class__.__name__}: {exc}"))

    def _check_cancel(self) -> None:
        if self._cancel.is_set():
            raise Cancelled()
