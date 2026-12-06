"""Gaya bersama untuk antarmuka desktop FinSmart."""

STYLESHEET = """
QWidget { background-color: #f3f5f2; color: #20352c; font-family: 'Segoe UI'; font-size: 13px; }
QDialog, QMainWindow { background-color: #f3f5f2; }
QLabel { background: transparent; }
QLabel#pageTitle { font-size: 25px; font-weight: 700; color: #203b2e; }
QLabel#pageSubtitle { color: #52665b; font-size: 13px; }
QLabel#totalLabel { font-size: 17px; font-weight: 700; color: #23483a; padding: 8px 0; }
QLineEdit, QComboBox, QDateEdit, QSpinBox {
    background: #ffffff; border: 1px solid #aabbb0; border-radius: 5px;
    padding: 7px 9px; min-height: 20px; selection-background-color: #397357;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QTableWidget:focus {
    border: 2px solid #286747;
}
QLineEdit:disabled, QComboBox:disabled { background: #e8ede9; color: #69786e; }
QPushButton {
    background: #ffffff; color: #23483a; border: 1px solid #7d9c88;
    border-radius: 5px; padding: 9px 15px; font-weight: 600;
}
QPushButton:hover { background: #e3eee6; }
QPushButton:focus { border: 2px solid #286747; }
QPushButton:pressed { background: #cfe2d4; }
QPushButton:disabled { color: #77867c; background: #e8ede9; border-color: #c6d0c8; }
QPushButton#primaryButton { background: #235b3d; border-color: #235b3d; color: white; }
QPushButton#primaryButton:hover { background: #31714d; }
QPushButton#primaryButton:focus { border: 2px solid #102e1d; }
QTableWidget { background: white; alternate-background-color: #f4f8f4; border: 1px solid #ccd9ce;
    gridline-color: #e0e9e1; selection-background-color: #cde2d2; selection-color: #20352c; }
QHeaderView::section { background: #e4ece5; color: #294b38; padding: 8px; border: 0; border-bottom: 1px solid #ccd9ce; font-weight: 600; }
QTabWidget::pane { border: 0; background: #f3f5f2; }
QTabBar::tab { background: #e5ece6; padding: 10px 20px; margin-right: 3px; color: #41584a; }
QTabBar::tab:selected { background: #f3f5f2; color: #194c30; font-weight: 700; border-bottom: 3px solid #327b50; }
QTabBar::tab:focus { border: 2px solid #286747; }
QMenuBar { background: #e5ece6; padding: 4px; }
QMenuBar::item { padding: 6px 12px; background: transparent; }
QMenuBar::item:selected, QMenu::item:selected { background: #cde2d2; color: #20352c; }
QMenu { background: #ffffff; border: 1px solid #b5c6b9; }
QMenu::item { padding: 7px 24px; }
"""
