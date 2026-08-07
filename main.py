"""面试神秘大法 — 程序入口。"""

import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from app.core import i18n
from app.core.config import ConfigManager
from app.ui.main_window import MainWindow
from app.ui import theme as theme_mod


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("面试神秘大法")
    app.setOrganizationName("InterviewMagic")
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.installEventFilter(theme_mod.ButtonGlowFilter(app))

    config_manager = ConfigManager.load()
    i18n.set_lang(config_manager.ui.get("language", "zh"))
    theme_mod.apply_theme(app, config_manager.ui.get("theme", "light"))
    window = MainWindow(config_manager)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
