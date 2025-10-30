"""
Screen Sender
Captures screen and sends to server via UDP
"""

import cv2
import struct
import threading
import time
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from server.config import SCREEN_SHARE_PORT, MAX_VIDEO_PACKET_SIZE, VIDEO_QUALITY
from .udp_client import UDPClient

# Import screen capture
try:
    from ..media.screen_capture import ScreenCapture
except ImportError:
    from client.media.screen_capture import ScreenCapture


class ScreenSender:
    """Captures and sends screen to server"""
    
    def __init__(self, server_ip, monitor_number=1):
        """
        Initialize screen sender
        
        Args:
            server_ip: Server IP address
            monitor_number: Monitor to capture (1 = primary monitor)
        """
        self.server_ip = server_ip
        self.monitor_number = monitor_number
        self.udp_client = UDPClient(server_ip, SCREEN_SHARE_PORT)
        
        self.screen_capture = None
        self.running = False
        self.sending = False
        
        self.frame_id = 0
        self.send_thread = None
        
    def start(self):
        """Start screen capture and sending"""
        try:
            # Initialize UDP client
            if not self.udp_client.start():
                return False
            
            # Initialize screen capture
            self.screen_capture = ScreenCapture(self.monitor_number)
            
            if not self.screen_capture.start():
                print("Failed to start screen capture")
                return False
            
            self.running = True
            self.sending = True
            
            # Start sending thread
            self.send_thread = threading.Thread(target=self._send_screen)
            self.send_thread.daemon = True
            self.send_thread.start()
            
            print("Screen sender started")
            return True
            
        except Exception as e:
            print(f"Error starting screen sender: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _send_screen(self):
        """Capture and send screen frames"""
        while self.running and self.sending:
            try:
                # Capture frame
                frame = self.screen_capture.capture_frame()
                
                if frame is None:
                    time.sleep(0.1)
                    continue
                
                # Resize frame for better performance (optional)
                # Reduce resolution to 1280x720 for better network performance
                height, width = frame.shape[:2]
                if width > 1280:
                    scale = 1280 / width
                    new_width = int(width * scale)
                    new_height = int(height * scale)
                    frame = cv2.resize(frame, (new_width, new_height))
                
                # Encode frame as JPEG
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), VIDEO_QUALITY]
                result, encoded_frame = cv2.imencode('.jpg', frame, encode_param)
                
                if not result:
                    continue
                
                # Convert to bytes
                frame_data = encoded_frame.tobytes()
                
                # Send frame
                self._send_frame(frame_data)
                
                # Increment frame ID
                self.frame_id += 1
                
                # Control frame rate (15 fps for screen share = ~66ms per frame)
                time.sleep(0.066)
                
            except Exception as e:
                print(f"Error in screen send loop: {e}")
                time.sleep(0.1)
    
    def _send_frame(self, frame_data):
        """
        Split and send frame as UDP packets
        
        Args:
            frame_data: Encoded frame bytes
        """
        try:
            frame_size = len(frame_data)
            total_packets = (frame_size + MAX_VIDEO_PACKET_SIZE - 1) // MAX_VIDEO_PACKET_SIZE
            
            # Send each packet
            for packet_id in range(total_packets):
                start = packet_id * MAX_VIDEO_PACKET_SIZE
                end = min(start + MAX_VIDEO_PACKET_SIZE, frame_size)
                chunk = frame_data[start:end]
                
                # Create packet with header
                # Header: [frame_id (8 bytes)][packet_id (4 bytes)]
                #         [total_packets (4 bytes)][packet_size (4 bytes)]
                frame_id_bytes = struct.pack('!Q', self.frame_id)
                header = struct.pack('!III', packet_id, total_packets, len(chunk))
                
                packet = frame_id_bytes + header + chunk
                
                # Send packet
                self.udp_client.send_data(packet)
            
        except Exception as e:
            print(f"Error sending frame: {e}")
    
    def pause(self):
        """Pause screen sending"""
        self.sending = False
        print("Screen sharing paused")
    
    def resume(self):
        """Resume screen sending"""
        if self.running and not self.sending:
            self.sending = True
            
            # Restart send thread if needed
            if not self.send_thread.is_alive():
                self.send_thread = threading.Thread(target=self._send_screen)
                self.send_thread.daemon = True
                self.send_thread.start()
            
            print("Screen sharing resumed")
    
    def stop(self):
        """Stop screen sender"""
        self.running = False
        self.sending = False
        
        # Wait for send thread
        if self.send_thread and self.send_thread.is_alive():
            self.send_thread.join(timeout=2)
        
        # Stop screen capture
        if self.screen_capture:
            self.screen_capture.stop()
        
        # Stop UDP client
        self.udp_client.stop()
        
        print("Screen sender stopped")
    
    def is_sending(self):
        """Check if currently sending screen"""
        return self.sending
