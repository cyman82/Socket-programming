"""
Video Capture Module
Handles webcam capture for local display
"""

import cv2
import threading


class VideoCapture:
    """Manages webcam capture"""
    
    def __init__(self, camera_index=0):
        """
        Initialize video capture
        
        Args:
            camera_index: Camera device index
        """
        self.camera_index = camera_index
        self.camera = None
        self.current_frame = None
        self.running = False
        
        self.capture_thread = None
        self.frame_lock = threading.Lock()
        
    def start(self):
        """Start capturing video"""
        try:
            self.camera = cv2.VideoCapture(self.camera_index)
            
            if not self.camera.isOpened():
                print(f"Failed to open camera {self.camera_index}")
                return False
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.camera.set(cv2.CAP_PROP_FPS, 30)
            
            self.running = True
            
            # Start capture thread
            self.capture_thread = threading.Thread(target=self._capture_loop)
            self.capture_thread.daemon = True
            self.capture_thread.start()
            
            print("Video capture started")
            return True
            
        except Exception as e:
            print(f"Error starting video capture: {e}")
            return False
    
    def _capture_loop(self):
        """Continuously capture frames"""
        while self.running:
            try:
                ret, frame = self.camera.read()
                
                if ret:
                    with self.frame_lock:
                        self.current_frame = frame
                
            except Exception as e:
                print(f"Error in capture loop: {e}")
    
    def get_frame(self):
        """
        Get current frame
        
        Returns:
            numpy.ndarray: Current frame or None
        """
        with self.frame_lock:
            return self.current_frame.copy() if self.current_frame is not None else None
    
    def stop(self):
        """Stop video capture"""
        self.running = False
        
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=2)
        
        if self.camera:
            self.camera.release()
        
        print("Video capture stopped")
