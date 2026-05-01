from PyQt6.QtWidgets import QApplication
from logic import Television


def main():
    app = QApplication([])
    window = Television()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()