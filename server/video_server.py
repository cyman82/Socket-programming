"""
Video Streaming Server
Receives video streams from clients via UDP and broadcasts to all others
"""


import socket
import threading
import struct
from collections import defaultdict
from .utils.logger import setup_logger
from .utils.protocol import MessageType, create_packet_header, parse_packet_header
from .config import (
    SERVER_HOST, VIDEO_UDP_PORT, UDP_BUFFER_SIZE,
    MAX_VIDEO_PACKET_SIZE
)



class VideoServer:
    """Handles video streaming for multiple clients"""
    
    def __init__(self, connection_manager):
        self.logger = setup_logger('VideoServer')
        self.connection_manager = connection_manager
        self.running = False
        self.video_socket = None
        
        # Store partial frames from clients
        # {client_address: {frame_id: {packet_id: packet_data}}}
        self.frame_buffers = defaultdict(lambda: defaultdict(dict))
        self.frame_lock = threading.Lock()
        
        # Track client addresses
        self.client_addresses = {}  # {username: udp_address}
        self.address_lock = threading.Lock()
        
    def start(self):
        """Start the video server"""
        try:
            self.video_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.video_socket.bind((SERVER_HOST, VIDEO_UDP_PORT))
            self.running = True
            
            self.logger.info(f"Video server started on {SERVER_HOST}:{VIDEO_UDP_PORT}")
            
            # Start receiving video streams
            receive_thread = threading.Thread(target=self._receive_video)
            receive_thread.daemon = True
            receive_thread.start()
            
        except Exception as e:
            self.logger.error(f"Failed to start video server: {e}")
            raise
    
    def _receive_video(self):
        """Receive video from clients and broadcast to others"""
        self.logger.info("Video receive thread started")
        
        while self.running:
            try:
                # Receive video packet - FIXED: use self.video_socket
                data, sender_address = self.video_socket.recvfrom(65535)
                
                # Broadcast to all other clients
                broadcast_count = 0
                with self.connection_manager.clients_lock:
                    for client_socket, client_info in self.connection_manager.clients.items():
                        client_address = client_info.address
                        
                        # Don't send back to sender
                        if client_address[0] != sender_address[0]:
                            try:
                                # Send to client's IP on video UDP port - FIXED: use self.video_socket
                                self.video_socket.sendto(data, (client_address[0], VIDEO_UDP_PORT))
                                broadcast_count += 1
                            except Exception as e:
                                self.logger.error(f"Error sending video to {client_address}: {e}")
                
                if broadcast_count > 0:
                    self.logger.debug(f"[VIDEO] Broadcasted to {broadcast_count} clients")
                    
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error receiving video: {e}")
    
    def _broadcast_complete_frame(self, sender_username, frame_id):
        """
        Broadcast complete video frame to all clients except sender
        
        Args:
            sender_username: Username of frame sender
            frame_id: Frame identifier
        """
        try:
            # Reconstruct frame from packets
            packets = self.frame_buffers[sender_username][frame_id]
            sorted_packets = [packets[i] for i in sorted(packets.keys())]
            complete_frame = b''.join(sorted_packets)
            
            # Prepare header with sender info
            username_bytes = sender_username.encode('utf-8')
            username_length = struct.pack('!I', len(username_bytes))
            frame_id_bytes = struct.pack('!I', frame_id)
            frame_size = struct.pack('!I', len(complete_frame))
            
            # Split frame into packets for broadcasting
            total_packets = (len(complete_frame) + MAX_VIDEO_PACKET_SIZE - 1) // MAX_VIDEO_PACKET_SIZE
            
            with self.address_lock:
                # Broadcast to all clients except sender
                for username, address in self.client_addresses.items():
                    if username != sender_username:
                        for packet_id in range(total_packets):
                            start = packet_id * MAX_VIDEO_PACKET_SIZE
                            end = min(start + MAX_VIDEO_PACKET_SIZE, len(complete_frame))
                            packet_data = complete_frame[start:end]
                            
                            # Create packet with header
                            packet = (username_length + username_bytes + frame_id_bytes +
                                    struct.pack('!I', packet_id) +
                                    struct.pack('!I', total_packets) +
                                    packet_data)
                            
                            try:
                                self.video_socket.sendto(packet, address)
                            except Exception as e:
                                self.logger.error(f"Error sending to {username}: {e}")
            
            self.logger.debug(f"Broadcasted frame {frame_id} from {sender_username}")
            
        except Exception as e:
            self.logger.error(f"Error broadcasting frame: {e}")
    
    def _cleanup_frame_buffer(self, username, current_frame_id):
        """Clean up old frames from buffer"""
        try:
            # Keep only the last 5 frames
            frame_ids = sorted(self.frame_buffers[username].keys())
            for old_frame_id in frame_ids[:-5]:
                if old_frame_id < current_frame_id:
                    del self.frame_buffers[username][old_frame_id]
        except Exception as e:
            self.logger.error(f"Error cleaning buffer: {e}")
    
    def register_client(self, username, udp_address):
        """
        Register client's UDP address
        
        Args:
            username: Client username
            udp_address: Client's UDP address (ip, port)
        """
        with self.address_lock:
            self.client_addresses[username] = udp_address
            self.logger.info(f"Registered video client {username} at {udp_address}")
    
    def unregister_client(self, username):
        """
        Unregister client
        
        Args:
            username: Client username to remove
        """
        with self.address_lock:
            if username in self.client_addresses:
                del self.client_addresses[username]
                self.logger.info(f"Unregistered video client {username}")
        
        with self.frame_lock:
            if username in self.frame_buffers:
                del self.frame_buffers[username]
    
    def stop(self):
        """Stop the video server"""
        self.logger.info("Stopping video server")
        self.running = False
        
        if self.video_socket:
            self.video_socket.close()
