# utils/styles.py

# A clean, high-contrast "Aerospace" theme
STYLESHEET = """
QMainWindow {
    background-color: #f8f9fa;
}

QWidget {
    font-family: 'Segoe UI', 'Roboto', sans-serif;
    font-size: 11pt;
    color: #212529;
}

/* --- Sidebar --- */
QListWidget {
    background-color: #1e293b; /* Dark Slate */
    color: #e2e8f0;
    border: none;
    font-size: 12pt;
    outline: none;
}

QListWidget::item {
    padding: 15px;
    border-bottom: 1px solid #334155;
}

QListWidget::item:selected {
    background-color: #3b82f6; /* Bright Blue */
    color: white;
    font-weight: bold;
    border-left: 6px solid #ffffff;
}

QListWidget::item:hover {
    background-color: #334155;
}

/* --- Buttons --- */
QPushButton {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    color: #334155;
    padding: 8px 16px;
    border-radius: 6px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #f1f5f9;
    border-color: #94a3b8;
}

QPushButton#ActionBtn {
    background-color: #0f172a;
    color: white;
    border: none;
}

QPushButton#ActionBtn:hover {
    background-color: #334155;
}

QPushButton#SuccessBtn {
    background-color: #16a34a;
    color: white;
    border: none;
}

/* --- Inputs --- */
QLineEdit, QComboBox, QDateEdit, QTextEdit {
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px;
    background-color: #ffffff;
}

QLineEdit:focus, QTextEdit:focus {
    border: 2px solid #3b82f6;
}

/* --- Cards/Frames --- */
QFrame#Card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}

/* --- Headers --- */
QLabel#HeaderLabel {
    font-size: 18pt;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 10px;
}

/* --- Status Bar --- */
QStatusBar {
    background-color: #e2e8f0;
    color: #334155;
}
QMessageBox {
    background-color: #f8f9fa; /* Main background color */
}

QMessageBox QLabel {
    color: #0f172a; /* Text color */
    font-weight: normal;
}

/* Style the buttons inside the pop-up */
QMessageBox QPushButton {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    padding: 6px 12px;
    min-width: 80px;
}

QMessageBox QPushButton:hover {
    background-color: #e2e8f0;
}

/* --- Viewer Window (QDialog) --- */
QDialog {
    background-color: #f1f5f9; /* Background for CSV Viewer */
}
"""
