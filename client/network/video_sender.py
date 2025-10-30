"""
Video Sender
Captures webcam video and sends to server via UDP
"""

import cv2
import struct
import threading
import time
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from server.config import VIDEO_UDP_PORT, MAX_VIDEO_PACKET_SIZE, VIDEO_QUALITY
from .udp_client import UDPClient


class VideoSender:
    """Captures and sends video to server"""
    
    def __init__(self, server_ip, camera_index=0):
        """
        Initialize video sender
        
        Args:
            server_ip: Server IP address
            camera_index: Camera device index (default 0)
        """
        self.server_ip = server_ip
        self.camera_index = camera_index
        self.udp_client = UDPClient(server_ip, VIDEO_UDP_PORT)
        
        self.camera = None
        self.running = False
        self.sending = False
        
        self.frame_id = 0
        self.send_thread = None
        
    def start(self):
        """Start video capture and sending"""
        try:
            # Initialize UDP client
            if not self.udp_client.start():
                return False
            
            # Open camera
            self.camera = cv2.VideoCapture(self.camera_index)
            
            if not self.camera.isOpened():
                print(f"Failed to open camera {self.camera_index}")
                return False
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.camera.set(cv2.CAP_PROP_FPS, 30)
            
            self.running = True
            self.sending = True
            
            # Start sending thread
            self.send_thread = threading.Thread(target=self._send_video)
            self.send_thread.daemon = True
            self.send_thread.start()
            
            print("Video sender started")
            return True
            
        except Exception as e:
            print(f"Error starting video sender: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _send_video(self):
        """Capture and send video frames"""
        while self.running and self.sending:
            try:
                # Capture frame
                ret, frame = self.camera.read()
                
                if not ret:
                    print("Failed to capture frame")
                    time.sleep(0.1)
                    continue
                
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
                
                # Control frame rate (30 fps = ~33ms per frame)
                time.sleep(0.033)
                
            except Exception as e:
                print(f"Error in video send loop: {e}")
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
        """Pause video sending"""
        self.sending = False
        print("Video sending paused")
    
    def resume(self):
        """Resume video sending"""
        if self.running and not self.sending:
            self.sending = True
            
            # Restart send thread if needed
            if not self.send_thread.is_alive():
                self.send_thread = threading.Thread(target=self._send_video)
                self.send_thread.daemon = True
                self.send_thread.start()
            
            print("Video sending resumed")
    
    def stop(self):
        """Stop video sender"""
        self.running = False
        self.sending = False
        
        # Wait for send thread
        if self.send_thread and self.send_thread.is_alive():
            self.send_thread.join(timeout=2)
        
        # Release camera
        if self.camera:
            self.camera.release()
        
        # Stop UDP client
        self.udp_client.stop()
        
        print("Video sender stopped")
    
    def is_sending(self):
        """Check if currently sending video"""
        return self.sending
