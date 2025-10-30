"""
File Widget
File transfer interface
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QLabel, QProgressBar, QMessageBox, QLineEdit, 
                             QGroupBox, QFileDialog)
from PyQt5.QtCore import pyqtSignal


class FileWidget(QWidget):
    """Widget for file transfers"""
    
    # Signals
    upload_requested = pyqtSignal(str)  # filepath
    download_requested = pyqtSignal(str)  # file_id
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Upload Section
        upload_group = QGroupBox("Upload File")
        upload_layout = QVBoxLayout()
        
        self.upload_btn = QPushButton("Select File to Upload")
        self.upload_btn.clicked.connect(self.select_file_to_upload)
        upload_layout.addWidget(self.upload_btn)
        
        # Upload progress
        self.upload_progress = QProgressBar()
        self.upload_progress.setVisible(False)
        upload_layout.addWidget(self.upload_progress)
        
        self.upload_status = QLabel("")
        self.upload_status.setStyleSheet("color: gray; font-size: 10px;")
        upload_layout.addWidget(self.upload_status)
        
        upload_group.setLayout(upload_layout)
        layout.addWidget(upload_group)
        
        # Download Section
        download_group = QGroupBox("Download File")
        download_layout = QVBoxLayout()
        
        # File ID input
        file_id_layout = QHBoxLayout()
        file_id_layout.addWidget(QLabel("File ID:"))
        self.file_id_input = QLineEdit()
        self.file_id_input.setPlaceholderText("Enter file ID to download")
        file_id_layout.addWidget(self.file_id_input)
        download_layout.addLayout(file_id_layout)
        
        # Download button
        self.download_btn = QPushButton("Download File")
        self.download_btn.clicked.connect(self.download_file)
        download_layout.addWidget(self.download_btn)
        
        # Download progress
        self.download_progress = QProgressBar()
        self.download_progress.setVisible(False)
        download_layout.addWidget(self.download_progress)
        
        self.download_status = QLabel("")
        self.download_status.setStyleSheet("color: gray; font-size: 10px;")
        download_layout.addWidget(self.download_status)
        
        download_group.setLayout(download_layout)
        layout.addWidget(download_group)
        
        # Spacer to push content to top
        layout.addStretch()
        
        self.setLayout(layout)
    
    def select_file_to_upload(self):
        """Open file dialog to select file"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Select File to Upload",
            "",
            "All Files (*.*)"
        )
        
        if filepath:
            self.upload_requested.emit(filepath)
    
    def download_file(self):
        """Handle download button click"""
        file_id = self.file_id_input.text().strip()
        if not file_id:
            QMessageBox.warning(self, "Error", "Please enter a file ID")
            return
        
        self.download_requested.emit(file_id)
    
    def update_upload_progress(self, current, total):
        """Update upload progress bar"""
        self.upload_progress.setVisible(True)
        progress = int((current / total) * 100) if total > 0 else 0
        self.upload_progress.setValue(progress)
        self.upload_status.setText(f"Uploading: {current}/{total} bytes ({progress}%)")
    
    def update_download_progress(self, current, total):
        """Update download progress bar"""
        self.download_progress.setVisible(True)
        progress = int((current / total) * 100) if total > 0 else 0
        self.download_progress.setValue(progress)
        self.download_status.setText(f"Downloading: {current}/{total} bytes ({progress}%)")
    
    def upload_complete(self, file_id):
        """Handle upload completion"""
        self.upload_progress.setVisible(False)
        self.upload_status.setText(f"Upload complete! File ID: {file_id}")
        QMessageBox.information(self, "Success", f"File uploaded!\n\nFile ID: {file_id}\n\nShare this ID with others to let them download the file.")
    
    def download_complete(self, filepath):
        """Handle download completion"""
        self.download_progress.setVisible(False)
        self.download_status.setText(f"Download complete: {filepath}")
        self.file_id_input.clear()
        QMessageBox.information(self, "Success", f"File downloaded to:\n{filepath}")
