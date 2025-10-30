"""
Chat Widget
Displays chat messages and input box
"""


from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, 
                             QLineEdit, QPushButton, QLabel)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime



class ChatWidget(QWidget):
    """Widget for chat interface"""
    
    message_sent = pyqtSignal(str)  # Signal emitted when message is sent
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Chat display area
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setFont(QFont("Consolas", 10))
        self.chat_display.setPlaceholderText("Chat messages will appear here...")
        layout.addWidget(self.chat_display, stretch=1)
        
        # Input area
        input_layout = QHBoxLayout()
        
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Type your message here...")
        self.message_input.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.message_input, stretch=1)
        
        self.send_button = QPushButton("Send")
        self.send_button.setMinimumWidth(80)
        self.send_button.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_button)
        
        layout.addLayout(input_layout)
        
        self.setLayout(layout)
    
    def send_message(self):
        """Handle send button click"""
        message = self.message_input.text().strip()
        if message:
            self.message_sent.emit(message)
            self.message_input.clear()
    
    def add_message(self, username, message, timestamp=None):
        """
        Add message to chat display
        Thread-safe version using QTimer
        
        Args:
            username: Sender's username
            message: Message text
            timestamp: Message timestamp (optional)
        """
        # Format timestamp
        if timestamp is None:
            timestamp = datetime.now().strftime("%H:%M:%S")
        elif not isinstance(timestamp, str):
            try:
                timestamp = timestamp.strftime("%H:%M:%S")
            except:
                timestamp = str(timestamp)
        
        # Format message
        formatted_msg = f"<b>[{timestamp}] {username}:</b> {message}<br>"
        
        # Update GUI in main thread using QTimer
        def update_chat():
            self.chat_display.append(formatted_msg)
            # Auto-scroll to bottom
            scrollbar = self.chat_display.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
        
        # Execute in main GUI thread (0ms delay ensures thread safety)
        QTimer.singleShot(0, update_chat)
    
    def add_system_message(self, message):
        """
        Add system message to chat
        Thread-safe version
        
        Args:
            message: System message text
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_msg = f'<i style="color: gray;">[{timestamp}] {message}</i><br>'
        
        # Update GUI in main thread using QTimer
        def update_chat():
            self.chat_display.append(formatted_msg)
            # Auto-scroll to bottom
            scrollbar = self.chat_display.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
        
        # Execute in main GUI thread
        QTimer.singleShot(0, update_chat)
    
    def clear_chat(self):
        """Clear all chat messages"""
        def clear():
            self.chat_display.clear()
        
        # Execute in main GUI thread
        QTimer.singleShot(0, clear)
