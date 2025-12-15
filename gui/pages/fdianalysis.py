import pandas as pd
import numpy as np
import os
import re
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, 
    QMessageBox, QProgressDialog, QLineEdit, QFrame
)
from PySide6.QtCore import Qt
from openpyxl import load_workbook

class FdiAnalysisPage(QWidget):
    def __init__(self, call_start):
        super().__init__()
        self.input_config_path = None  # The Excel with Legends/Status names
        self.output_report_path = None # The Excel with Limits/Measured columns
        self.data_root_dir = None      # Where the actual text files are
        
        layout = QVBoxLayout(self)
        
        # --- HEADER ---
        header = QLabel("FDI Switchover Analysis")
        header.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(header)

        # --- CONTROLS ---
        controls_layout = QVBoxLayout()
        
        # 1. Select Input Config (The sheet with Legends)
        h1 = QHBoxLayout()
        self.lbl_input = QLabel("1. Input Config (Legends): Not Selected")
        btn_input = QPushButton("Browse Input")
        btn_input.clicked.connect(self.load_input_config)
        h1.addWidget(btn_input)
        h1.addWidget(self.lbl_input)
        controls_layout.addLayout(h1)

        # 2. Select Output Report (The sheet with Limits)
        h2 = QHBoxLayout()
        self.lbl_output = QLabel("2. Output Report (Limits): Not Selected")
        btn_output = QPushButton("Browse Report")
        btn_output.clicked.connect(self.load_output_report)
        h2.addWidget(btn_output)
        h2.addWidget(self.lbl_output)
        controls_layout.addLayout(h2)

        # 3. Select Data Folder
        h3 = QHBoxLayout()
        self.lbl_folder = QLabel("3. Data Folder: Not Selected")
        btn_folder = QPushButton("Select Data Dir")
        btn_folder.clicked.connect(self.select_data_folder)
        h3.addWidget(btn_folder)
        h3.addWidget(self.lbl_folder)
        controls_layout.addLayout(h3)

        layout.addLayout(controls_layout)

        # --- ACTION BUTTON ---
        self.run_btn = QPushButton("🚀 Run FDI Calculation")
        self.run_btn.setStyleSheet("background-color: #2563eb; color: white; font-weight: bold; padding: 10px;")
        self.run_btn.setEnabled(False)
        self.run_btn.clicked.connect(self.run_analysis)
        layout.addWidget(self.run_btn)

        # --- LOG / PREVIEW ---
        self.log_viewer = QTableWidget()
        layout.addWidget(self.log_viewer)

    def load_input_config(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Input Config", "", "Excel (*.xlsx *.xls)")
        if path:
            self.input_config_path = path
            self.lbl_input.setText(os.path.basename(path))
            self.check_ready()

    def load_output_report(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Output Report", "", "Excel (*.xlsx *.xls)")
        if path:
            self.output_report_path = path
            self.lbl_output.setText(os.path.basename(path))
            self.check_ready()

    def select_data_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Select Data Root Folder")
        if path:
            self.data_root_dir = path
            self.lbl_folder.setText(path)
            self.check_ready()

    def check_ready(self):
        if self.input_config_path and self.output_report_path and self.data_root_dir:
            self.run_btn.setEnabled(True)

    def run_analysis(self):
        try:
            # 1. READ INPUT CONFIG
            # We assume the columns are named somewhat like your image:
            # "Test Name", "Legend 1", "Legend 2", "Legend 3", "STATUS"
            # Adjust 'header=0' if your header is on a different row.
            df_input = pd.read_excel(self.input_config_path)
            
            # Map columns by finding keywords (Robust matching)
            cols = df_input.columns.str.lower()
            col_test = next((c for c in df_input.columns if "test name" in c.lower()), None)
            col_l1   = next((c for c in df_input.columns if "legend 1" in c.lower()), None)
            col_l2   = next((c for c in df_input.columns if "legend 2" in c.lower()), None)
            col_l3   = next((c for c in df_input.columns if "legend 3" in c.lower()), None)
            col_stat = next((c for c in df_input.columns if "status" in c.lower()), None)
            
            # Column for Sub-folder path (if exists in excel)
            # You mentioned "empty columns there will be folder names". 
            # I will assume there's a column named "Folder" or similar, 
            # OR we just search recursively in the main data dir.
            # For now, let's assume recursive search in 'data_root_dir' is safer.

            if not (col_test and col_l1 and col_l2 and col_l3 and col_stat):
                QMessageBox.critical(self, "Error", "Could not find required columns (Test Name, Legend 1/2/3, Status) in Input Excel.")
                return

            # 2. PREPARE OUTPUT REPORT
            # We will use openpyxl to edit the existing file directly to preserve formatting
            wb_out = load_workbook(self.output_report_path)
            ws_out = wb_out.active # Assume active sheet
            
            # Find Output Columns (Measured, Switch Over, Remarks)
            # We scan the header row (Row 1 or 2)
            header_row = None
            col_idx_test_out = None
            col_idx_switch = None
            col_idx_measured = None
            col_idx_remarks = None
            col_idx_lower = None
            col_idx_upper = None

            # Scan first 5 rows to find header
            for r in range(1, 6):
                row_vals = [c.value for c in ws_out[r]]
                row_txt = [str(v).lower() for v in row_vals if v]
                if "fdi simulation" in row_txt or "test name" in row_txt:
                    header_row = r
                    for idx, cell in enumerate(ws_out[r], 1):
                        val = str(cell.value).lower() if cell.value else ""
                        if "simulation" in val or "test name" in val: col_idx_test_out = idx
                        if "switch" in val: col_idx_switch = idx
                        if "measured" in val: col_idx_measured = idx
                        if "remark" in val: col_idx_remarks = idx
                        if "lower" in val: col_idx_lower = idx
                        if "upper" in val: col_idx_upper = idx
                    break
            
            if not header_row:
                QMessageBox.critical(self, "Error", "Could not find headers in Output Report.")
                return

            # 3. PROCESSING LOOP
            progress = QProgressDialog("Analyzing Tests...", "Stop", 0, len(df_input), self)
            progress.setWindowModality(Qt.WindowModal)

            results_log = []

            for i, row in df_input.iterrows():
                progress.setValue(i)
                if progress.wasCanceled(): break

                test_name = row[col_test]
                f_l1 = str(row[col_l1]).strip()
                f_l2 = str(row[col_l2]).strip()
                f_l3 = str(row[col_l3]).strip()
                f_stat = str(row[col_stat]).strip()

                if pd.isna(test_name): continue
                
                print(f"Processing: {test_name}")

                # --- A. FIND FILES ---
                # We search for these filenames inside data_root_dir
                path_l1 = self.find_file(f_l1)
                path_l2 = self.find_file(f_l2)
                path_l3 = self.find_file(f_l3)
                path_stat = self.find_file(f_stat)

                if not (path_l1 and path_l2 and path_l3 and path_stat):
                    print(f"  -> Missing files for {test_name}")
                    continue

                # --- B. LOAD DATA (Time Series) ---
                # Assuming space delimiter \s+
                # Column 0 = Time, Column 1 = Value
                try:
                    df1 = pd.read_csv(path_l1, sep=r'\s+', header=None, usecols=[0,1], engine='python')
                    df2 = pd.read_csv(path_l2, sep=r'\s+', header=None, usecols=[0,1], engine='python')
                    df3 = pd.read_csv(path_l3, sep=r'\s+', header=None, usecols=[0,1], engine='python')
                    dfs = pd.read_csv(path_stat, sep=r'\s+', header=None, usecols=[0,1], engine='python')
                    
                    # Align indices (Time)
                    df1.set_index(0, inplace=True); df1.columns = ['v1']
                    df2.set_index(0, inplace=True); df2.columns = ['v2']
                    df3.set_index(0, inplace=True); df3.columns = ['v3']
                    dfs.set_index(0, inplace=True); dfs.columns = ['stat']
                    
                    # Join Legends to find Deviation
                    df_combined = df1.join([df2, df3], how='inner')
                    
                    # --- C. FIND FAULT TIME (T_FAULT) ---
                    # Calculate Median
                    median_sig = df_combined.median(axis=1)
                    
                    # Find max deviation at each step
                    dev1 = abs(df_combined['v1'] - median_sig)
                    dev2 = abs(df_combined['v2'] - median_sig)
                    dev3 = abs(df_combined['v3'] - median_sig)
                    max_dev = pd.concat([dev1, dev2, dev3], axis=1).max(axis=1)
                    
                    # Threshold: When does deviation exceed X? (e.g. 0.5)
                    # You might need to tune this '0.5' based on your data units
                    fault_indices = max_dev[max_dev > 0.5].index
                    
                    if len(fault_indices) == 0:
                        print("  -> No deviation found.")
                        t_fault = None
                    else:
                        t_fault = fault_indices[0] # First moment of failure
                        print(f"  -> Fault detected at T={t_fault}")

                    # --- D. FIND SWITCH TIME (T_SWITCH) ---
                    # Look for change in Status file
                    # We look for the first change AFTER t_fault (if t_fault exists)
                    # OR just the first change in the file if specific timing matters.
                    
                    # Calculate derivative/diff to find changes
                    status_change = dfs['stat'].diff().abs()
                    # Filter for non-zero changes
                    change_indices = status_change[status_change > 0].index
                    
                    t_switch = None
                    if t_fault is not None:
                        # Find first change AFTER fault
                        valid_changes = [t for t in change_indices if t >= t_fault]
                        if valid_changes:
                            t_switch = valid_changes[0]
                    else:
                        # If no fault found (maybe testing manual switch), take first change
                        if len(change_indices) > 0:
                            t_switch = change_indices[0]

                    # --- E. CALCULATE & WRITE ---
                    measured_val = "N/A"
                    switch_obs = "NO"
                    remark = ""
                    
                    if t_fault is not None and t_switch is not None:
                        delta_sec = t_switch - t_fault
                        measured_ms = delta_sec * 1000.0
                        measured_val = round(measured_ms, 2)
                        switch_obs = "YES"
                    
                    # Write to Excel
                    # Find matching row in Output Excel
                    row_idx_out = self.find_excel_row(ws_out, col_idx_test_out, test_name, header_row)
                    
                    if row_idx_out:
                        # Write Switch Over
                        ws_out.cell(row=row_idx_out, column=col_idx_switch).value = switch_obs
                        
                        # Write Measured
                        ws_out.cell(row=row_idx_out, column=col_idx_measured).value = measured_val
                        
                        # Write Remarks (Check Limits)
                        if isinstance(measured_val, (int, float)):
                            lower = ws_out.cell(row=row_idx_out, column=col_idx_lower).value
                            upper = ws_out.cell(row=row_idx_out, column=col_idx_upper).value
                            
                            # Handle string limits like "< 100" if necessary, 
                            # but assuming numbers based on image
                            try:
                                l_lim = float(lower) if lower is not None else -9999
                                u_lim = float(upper) if upper is not None else 9999
                                
                                if l_lim <= measured_val <= u_lim:
                                    ws_out.cell(row=row_idx_out, column=col_idx_remarks).value = "OK"
                                else:
                                    ws_out.cell(row=row_idx_out, column=col_idx_remarks).value = "NOT OK"
                            except:
                                ws_out.cell(row=row_idx_out, column=col_idx_remarks).value = "Check Limits"

                except Exception as e:
                    print(f"Error processing {test_name}: {e}")

            # SAVE OUTPUT
            wb_out.save(self.output_report_path)
            QMessageBox.information(self, "Done", "FDI Analysis Complete & Saved!")

        except Exception as e:
            QMessageBox.critical(self, "Critical Error", str(e))

    def find_file(self, filename):
        """Recursively search for filename in data_root_dir."""
        # Clean filename just in case
        if not filename or filename.lower() == 'nan': return None
        
        # Add extension if missing (Assuming .csv or .dat or .txt)
        # Or search partially
        for root, dirs, files in os.walk(self.data_root_dir):
            for f in files:
                # Robust match: ignore extension or exact match
                if filename in f: # Loose match
                    return os.path.join(root, f)
        return None

    def find_excel_row(self, ws, col_idx, test_name, start_row):
        """Finds the row number where 'test_name' exists."""
        # Normalize search string
        target = str(test_name).strip().lower().replace(" ", "")
        
        for r in range(start_row + 1, ws.max_row + 1):
            cell_val = ws.cell(row=r, column=col_idx).value
            if cell_val:
                current = str(cell_val).strip().lower().replace(" ", "")
                # Flexible matching
                if target in current or current in target:
                    return r
        return None
