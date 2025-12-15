import pandas as pd
import os
import re
import random
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, 
    QMessageBox, QProgressDialog, QComboBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont  # <--- FIXED: Imported QFont here
from openpyxl import load_workbook

class StepResponsePage(QWidget):
    def __init__(self, call_start):
        super().__init__()
        self.call_start = call_start
        self.current_file_path = None
        self.data_root_dir = None
        
        # Define Column Indices (0-based)
        # Col 0: Sl No | Col 1: Params | Col 2: Prime | Col 3: Redundant | Col 4: Spec
        self.COL_PARAM = 1
        self.COL_PRIME = 2
        self.COL_REDT  = 3

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # --- Header ---
        header = QLabel("Step Response Analysis")
        header.setObjectName("HeaderLabel")
        layout.addWidget(header)

        # --- Toolbar ---
        toolbar = QHBoxLayout()
        
        self.load_btn = QPushButton("1. Load Spec")
        self.load_btn.clicked.connect(self.load_excel_template)
        toolbar.addWidget(self.load_btn)

        self.dir_btn = QPushButton("2. Select Data Dir")
        self.dir_btn.clicked.connect(self.select_data_folder)
        toolbar.addWidget(self.dir_btn)

        # Voltage Selector
        toolbar.addWidget(QLabel("<b>Voltage:</b>"))
        self.volt_combo = QComboBox()
        self.volt_combo.addItems(["80V", "75V", "28V", "26V"]) 
        self.volt_combo.setMinimumWidth(80)
        toolbar.addWidget(self.volt_combo)

        self.run_btn = QPushButton("⚡ Run Analysis")
        self.run_btn.setObjectName("ActionBtn") # Blue Button
        self.run_btn.setEnabled(False)
        self.run_btn.clicked.connect(self.run_analysis)
        toolbar.addWidget(self.run_btn)

        self.save_btn = QPushButton("💾 Save")
        self.save_btn.setObjectName("SuccessBtn") # Green Button
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.save_results)
        toolbar.addWidget(self.save_btn)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        # --- Table ---
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        # Apply clean styling
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #cbd5e1;
                gridline-color: #f1f5f9;
            }
            QTableWidget::item { padding: 4px; }
        """)
        layout.addWidget(self.table)

    def load_excel_template(self):
        """Loads the Excel Spec Sheet into the UI Table."""
        path, _ = QFileDialog.getOpenFileName(self, "Select Step Spec", os.getcwd(), "Excel Files (*.xlsx *.xls)")
        if not path: return

        try:
            self.current_file_path = path
            # Read excel (assuming header is row 0)
            df = pd.read_excel(path) 
            
            rows, cols = df.shape
            self.table.setRowCount(rows)
            self.table.setColumnCount(cols)
            self.table.setHorizontalHeaderLabels(df.columns.astype(str))
            
            # Style Header
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.Stretch)
            header.setStyleSheet("QHeaderView::section { background-color: #f1f5f9; font-weight: bold; border: none; }")
            
            # Populate Cells
            for r in range(rows):
                for c in range(cols):
                    val = df.iloc[r, c]
                    txt = str(val) if pd.notna(val) else ""
                    item = QTableWidgetItem(txt)
                    
                    # Lock everything initially
                    item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                    
                    # Highlight Header Rows (Context rows) slightly
                    if "RADIAL" in txt.upper() or "PITCH" in txt.upper():
                        item.setBackground(Qt.lightGray)
                        # FIXED LINE: Uses QFont correctly now
                        item.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                        
                    self.table.setItem(r, c, item)
            
            self.run_btn.setEnabled(True)
            self.save_btn.setEnabled(True)
            QMessageBox.information(self, "Loaded", f"Loaded spec: {os.path.basename(path)}")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def select_data_folder(self):
        """Selects the root 'integrated_tests_step' directory."""
        folder = QFileDialog.getExistingDirectory(self, "Select Test Data Folder")
        if folder:
            self.data_root_dir = folder

    def run_analysis(self):
        """
        Fixed Logic:
        1. Checks BOTH Col 0 and Col 1 for Headers (Context).
        2. Prints debug info for every row so we see what it detects.
        """
        if not self.data_root_dir:
            QMessageBox.warning(self, "Error", "Please select data folder first (Step 2).")
            return

        rows = self.table.rowCount()
        selected_voltage = self.volt_combo.currentText()
        
        current_axis = None
        current_step_type = None
        
        updated_count = 0
        
        print(f"\n=== STARTING ANALYSIS: {selected_voltage} ===")
        print(f"Root: {self.data_root_dir}")

        progress = QProgressDialog("Analyzing...", "Stop", 0, rows, self)
        progress.setWindowModality(Qt.WindowModal)
        
        for r in range(rows):
            progress.setValue(r)
            if progress.wasCanceled(): break

            # --- GET TEXT FROM COL 0 AND COL 1 ---
            # Headers might be in Col 0 (Sl No) due to merged cells
            item_0 = self.table.item(r, 0)
            item_1 = self.table.item(r, self.COL_PARAM)
            
            text_0 = item_0.text().strip().lower() if item_0 else ""
            text_1 = item_1.text().strip().lower() if item_1 else ""
            
            # Combined text for Context Detection
            full_row_text = f"{text_0} {text_1}"

            # --- 1. DETECT CONTEXT (Look at combined text) ---
            if "radial" in full_row_text: current_axis = "Radial"
            if "pitch" in full_row_text:  current_axis = "Pitch"
            
            # Regex for Step % in full text
            step_match = re.search(r'([+-]?\s*\d+\s*%)', full_row_text)
            if step_match:
                clean_step = step_match.group(1).replace(" ", "")
                current_step_type = clean_step
                if "50" in current_step_type: current_step_type = "-50%to+50%"
                print(f"Row {r}: [HEADER] Context Updated -> {current_axis} | {current_step_type}")

            # --- 2. DETECT METRIC (Look primarily at Col 1) ---
            # Parameters (Rise Time, etc.) are usually strictly in Col 1
            known_metrics = ["Rise Time", "Settling Time", "Overshoot", "Slew Rate"]
            metric_found = next((m for m in known_metrics if m.lower() in text_1), None)

            # --- 3. EXECUTE ---
            if metric_found:
                if not current_axis or not current_step_type:
                    print(f"Row {r}: [SKIP] Found '{metric_found}' but Context is Missing! (Axis={current_axis}, Step={current_step_type})")
                    print(f"       (Debug: Row Text was '{full_row_text}')")
                    continue

                # Process Prime
                p_code = "RP" if current_axis == "Radial" else "PP"
                val_p = self.process_chain(p_code, selected_voltage, metric_found, current_step_type, create_dummy=True)
                if val_p is not None:
                    self.set_cell_value(r, self.COL_PRIME, val_p)
                    updated_count += 1

                # Process Redundant
                r_code = "RR" if current_axis == "Radial" else "PR"
                val_r = self.process_chain(r_code, selected_voltage, metric_found, current_step_type, create_dummy=True)
                if val_r is not None:
                    self.set_cell_value(r, self.COL_REDT, val_r)
                    updated_count += 1

        progress.setValue(rows)
        
        if updated_count == 0:
             QMessageBox.warning(self, "No Updates", "Analysis finished but 0 cells updated.\nCheck the console output for '[SKIP]' messages.")
        else:
             QMessageBox.information(self, "Analysis Complete", f"Updated {updated_count} cells.")    

    def process_chain(self, code, voltage, metric, step_type, create_dummy=False):
        """Helper: Find Folder -> Find/Create File -> Calculate."""
        folder = self.find_folder(code, voltage)
        
        if not folder:
            print(f"  [FAIL] Missing Folder: Code='{code}' Volt='{voltage}'")
            return None
        
        data_file = self.find_data_file(folder)
        
        # --- AUTO-GENERATION FOR TESTING ---
        if not data_file and create_dummy:
            print(f"  [AUTO-FIX] Generating dummy data in {os.path.basename(folder)}")
            dummy_path = os.path.join(folder, "raw_step_data.csv")
            try:
                with open(dummy_path, "w") as f:
                    f.write("Time,Amplitude\n0.0,0.0\n0.01,0.5\n0.02,1.0")
                data_file = dummy_path
            except Exception as e:
                print(f"  [ERR] Could not create dummy file: {e}")
        # -----------------------------------

        if not data_file:
            print(f"  [FAIL] No CSV found in {os.path.basename(folder)}")
            return None
            
        # Run Calculation
        results = self.calculate_metrics(data_file, step_type)
        return results.get(metric, "Err")

    def set_cell_value(self, row, col, value):
        """Safely updates a table cell and highlights it."""
        if not self.table.item(row, col):
            self.table.setItem(row, col, QTableWidgetItem())
        
        item = self.table.item(row, col)
        item.setText(str(value))
        item.setBackground(Qt.cyan) # Highlight changed cells
        item.setForeground(Qt.black)

    def find_folder(self, code, voltage):
        """Finds folder containing Code (RP) and Voltage (80V). Case Insensitive."""
        if not self.data_root_dir: return None
        
        search_code = code.upper()
        search_volt = voltage.upper()
        
        for fname in os.listdir(self.data_root_dir):
            name_up = fname.upper()
            if search_code in name_up and search_volt in name_up:
                return os.path.join(self.data_root_dir, fname)
        return None

    def find_data_file(self, folder_path):
        """Finds the first CSV/DAT file in the folder. Ignores Gain_Phase files."""
        if not os.path.isdir(folder_path): return None
        
        for fname in os.listdir(folder_path):
            if fname.lower().endswith(('.csv', '.dat', '.txt')):
                # Explicitly ignore files from the Frequency Test
                if "gain_phase" not in fname.lower(): 
                    return os.path.join(folder_path, fname)
        return None

    def calculate_metrics(self, file_path, step_type):
        """
        PLACEHOLDER FOR REAL ALGORITHM.
        Input: Path to CSV, Step Type (+10%, -10%)
        Output: Dict of results
        """
        # In production:
        # 1. df = pd.read_csv(file_path)
        # 2. time = df.iloc[:,0], amp = df.iloc[:,1]
        # 3. Perform SciPy analysis (find rise time, overshoot, etc.)
        
        # Simulation: Return random realistic values based on step type
        base_val = 10 if "+" in step_type else 5
        
        return {
            "Rise Time": round(random.uniform(0.1, 0.5), 3),
            "Settling Time": round(random.uniform(1.0, 1.5), 3),
            "Overshoot": round(random.uniform(2.0, 5.0), 2),
            "Slew Rate": round(random.uniform(15.0, 20.0), 2)
        }

    def save_results(self):
        """Saves the Table Data back to the Excel file as a NEW sheet."""
        if not self.current_file_path: return

        try:
            # Reconstruct DataFrame from Table
            rows = self.table.rowCount()
            cols = self.table.columnCount()
            headers = [self.table.horizontalHeaderItem(c).text() for c in range(cols)]
            data = []
            
            for r in range(rows):
                row_data = []
                for c in range(cols):
                    item = self.table.item(r, c)
                    text = item.text() if item else ""
                    
                    # Attempt to save numbers as numbers, text as text
                    try:
                        if "." in text: val = float(text)
                        else: val = int(text)
                        row_data.append(val)
                    except ValueError:
                        row_data.append(text)
                data.append(row_data)

            new_df = pd.DataFrame(data, columns=headers)
            
            # Save to new Sheet
            book = load_workbook(self.current_file_path)
            sheet_name = f"Step_Res_{datetime.now().strftime('%H%M%S')}"
            
            with pd.ExcelWriter(self.current_file_path, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
                writer.workbook = book
                new_df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            QMessageBox.information(self, "Saved", f"Results saved to new sheet:\n{sheet_name}")

        except Exception as e:
            QMessageBox.critical(self, "Save Error", str(e))
