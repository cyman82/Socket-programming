"""
Video Widget
Displays video streams from multiple users
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
import cv2
import numpy as np


class VideoDisplayWidget(QWidget):
    """Widget for displaying a single video stream"""
    
    def __init__(self, username, parent=None):
        super().__init__(parent)
        self.username = username
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Video display label
        self.video_label = QLabel()
        self.video_label.setMinimumSize(320, 240)
        self.video_label.setMaximumSize(640, 480)
        self.video_label.setStyleSheet("border: 2px solid #333; background-color: black;")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setText("No Video")
        layout.addWidget(self.video_label)
        
        # Username label
        username_label = QLabel(self.username)
        username_label.setAlignment(Qt.AlignCenter)
        username_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(username_label)
        
        self.setLayout(layout)
    
    def update_frame(self, frame):
        """
        Update the video frame
        
        Args:
            frame: OpenCV frame (numpy array)
        """
        if frame is None:
            self.video_label.setText("No Video")
            return
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Get image dimensions
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        
        # Convert to QImage
        qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        
        # Scale to fit label while maintaining aspect ratio
        pixmap = QPixmap.fromImage(qt_image)
        scaled_pixmap = pixmap.scaled(
            self.video_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        self.video_label.setPixmap(scaled_pixmap)


class VideoWidget(QWidget):
    """Main widget for displaying multiple video streams"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.video_displays = {}  # {username: VideoDisplayWidget}
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Scroll area for video grid
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        # Container widget for video displays
        self.container = QWidget()
        self.grid_layout = QHBoxLayout()
        self.grid_layout.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.container.setLayout(self.grid_layout)
        
        scroll_area.setWidget(self.container)
        main_layout.addWidget(scroll_area)
        
        self.setLayout(main_layout)
    
    def add_video_display(self, username):
        """
        Add a video display for a user
        
        Args:
            username: Username
        """
        if username not in self.video_displays:
            video_display = VideoDisplayWidget(username)
            self.video_displays[username] = video_display
            self.grid_layout.addWidget(video_display)
    
    def remove_video_display(self, username):
        """
        Remove a video display
        
        Args:
            username: Username
        """
        if username in self.video_displays:
            widget = self.video_displays[username]
            self.grid_layout.removeWidget(widget)
            widget.deleteLater()
            del self.video_displays[username]
    
    def update_video(self, username, frame):
        """
        Update video frame for a user
        
        Args:
            username: Username
            frame: OpenCV frame
        """
        if username in self.video_displays:
            self.video_displays[username].update_frame(frame)
    
    def clear_all(self):
        """Remove all video displays"""
        for username in list(self.video_displays.keys()):
            self.remove_video_display(username)
