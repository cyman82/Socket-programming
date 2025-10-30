"""
Main Window
Main application window with all components
"""
from .users_widget import UsersWidget

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QSplitter, QTabWidget, QStatusBar, QMessageBox)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QCloseEvent

from .video_widget import VideoWidget
from .chat_widget import ChatWidget
from .file_widget import FileWidget
from .controls_widget import ControlsWidget


class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self, client):
        super().__init__()
        self.client = client  # LANCommClient instance
        self.setup_ui()
        self.setup_connections()
        self.setup_timers()
    
    def setup_ui(self):
        """Setup the user interface"""
        self.setWindowTitle(f"LAN Communication - {self.client.username}")
        self.setMinimumSize(1200, 700)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Left side - Video and Chat
        left_splitter = QSplitter(Qt.Vertical)
        
        # Video widget
        self.video_widget = VideoWidget()
        left_splitter.addWidget(self.video_widget)
        
        # Chat widget
        self.chat_widget = ChatWidget()
        left_splitter.addWidget(self.chat_widget)
        
        left_splitter.setSizes([400, 300])
        main_layout.addWidget(left_splitter, stretch=3)
        
        # Right side - Controls and Files
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_widget.setLayout(right_layout)
        
        # Controls
        self.controls_widget = ControlsWidget()
        right_layout.addWidget(self.controls_widget)

        # Users list (NEW - ADD THIS)
        self.users_widget = UsersWidget()
        right_layout.addWidget(self.users_widget)
        
        # File transfer (in a tab if needed, or direct)
        self.file_widget = FileWidget()
        right_layout.addWidget(self.file_widget)
        
        main_layout.addWidget(right_widget, stretch=1)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Connected")
        
        # Add local video display
        self.video_widget.add_video_display(self.client.username + " (You)")
    
    def setup_connections(self):
        """Setup signal-slot connections"""
        # Chat
        self.chat_widget.message_sent.connect(self.send_chat_message)
        
        # Controls
        self.controls_widget.video_toggled.connect(self.toggle_video)
        self.controls_widget.audio_toggled.connect(self.toggle_audio)
        self.controls_widget.screen_share_toggled.connect(self.toggle_screen_share)
        self.controls_widget.disconnect_requested.connect(self.disconnect)
        
        # File transfers
        self.file_widget.upload_requested.connect(self.upload_file)
        self.file_widget.download_requested.connect(self.download_file)
    
    def setup_timers(self):
        """Setup update timers"""
        # Video update timer (30 FPS)
        self.video_timer = QTimer()
        self.video_timer.timeout.connect(self.update_video_display)
        self.video_timer.start(33)  # ~30 FPS
    
    def send_chat_message(self, message):
        """Handle sending chat message"""
        try:
            self.client.send_message(message)
            # Add own message to display
            self.chat_widget.add_message(self.client.username, message)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to send message: {e}")
    
    def toggle_video(self, enabled):
        """Handle video toggle"""
        try:
            if enabled:
                self.client.start_video()
                self.status_bar.showMessage("Video started")
            else:
                self.client.stop_video()
                self.status_bar.showMessage("Video stopped")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Video error: {e}")
            self.controls_widget.video_btn.setChecked(False)
    
    def toggle_audio(self, enabled):
        """Handle audio toggle"""
        try:
            if enabled:
                self.client.start_audio()
                self.status_bar.showMessage("Audio started")
            else:
                self.client.stop_audio()
                self.status_bar.showMessage("Audio stopped")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Audio error: {e}")
            self.controls_widget.audio_btn.setChecked(False)
    
    def upload_file(self, filepath):
        """Handle file upload"""
        try:
            # Set progress callback
            self.client.file_transfer.set_progress_callback(
                lambda name, curr, total: self.file_widget.update_upload_progress(curr, total)
            )
            
            # Upload file (this blocks, consider threading)
            success = self.client.upload_file(filepath)
            
            if success:
                self.status_bar.showMessage("File uploaded successfully")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Upload failed: {e}")
    
    def download_file(self, file_id):
        """Handle file download"""
        try:
            # Set progress callback
            self.client.file_transfer.set_progress_callback(
                lambda name, curr, total: self.file_widget.update_download_progress(curr, total)
            )
            
            # Download file (this blocks, consider threading)
            success = self.client.download_file(file_id)
            
            if success:
                self.status_bar.showMessage("File downloaded successfully")
                self.file_widget.download_complete(f"./downloads/{file_id}")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Download failed: {e}")

    def toggle_screen_share(self, enabled):
        """Handle screen share toggle"""
        try:
            if enabled:
                self.client.start_screen_share()
                self.status_bar.showMessage("Screen sharing started")
            else:
                self.client.stop_screen_share()
                self.status_bar.showMessage("Screen sharing stopped")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Screen share error: {e}")
            self.controls_widget.screen_btn.setChecked(False)



    
    def update_video_display(self):
        """Update video displays"""
        # Update local video if available
        if self.client.video_sender and self.client.video_sender.is_sending():
            if hasattr(self.client.video_sender, 'camera'):
                ret, frame = self.client.video_sender.camera.read()
                if ret:
                    self.video_widget.update_video(self.client.username + " (You)", frame)
    
    def add_chat_message(self, username, message, timestamp):
        """Add incoming chat message"""
        self.chat_widget.add_message(username, message, timestamp)
    
    def disconnect(self):
        """Handle disconnect"""
        reply = QMessageBox.question(
            self,
            "Disconnect",
            "Are you sure you want to disconnect?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.client.disconnect()
            self.close()
    
    def closeEvent(self, event: QCloseEvent):
        """Handle window close"""
        self.client.disconnect()
        event.accept()
