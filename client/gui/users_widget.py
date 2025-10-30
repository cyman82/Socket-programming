"""
Users Widget
Displays list of online users
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QListWidget, QListWidgetItem, 
                             QLabel, QGroupBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QColor


class UsersWidget(QWidget):
    """Widget for displaying online users"""
    
    user_selected = pyqtSignal(str)  # Emits username when user is selected
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.users = {}  # {username: status}
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Group box
        group = QGroupBox("Online Users")
        group_layout = QVBoxLayout()
        
        # User count label
        self.count_label = QLabel("0 users online")
        self.count_label.setStyleSheet("color: gray; font-size: 10px;")
        group_layout.addWidget(self.count_label)
        
        # Users list
        self.users_list = QListWidget()
        self.users_list.setAlternatingRowColors(True)
        self.users_list.itemClicked.connect(self.on_user_clicked)
        group_layout.addWidget(self.users_list)
        
        group.setLayout(group_layout)
        layout.addWidget(group)
        
        self.setLayout(layout)
        self.setMaximumWidth(200)
    
    def add_user(self, username):
        """
        Add user to the list
        
        Args:
            username: Username to add
        """
        if username not in self.users:
            self.users[username] = "online"
            
            item = QListWidgetItem(f"🟢 {username}")
            item.setData(Qt.UserRole, username)
            self.users_list.addItem(item)
            
            self.update_count()
    
    def remove_user(self, username):
        """
        Remove user from the list
        
        Args:
            username: Username to remove
        """
        if username in self.users:
            del self.users[username]
            
            # Find and remove item
            for i in range(self.users_list.count()):
                item = self.users_list.item(i)
                if item.data(Qt.UserRole) == username:
                    self.users_list.takeItem(i)
                    break
            
            self.update_count()
    
    def set_user_status(self, username, status):
        """
        Update user status (video/audio on/off)
        
        Args:
            username: Username
            status: Status string
        """
        if username in self.users:
            self.users[username] = status
            
            # Update display
            for i in range(self.users_list.count()):
                item = self.users_list.item(i)
                if item.data(Qt.UserRole) == username:
                    # Update text with status indicators
                    video = "📹" if "video" in status.lower() else ""
                    audio = "🎤" if "audio" in status.lower() else ""
                    item.setText(f"🟢 {username} {video}{audio}")
                    break
    
    def update_count(self):
        """Update user count label"""
        count = len(self.users)
        self.count_label.setText(f"{count} user{'s' if count != 1 else ''} online")
    
    def on_user_clicked(self, item):
        """Handle user click"""
        username = item.data(Qt.UserRole)
        self.user_selected.emit(username)
    
    def clear_users(self):
        """Clear all users"""
        self.users.clear()
        self.users_list.clear()
        self.update_count()
