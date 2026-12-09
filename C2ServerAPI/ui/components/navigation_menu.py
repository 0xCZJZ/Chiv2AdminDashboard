
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSizePolicy, QButtonGroup, QWidget
)


class NavigationMenu(QFrame):
    page_selected = pyqtSignal(str)
    close_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("NavigationMenu")
        self.setFixedWidth(245)

        self.buttons = {}
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)

        self.setStyleSheet("""
            QFrame#NavigationMenu {
                background-color: #43347D;
                border: none;
            }

            QLabel#NavigationBrand {
                color: #F0F3F8;
                font-size: 15px;
                font-weight: 800;
                padding: 8px 4px;
            }

            QLabel#NavigationSubtitle {
                color: #8291A7;
                font-size: 10px;
                font-weight: 600;
                padding: 0 4px;
            }

            QLabel#NavigationSection {
                color: #8291A7;
                font-size: 10px;
                font-weight: 700;
                padding: 18px 10px 6px 10px;
            }

            QPushButton#NavigationButton {
                color: #B8C4D6;
                background-color: transparent;
                border: none;
                border-radius: 7px;
                text-align: left;
                padding: 12px 14px;
                font-size: 13px;
                font-weight: 600;
            }

            QPushButton#NavigationButton:hover {
                background-color: #29394E;
                color: #FFFFFF;
            }

            QPushButton#NavigationButton:checked {
                background-color: #344C70;
                color: #FFFFFF;
                border-left: 3px solid #6487D7;
                padding-left: 11px;
            }

            QPushButton#NavigationClose {
                color: #E58C91;
                background-color: transparent;
                border: none;
                border-radius: 7px;
                text-align: left;
                padding: 12px 14px;
                font-size: 13px;
                font-weight: 600;
            }

            QPushButton#NavigationClose:hover {
                background-color: #493039;
                color: #FFB0B4;
            }
        """)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(16, 22, 16, 16)
        self.layout.setSpacing(6)

        self._build_header()
        self._build_navigation()
        self._build_footer()

        self.setCurrentPage("moderator_panel")

    def _build_header(self):
        brand = QLabel("CHIVALRY 2")
        brand.setObjectName("NavigationBrand")

        subtitle = QLabel("ADMINISTRATION PANEL")
        subtitle.setObjectName("NavigationSubtitle")

        self.layout.addWidget(brand)
        self.layout.addWidget(subtitle)

        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: #354256; border: none;")

        self.layout.addSpacing(20)
        self.layout.addWidget(separator)

    def _build_navigation(self):
        section = QLabel("MENU PRINCIPAL")
        section.setObjectName("NavigationSection")
        self.layout.addWidget(section)

        self._add_button("▦   Moderator Panel", "moderator_panel")
        self._add_button("▤   Historique des sanctions", "sanction_history")
        self._add_button("⚙   Connexion", "connection")

    def _add_button(self, label, destination):
        button = QPushButton(label)
        button.setObjectName("NavigationButton")
        button.setCursor(Qt.PointingHandCursor)
        button.setCheckable(True)
        button.setMinimumHeight(45)
        button.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        button.clicked.connect(
            lambda checked=False, value=destination:
            self.page_selected.emit(value)
        )

        self.button_group.addButton(button)
        self.buttons[destination] = button
        self.layout.addWidget(button)

    def _build_footer(self):
        self.layout.addStretch(1)

        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: #354256; border: none;")

        self.layout.addWidget(separator)
        self.layout.addSpacing(10)

        close_button = QPushButton("✕   Fermer l'application")
        close_button.setObjectName("NavigationClose")
        close_button.setCursor(Qt.PointingHandCursor)
        close_button.setMinimumHeight(45)
        close_button.clicked.connect(self.close_requested.emit)

        self.layout.addWidget(close_button)

    def setCurrentPage(self, destination):
        button = self.buttons.get(destination)

        if button:
            button.setChecked(True)
