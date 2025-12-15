# gui/main_window.py
import os
import shutil
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QListWidget, QListWidgetItem, QFileDialog,
    QComboBox, QLineEdit, QDateEdit, QMessageBox, QFrame, QStatusBar
)
from PySide6.QtCore import Qt, QDate, QThread, Signal, Slot
from gui.pages.initial_health import InitialHealthPage
from gui.pages.linearity import LinearityPage
from gui.pages.step_response import StepResponsePage
from gui.csv_viewer import CsvViewer
from gui.widgets.fade_stack import FadeStackWidget
from utils.logger import get_logger
from utils.styles import STYLESHEET
import tests_funcs as tf
from gui.pages.frequency import FrequencyPage
from gui.pages.fdianalysis import FdiAnalysisPage

LOG = get_logger(__name__)

TESTS = [
    ("Initial Health Check", "health", tf.health_main),
    ("Linearity Test", "linearity", tf.linearity_main),
    ("Frequency Test", "frequency", tf.frequency_main),
    ("Step Response Test", "step_response", tf.step_response_main),
    ("FDI Checks", "fdi", tf.fdi_checks_main),
]

class Worker(QThread):
    finished_sig = Signal(dict)
    progress_sig = Signal(str)

    def __init__(self, callable_fn, params):
        super().__init__()
        self.fn = callable_fn
        self.params = params

    def run(self):
        try:
            self.progress_sig.emit("Running logic...")
            result = self.fn(self.params)
            
            # --- SIMULATING PLOT DATA (Remove this in production) ---
            if isinstance(result, dict) and "x_data" not in result:
                import numpy as np
                x = np.linspace(0, 10, 50)
                y = np.where(x > 5, 3.3, 0) + np.random.normal(0, 0.1, 50)
                result["x_data"] = x.tolist()
                result["y_data"] = y.tolist()
            # --------------------------------------------------------

            self.progress_sig.emit("Processing complete.")
            self.finished_sig.emit(result if isinstance(result, dict) else {"result": result})
        except Exception as e:
            LOG.error(f"Worker error: {e}")
            self.finished_sig.emit({"error": str(e)})

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Rocket Testbench Pro")
        self.resize(1200, 800)
        self.worker = None
        
        self.setStyleSheet(STYLESHEET)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("System Ready")

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- LEFT SIDEBAR ---
        left_container = QWidget()
        left_container.setFixedWidth(280)
        left_container.setStyleSheet("background-color: #1e293b;") 
        left_layout = QVBoxLayout(left_container)
        left_layout.setContentsMargins(0, 30, 0, 20)

        title = QLabel("MISSION CONTROL")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #94a3b8; font-weight: 900; letter-spacing: 2px; font-size: 11pt;")
        left_layout.addWidget(title)
        left_layout.addSpacing(20)

        self.list_widget = QListWidget()
        for display, key, _ in TESTS:
            item = QListWidgetItem(display)
            item.setData(Qt.UserRole, key)
            self.list_widget.addItem(item)
        self.list_widget.currentRowChanged.connect(self.on_nav_changed)
        left_layout.addWidget(self.list_widget)

        # Checklist
        checklist_frame = QFrame()
        checklist_frame.setStyleSheet("background-color: #334155; margin-top: 20px; border-top: 1px solid #475569;")
        cl_layout = QVBoxLayout(checklist_frame)
        cl_layout.addWidget(QLabel("SEQUENCE STATUS", styleSheet="color: #94a3b8; font-weight: bold; font-size: 9pt;"))
        self.check_labels = {}
        for display, key, _ in TESTS:
            lbl = QLabel(f"⚪  {display}")
            lbl.setStyleSheet("color: #cbd5e1; margin-left: 5px;")
            cl_layout.addWidget(lbl)
            self.check_labels[key] = lbl
        left_layout.addWidget(checklist_frame)

        left_layout.addStretch() # Push everything up

        # --- NEW: Generate Report Button ---
        self.report_btn = QPushButton("📄 Generate Final Report")
        self.report_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b82f6; 
                color: white; 
                border: none; 
                margin: 15px; 
                padding: 12px;
                font-size: 11pt;
            }
            QPushButton:hover { background-color: #2563eb; }
        """)
        self.report_btn.clicked.connect(self.generate_final_report)
        left_layout.addWidget(self.report_btn)
        
        main_layout.addWidget(left_container)

        # --- RIGHT MAIN AREA ---
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(40, 40, 40, 40)
        right_layout.setSpacing(25)

        # Header
        header_frame = QFrame()
        header_frame.setObjectName("Card")
        hl = QHBoxLayout(header_frame)
        hl.setContentsMargins(20, 20, 20, 20)
        hl.setSpacing(15)

        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("Select telemetry file...")
        hl.addWidget(QLabel("File:"))
        hl.addWidget(self.file_path_edit)
        
        btn_browse = QPushButton("Browse")
        btn_browse.clicked.connect(self.on_browse)
        hl.addWidget(btn_browse)

        self.pkg_cb = QComboBox()
        self.pkg_cb.addItems(["PSLV", "GSLV", "SSLV"])
        hl.addWidget(QLabel("Pkg:"))
        hl.addWidget(self.pkg_cb)

        self.pkg_id = QLineEdit()
        self.pkg_id.setFixedWidth(80)
        hl.addWidget(QLabel("ID:"))
        hl.addWidget(self.pkg_id)

        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        hl.addWidget(self.date_edit)

        right_layout.addWidget(header_frame)

        # Stack
        # Stack
        self.stack = FadeStackWidget()
        self.page_health = InitialHealthPage(self.start_test_via_ui)
        self.page_linearity = LinearityPage(self.start_test_via_ui)
        self.page_step = StepResponsePage(self.start_test_via_ui)
        self.fdi_analysis = FdiAnalysisPage(self.start_test_via_ui)
        
        self.stack.addWidget(self.page_health)      # Index 0 (Health)
        self.stack.addWidget(self.page_linearity)   # Index 1 (Linearity)
        
        self.page_frequency = FrequencyPage(self.start_test_via_ui)
        self.stack.addWidget(self.page_frequency)   # Index 2 (Frequency)
        
        self.stack.addWidget(self.page_step)        # Index 3 (Step Response)
        
        # --- DELETE THIS LINE BELOW ---
        # self.stack.addWidget(self.create_placeholder("Step Response")) 
        
        self.stack.addWidget(self.fdi_analysis)     # Index 4 (FDI Checks)

        right_layout.addWidget(self.stack, 1)

        # Footer
        nav = QHBoxLayout()
        self.back_btn = QPushButton("← Previous")
        self.proceed_btn = QPushButton("Next Phase →")
        self.view_result_btn = QPushButton("📊 View Report")
        self.view_result_btn.setObjectName("ActionBtn") 

        nav.addWidget(self.back_btn)
        nav.addWidget(self.proceed_btn)
        nav.addStretch()
        nav.addWidget(self.view_result_btn)
        right_layout.addLayout(nav)

        main_layout.addWidget(right_container, 1)

        # Connections
        self.back_btn.clicked.connect(self.on_back)
        self.proceed_btn.clicked.connect(self.on_proceed)
        self.view_result_btn.clicked.connect(self.on_view_result)

        self.completed = {key: False for _, key, _ in TESTS}
        self.last_summary = None
        self.list_widget.setCurrentRow(0)

    # --- NEW: Generate Report Logic ---
    def generate_final_report(self):
        """Simulates generating a report by saving the current file to a new location."""
        current_file = self.file_path_edit.text().strip()
        
        if not current_file or not os.path.exists(current_file):
            QMessageBox.warning(self, "Report Error", "No data file available to generate a report from.\nPlease run a test or select a file.")
            return

        # Open Save Dialog
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Final Report", "Final_Report.csv", "CSV Files (*.csv);;Excel Files (*.xlsx)")
        
        if save_path:
            try:
                shutil.copy2(current_file, save_path)
                QMessageBox.information(self, "Success", f"Final report generated successfully at:\n{save_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to generate report: {str(e)}")

    def create_placeholder(self, text):
        lbl = QLabel(f"{text}\n(Module Under Development)")
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("font-size: 18pt; color: #cbd5e1; font-weight: 300;")
        return lbl

    def on_browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Data", os.getcwd(), "All Files (*)")
        if path:
            self.file_path_edit.setText(os.path.normpath(path))

    def on_nav_changed(self, idx):
        self.stack.setCurrentIndex(idx)

    def on_back(self):
        curr = self.list_widget.currentRow()
        if curr > 0: self.list_widget.setCurrentRow(curr - 1)

    def on_proceed(self):
        curr = self.list_widget.currentRow()
        if curr < self.list_widget.count() - 1: self.list_widget.setCurrentRow(curr + 1)

    def start_test_via_ui(self, extra_params):
        if self.worker and self.worker.isRunning(): return
        
        params = {
            "file": self.file_path_edit.text().strip(),
            "package": self.pkg_cb.currentText(),
            "package_id": self.pkg_id.text().strip(),
            "date": self.date_edit.date().toString("yyyy-MM-dd"),
        }
        params.update(extra_params or {})
        
        idx = self.stack.currentIndex()
        _, key, fn = TESTS[idx]

        reply = QMessageBox.question(self, "Initiate Sequence", f"Launch {TESTS[idx][0]}?", QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            if self.stack.currentWidget() == self.page_linearity:
                self.page_linearity.reset_plot()

            self.worker = Worker(fn, params)
            self.worker.progress_sig.connect(self.status_bar.showMessage)
            self.worker.finished_sig.connect(self.on_test_finished)
            self.worker.start()

    @Slot(dict)
    def on_test_finished(self, summary):
        self.worker = None
        self.status_bar.showMessage("Sequence Complete.", 5000)
        
        if "error" in summary:
            QMessageBox.critical(self, "Execution Failure", summary['error'])
            return

        idx = self.stack.currentIndex()
        _, key, _ = TESTS[idx]
        self.completed[key] = True
        self.update_checklist()
        self.last_summary = summary

        if self.stack.currentWidget() == self.page_linearity:
            self.page_linearity.update_plot(summary)
            
        if summary.get("file") and os.path.exists(summary["file"]):
            CsvViewer(summary["file"], parent=self).exec()

    def update_checklist(self):
        for key, done in self.completed.items():
            lbl = self.check_labels.get(key)
            if lbl:
                if done:
                    lbl.setText(f"🟢  {key.replace('_',' ').title()}")
                    lbl.setStyleSheet("color: #4ade80; font-weight: bold; margin-left: 5px;")
                else:
                    lbl.setText(f"⚪  {key.replace('_',' ').title()}")

    def on_view_result(self):
        # 1. Check Memory
        if self.last_summary and self.last_summary.get("file"):
            CsvViewer(self.last_summary["file"], parent=self).exec()
        # 2. Check Text Box
        elif self.file_path_edit.text():
            path = self.file_path_edit.text().strip()
            if os.path.exists(path):
                CsvViewer(path, parent=self).exec()
            else:
                QMessageBox.warning(self, "File Error", "The selected file does not exist.")
        else:
            QMessageBox.information(self, "No Data", "No test result in memory and no file selected.")

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
        event.accept()
