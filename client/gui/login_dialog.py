"""
Login Dialog
Allows user to enter server IP and username
"""

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont


class LoginDialog(QDialog):
    """Login dialog for entering connection details"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.server_ip = None
        self.username = None
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        self.setWindowTitle("Connect to Server")
        self.setModal(True)
        self.setMinimumWidth(400)
        
        # Main layout
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Title
        title = QLabel("LAN Communication")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Subtitle
        subtitle = QLabel("Enter connection details")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: gray;")
        layout.addWidget(subtitle)
        
        layout.addSpacing(20)
        
        # Server IP input
        ip_label = QLabel("Server IP Address:")
        self.ip_input = QLineEdit()
        self.ip_input.setPlaceholderText("e.g., 192.168.1.100 or localhost")
        self.ip_input.setText("127.0.0.1")  # Default to localhost
        layout.addWidget(ip_label)
        layout.addWidget(self.ip_input)
        
        # Username input
        username_label = QLabel("Username:")
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter your username")
        layout.addWidget(username_label)
        layout.addWidget(self.username_input)
        
        layout.addSpacing(20)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.setDefault(True)
        self.connect_btn.setMinimumWidth(100)
        self.connect_btn.clicked.connect(self.validate_and_accept)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setMinimumWidth(100)
        self.cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(self.connect_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Focus on username if IP is pre-filled
        if self.ip_input.text():
            self.username_input.setFocus()
    
    def validate_and_accept(self):
        """Validate inputs before accepting"""
        server_ip = self.ip_input.text().strip()
        username = self.username_input.text().strip()
        
        if not server_ip:
            QMessageBox.warning(self, "Error", "Please enter server IP address")
            self.ip_input.setFocus()
            return
        
        if not username:
            QMessageBox.warning(self, "Error", "Please enter username")
            self.username_input.setFocus()
            return
        
        self.server_ip = server_ip
        self.username = username
        self.accept()
    
    def get_credentials(self):
        """Get entered credentials"""
        return self.server_ip, self.username
