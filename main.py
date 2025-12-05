# main.py
import sys
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow
from utils.logger import get_logger

LOG = get_logger(__name__)

def main():
    app = QApplication(sys.argv)
    # optional stylesheet
    try:
        with open("style.qss", "r") as f:
            app.setStyleSheet(f.read())
    except Exception:
        pass

    win = MainWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
