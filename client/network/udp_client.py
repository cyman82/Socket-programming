"""
UDP Client Base
Handles UDP socket operations for video and audio
"""

import socket
import threading


class UDPClient:
    """Base class for UDP communication"""
    
    def __init__(self, server_ip, server_port):
        """
        Initialize UDP client
        
        Args:
            server_ip: Server IP address
            server_port: UDP port to use
        """
        self.server_ip = server_ip
        self.server_port = server_port
        self.socket = None
        self.running = False
        
        # Local port for receiving
        self.local_port = 0  # OS will assign
        
    def start(self):
        """Start UDP client"""
        try:
            # Create UDP socket
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            
            # Set socket options
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            
            # Bind to any available port for receiving
            self.socket.bind(('0.0.0.0', self.local_port))
            
            # Get assigned port
            self.local_port = self.socket.getsockname()[1]
            
            self.running = True
            print(f"UDP client started on port {self.local_port} (server: {self.server_ip}:{self.server_port})")
            
            return True
            
        except Exception as e:
            print(f"Error starting UDP client: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def send_data(self, data):
        """
        Send data via UDP
        
        Args:
            data: Bytes to send
        
        Returns:
            bool: True if sent successfully
        """
        try:
            if not self.running:
                return False
            
            self.socket.sendto(data, (self.server_ip, self.server_port))
            return True
            
        except Exception as e:
            print(f"Error sending UDP data: {e}")
            return False
    
    def receive_data(self, buffer_size=65507):
        """
        Receive data via UDP
        
        Args:
            buffer_size: Buffer size for receiving
        
        Returns:
            tuple: (data, address) or (None, None) on error
        """
        try:
            if not self.running:
                return None, None
            
            # Set timeout to avoid blocking forever
            self.socket.settimeout(0.1)
            
            try:
                data, address = self.socket.recvfrom(buffer_size)
                return data, address
            except socket.timeout:
                return None, None
                
        except Exception as e:
            if self.running:
                print(f"Error receiving UDP data: {e}")
            return None, None
    
    def stop(self):
        """Stop UDP client"""
        self.running = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        
        print("UDP client stopped")
