"""
TCP Client Connection Handler
Manages main control connection with server
"""

import socket
import threading
import struct
import logging
from datetime import datetime

# Import protocol from common (you'll need to copy protocol.py to client as well)
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))
from server.utils.protocol import MessageType, encode_message, decode_message


class TCPClient:
    """Handles TCP connection to server"""
    
    def __init__(self, server_ip, server_port=5000):
        """
        Initialize TCP client
        
        Args:
            server_ip: Server IP address
            server_port: Server TCP port (default 5000)
        """
        self.server_ip = server_ip
        self.server_port = server_port
        self.socket = None
        self.connected = False
        self.username = None
        
        # Setup logging
        self.logger = logging.getLogger('TCPClient')
        self.logger.setLevel(logging.INFO)
        
        # Message callbacks
        self.message_callbacks = {}
        self.user_list_callback = None
        
        # Receive thread
        self.receive_thread = None
        self.running = False
        
    def connect(self, username):
        """
        Connect to server
        
        Args:
            username: User's username
        
        Returns:
            bool: True if connection successful
        """
        try:
            self.username = username
            
            # Create TCP socket
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)  # 10 second timeout
            
            # Connect to server
            self.logger.info(f"Connecting to {self.server_ip}:{self.server_port}")
            self.socket.connect((self.server_ip, self.server_port))
            
            # Send connection message
            connect_msg = encode_message(MessageType.CONNECT, {
                'username': username,
                'timestamp': datetime.now().isoformat()
            })
            self.socket.send(connect_msg)
            
            # Wait for response
            response = self.socket.recv(4096)
            msg_type, msg_data = decode_message(response)
            
            if msg_type == MessageType.CONNECT and msg_data.get('status') == 'success':
                self.connected = True
                self.running = True
                self.logger.info("Connected to server successfully")
                
                # Start receive thread
                self.receive_thread = threading.Thread(target=self._receive_messages)
                self.receive_thread.daemon = True
                self.receive_thread.start()
                
                # Start heartbeat thread
                heartbeat_thread = threading.Thread(target=self._send_heartbeat)
                heartbeat_thread.daemon = True
                heartbeat_thread.start()
                
                return True
            else:
                self.logger.error(f"Connection failed: {msg_data}")
                return False
                
        except Exception as e:
            self.logger.error(f"Connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from server"""
        try:
            if self.connected:
                # Send disconnect message
                disconnect_msg = encode_message(MessageType.DISCONNECT, {
                    'username': self.username
                })
                self.socket.send(disconnect_msg)
                
                self.running = False
                self.connected = False
                
                if self.socket:
                    self.socket.close()
                
                self.logger.info("Disconnected from server")
                
        except Exception as e:
            self.logger.error(f"Disconnect error: {e}")
    
    def _receive_messages(self):
        """Receive messages from server in background thread"""
        import socket as sock  # For timeout exception handling
        
        while self.running:
            try:
                # Receive data with timeout handling
                try:
                    data = self.socket.recv(8192)
                except sock.timeout:
                    # Timeout is normal - just continue waiting
                    continue
                
                # Check if connection closed
                if not data:
                    self.logger.warning("Server closed connection")
                    break
                
                # Decode message
                msg_type, msg_data = decode_message(data)
                
                # Handle message based on type
                if msg_type == MessageType.HEARTBEAT:
                    # Send heartbeat response
                    self._send_heartbeat()
                
                elif msg_type == MessageType.USER_LIST:
                    self.logger.info(f"Received user list: {msg_data}")
                    # Check in message_callbacks dictionary (not user_list_callback)
                    if MessageType.USER_LIST in self.message_callbacks:
                        self.message_callbacks[MessageType.USER_LIST](msg_data)
                    else:
                        self.logger.warning("User list callback not registered in message_callbacks")
                
                # Handle other registered callbacks
                elif msg_type in self.message_callbacks:
                    self.message_callbacks[msg_type](msg_data)
                else:
                    self.logger.debug(f"Unhandled message type: {msg_type}")
                    
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error receiving message: {e}")
                    import traceback
                    traceback.print_exc()


    
    def _send_heartbeat(self):
        """Send periodic heartbeat to server"""
        import time
        
        while self.running:
            try:
                time.sleep(30)  # Send heartbeat every 30 seconds
                
                if self.connected:
                    heartbeat_msg = encode_message(MessageType.HEARTBEAT, {
                        'username': self.username,
                        'timestamp': datetime.now().isoformat()
                    })
                    self.socket.send(heartbeat_msg)
                    
            except Exception as e:
                if self.running:
                    self.logger.error(f"Heartbeat error: {e}")
    
    def register_callback(self, message_type, callback):
        """
        Register callback for message type
        
        Args:
            message_type: MessageType enum value
            callback: Function to call when message received
        """
        self.message_callbacks[message_type] = callback

    def register_user_list_callback(self, callback):
        """
        Register callback for user list updates
        
        Args:
            callback: Function(data) to call when USER_LIST message received
        """
        print(f"[DEBUG] Registering user list callback")
        self.message_callbacks[MessageType.USER_LIST] = callback
        self.logger.info("User list callback registered for MessageType.USER_LIST")
        print(f"[DEBUG] Current callbacks registered: {list(self.message_callbacks.keys())}")



    
    def send_message(self, message_type, data):
        """
        Send message to server
        
        Args:
            message_type: MessageType enum value
            data: Dictionary containing message data
        
        Returns:
            bool: True if sent successfully
        """
        try:
            if not self.connected:
                self.logger.error("Not connected to server")
                return False
            
            message = encode_message(message_type, data)
            self.socket.send(message)
            return True
            
        except Exception as e:
            self.logger.error(f"Send error: {e}")
            return False
    
    def is_connected(self):
        """Check if connected to server"""
        return self.connected
