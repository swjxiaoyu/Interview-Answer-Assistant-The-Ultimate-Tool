"""全局快捷键：pynput 监听，Qt 信号桥接回主线程。"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

_KEY_MAP = {
    "return": "enter",
    "space": "space",
    "esc": "esc",
    "tab": "tab",
    "backspace": "backspace",
    "delete": "delete",
    "insert": "insert",
    "home": "home",
    "end": "end",
    "pageup": "page_up",
    "pagedown": "page_down",
    "up": "up",
    "down": "down",
    "left": "left",
    "right": "right",
    "printscr": "print_screen",
    "scrolllock": "scroll_lock",
    "capslock": "caps_lock",
    "numlock": "num_lock",
}


def qkeyseq_to_pynput(qt_string: str) -> str:
    """把 QKeySequenceEdit 的字符串（如 Ctrl+Shift+A）转成 pynput 格式。

    pynput 要求非单字符键用尖括号包裹：<ctrl>+<shift>+<f9>。
    """
    if not qt_string:
        return ""
    parts = []
    for part in qt_string.split("+"):
        key = part.strip().lower()
        if key in ("win", "meta"):
            key = "cmd"
        key = _KEY_MAP.get(key, key)
        if len(key) == 1 and key.isalnum():
            parts.append(key)
        else:
            parts.append(f"<{key}>")
    return "+".join(parts)


class HotkeyManager(QObject):
    capture_triggered = Signal()
    edit_region_triggered = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._listener = None
        self.last_error: str | None = None

    def start(self, hotkeys: dict) -> None:
        self.stop()
        mapping = {}
        parsed = qkeyseq_to_pynput(hotkeys.get("capture_and_answer") or "")
        if parsed:
            mapping[parsed] = self._on_capture
        parsed = qkeyseq_to_pynput(hotkeys.get("edit_region") or "")
        if parsed:
            mapping[parsed] = self._on_edit_region
        self.last_error = None
        if not mapping:
            return
        try:
            from pynput import keyboard

            self._listener = keyboard.GlobalHotKeys(mapping)
            self._listener.start()
        except Exception as exc:  # 全局钩子可能因权限/环境失败，不崩溃
            self.last_error = str(exc)
            self._listener = None

    def stop(self) -> None:
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None

    def _on_capture(self) -> None:
        self.capture_triggered.emit()

    def _on_edit_region(self) -> None:
        self.edit_region_triggered.emit()
