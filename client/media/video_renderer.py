"""
Video Renderer
Handles display of received video streams
"""

import cv2
import numpy as np
import struct
import threading
from collections import defaultdict


class VideoRenderer:
    """Renders video streams from multiple clients"""
    
    def __init__(self, udp_client):
        """
        Initialize video renderer
        
        Args:
            udp_client: UDPClient instance for receiving
        """
        self.udp_client = udp_client
        self.running = False
        
        # Store incoming video frames
        # {client_address: {frame_id: {packet_id: packet_data}}}
        self.frame_buffers = defaultdict(lambda: defaultdict(dict))
        self.frame_metadata = defaultdict(dict)
        self.frame_lock = threading.Lock()
        
        # Store completed frames for display
        # {client_address: latest_frame}
        self.display_frames = {}
        
        self.receive_thread = None
        
    def start(self):
        """Start receiving and rendering video"""
        try:
            self.running = True
            
            # Start receive thread
            self.receive_thread = threading.Thread(target=self._receive_video)
            self.receive_thread.daemon = True
            self.receive_thread.start()
            
            print("Video renderer started")
            return True
            
        except Exception as e:
            print(f"Error starting video renderer: {e}")
            return False
    
    def _receive_video(self):
        """Receive video packets"""
        while self.running:
            try:
                data, client_address = self.udp_client.receive_data()
                
                if data is None:
                    continue
                
                if len(data) < 20:
                    continue
                
                # Parse header
                frame_id = struct.unpack('!Q', data[:8])[0]
                packet_id = struct.unpack('!I', data[8:12])[0]
                total_packets = struct.unpack('!I', data[12:16])[0]
                packet_size = struct.unpack('!I', data[16:20])[0]
                
                # Extract video data
                video_data = data[20:20+packet_size]
                
                # Store packet
                with self.frame_lock:
                    self.frame_buffers[client_address][frame_id][packet_id] = video_data
                    self.frame_metadata[client_address][frame_id] = total_packets
                    
                    # Check if frame is complete
                    if len(self.frame_buffers[client_address][frame_id]) == total_packets:
                        self._process_complete_frame(client_address, frame_id)
                
            except Exception as e:
                if self.running:
                    print(f"Error receiving video: {e}")
    
    def _process_complete_frame(self, client_address, frame_id):
        """
        Process and decode complete frame
        
        Args:
            client_address: Client address
            frame_id: Frame ID
        """
        try:
            # Reconstruct frame
            packets = self.frame_buffers[client_address][frame_id]
            sorted_packets = [packets[i] for i in sorted(packets.keys())]
            complete_frame_data = b''.join(sorted_packets)
            
            # Decode JPEG
            frame_array = np.frombuffer(complete_frame_data, dtype=np.uint8)
            frame = cv2.imdecode(frame_array, cv2.IMREAD_COLOR)
            
            if frame is not None:
                self.display_frames[client_address] = frame
            
            # Clean up
            del self.frame_buffers[client_address][frame_id]
            del self.frame_metadata[client_address][frame_id]
            
        except Exception as e:
            print(f"Error processing frame: {e}")
    
    def get_frame(self, client_address):
        """
        Get latest frame for specific client
        
        Args:
            client_address: Client address
        
        Returns:
            numpy.ndarray: Frame or None
        """
        return self.display_frames.get(client_address)
    
    def get_all_frames(self):
        """
        Get all available frames
        
        Returns:
            dict: {client_address: frame}
        """
        return self.display_frames.copy()
    
    def stop(self):
        """Stop video renderer"""
        self.running = False
        
        if self.receive_thread and self.receive_thread.is_alive():
            self.receive_thread.join(timeout=2)
        
        with self.frame_lock:
            self.frame_buffers.clear()
            self.frame_metadata.clear()
        
        self.display_frames.clear()
        
        print("Video renderer stopped")
