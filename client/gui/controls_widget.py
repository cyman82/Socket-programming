"""
Controls Widget
Audio/Video controls and settings
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QLabel, QGroupBox, QCheckBox, QComboBox)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QIcon


class ControlsWidget(QWidget):
    """Widget for media controls"""
    
    # Signals
    video_toggled = pyqtSignal(bool)  # True = on, False = off
    audio_toggled = pyqtSignal(bool)
    screen_share_toggled = pyqtSignal(bool)
    disconnect_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.video_enabled = False
        self.audio_enabled = False
        self.screen_share_enabled = False
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Media Controls Group
        media_group = QGroupBox("Media Controls")
        media_layout = QVBoxLayout()
        
        # Video control
        video_layout = QHBoxLayout()
        video_layout.addWidget(QLabel("Video:"))
        self.video_btn = QPushButton("Start Video")
        self.video_btn.setCheckable(True)
        self.video_btn.setMinimumWidth(120)
        self.video_btn.setStyleSheet("""
            QPushButton:checked {
                background-color: #4CAF50;
                color: white;
            }
        """)
        self.video_btn.clicked.connect(self.toggle_video)
        video_layout.addWidget(self.video_btn)
        video_layout.addStretch()
        media_layout.addLayout(video_layout)
        
        # Audio control
        audio_layout = QHBoxLayout()
        audio_layout.addWidget(QLabel("Audio:"))
        self.audio_btn = QPushButton("Start Audio")
        self.audio_btn.setCheckable(True)
        self.audio_btn.setMinimumWidth(120)
        self.audio_btn.setStyleSheet("""
            QPushButton:checked {
                background-color: #4CAF50;
                color: white;
            }
        """)
        self.audio_btn.clicked.connect(self.toggle_audio)
        audio_layout.addWidget(self.audio_btn)
        audio_layout.addStretch()
        media_layout.addLayout(audio_layout)
        
        # Screen share control
        screen_layout = QHBoxLayout()
        screen_layout.addWidget(QLabel("Screen:"))
        self.screen_btn = QPushButton("Share Screen")
        self.screen_btn.setCheckable(True)
        self.screen_btn.setMinimumWidth(120)
        self.screen_btn.setStyleSheet("""
            QPushButton:checked {
                background-color: #2196F3;
                color: white;
            }
        """)
        self.screen_btn.clicked.connect(self.toggle_screen_share)
        screen_layout.addWidget(self.screen_btn)
        screen_layout.addStretch()
        media_layout.addLayout(screen_layout)
        
        media_group.setLayout(media_layout)
        layout.addWidget(media_group)
        
        # Status Display
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout()
        
        self.status_label = QLabel("Connected")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
        status_layout.addWidget(self.status_label)
        
        self.info_label = QLabel("Video: Off | Audio: Off")
        self.info_label.setStyleSheet("color: gray;")
        status_layout.addWidget(self.info_label)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        layout.addStretch()
        
        # Disconnect button
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.setMinimumHeight(40)
        self.disconnect_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        self.disconnect_btn.clicked.connect(self.disconnect_requested.emit)
        layout.addWidget(self.disconnect_btn)
        
        self.setLayout(layout)
        self.setMaximumWidth(250)
    
    def toggle_video(self):
        """Handle video button toggle"""
        self.video_enabled = self.video_btn.isChecked()
        if self.video_enabled:
            self.video_btn.setText("Stop Video")
        else:
            self.video_btn.setText("Start Video")
        
        self.update_status()
        self.video_toggled.emit(self.video_enabled)
    
    def toggle_audio(self):
        """Handle audio button toggle"""
        self.audio_enabled = self.audio_btn.isChecked()
        if self.audio_enabled:
            self.audio_btn.setText("Stop Audio")
        else:
            self.audio_btn.setText("Start Audio")
        
        self.update_status()
        self.audio_toggled.emit(self.audio_enabled)
    
    def toggle_screen_share(self):
        """Handle screen share button toggle"""
        self.screen_share_enabled = self.screen_btn.isChecked()
        if self.screen_share_enabled:
            self.screen_btn.setText("Stop Sharing")
        else:
            self.screen_btn.setText("Share Screen")
        
        self.screen_share_toggled.emit(self.screen_share_enabled)
    
    def update_status(self):
        """Update status labels"""
        video_status = "On" if self.video_enabled else "Off"
        audio_status = "On" if self.audio_enabled else "Off"
        self.info_label.setText(f"Video: {video_status} | Audio: {audio_status}")
    
    def set_connection_status(self, connected):
        """
        Update connection status display
        
        Args:
            connected: True if connected, False otherwise
        """
        if connected:
            self.status_label.setText("Connected")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.status_label.setText("Disconnected")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
    
    def reset_controls(self):
        """Reset all controls to default state"""
        self.video_btn.setChecked(False)
        self.audio_btn.setChecked(False)
        self.screen_btn.setChecked(False)
        self.video_btn.setText("Start Video")
        self.audio_btn.setText("Start Audio")
        self.screen_btn.setText("Share Screen")
        self.video_enabled = False
        self.audio_enabled = False
        self.screen_share_enabled = False
        self.update_status()
