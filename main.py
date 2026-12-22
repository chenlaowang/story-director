"""短故事导演台（StoryDirector）启动入口。"""

import sys
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication

from app_window import StoryDirectorWindow


def main() -> None:
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName("StoryDirector")
    win = StoryDirectorWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
