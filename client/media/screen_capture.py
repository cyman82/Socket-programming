"""
Screen Capture
Captures screen for sharing
"""

import mss
import numpy as np


class ScreenCapture:
    """Captures screen using MSS"""
    
    def __init__(self, monitor_number=1):
        """
        Initialize screen capture
        
        Args:
            monitor_number: Monitor to capture (1 = primary, 0 = all monitors)
        """
        self.monitor_number = monitor_number
        self.sct = None
        self.monitor = None
        self.running = False
        
    def start(self):
        """Start screen capture"""
        try:
            self.sct = mss.mss()
            
            # Get monitor information
            self.monitor = self.sct.monitors[self.monitor_number]
            
            self.running = True
            print(f"Screen capture started: {self.monitor}")
            return True
            
        except Exception as e:
            print(f"Error starting screen capture: {e}")
            return False
    
    def capture_frame(self):
        """
        Capture a single frame
        
        Returns:
            numpy.ndarray: Captured frame in BGR format (OpenCV compatible)
        """
        try:
            if not self.running:
                return None
            
            # Capture screenshot
            screenshot = self.sct.grab(self.monitor)
            
            # Convert to numpy array (BGRA format)
            img = np.array(screenshot)
            
            # Convert BGRA to BGR (remove alpha channel)
            # MSS returns BGRA, OpenCV uses BGR
            img = img[:, :, :3]  # Keep only BGR channels, remove alpha
            
            return img
            
        except Exception as e:
            print(f"Error capturing screen frame: {e}")
            return None
    
    def get_available_monitors(self):
        """
        Get list of available monitors
        
        Returns:
            list: Monitor information dictionaries
        """
        try:
            with mss.mss() as sct:
                return sct.monitors
        except Exception as e:
            print(f"Error getting monitors: {e}")
            return []
    
    def stop(self):
        """Stop screen capture"""
        self.running = False
        if self.sct:
            self.sct.close()
        print("Screen capture stopped")
