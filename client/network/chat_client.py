"""
Chat Client
Handles text messaging
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from server.utils.protocol import MessageType


class ChatClient:
    """Manages chat messaging"""
    
    def __init__(self, tcp_client):
        """
        Initialize chat client
        
        Args:
            tcp_client: TCPClient instance for communication
        """
        self.tcp_client = tcp_client
        self.message_callback = None
        
        # Register callback for incoming chat messages
        self.tcp_client.register_callback(
            MessageType.CHAT_BROADCAST,
            self._handle_incoming_message
        )
    
    def send_message(self, message_text):
        """
        Send chat message
        
        Args:
            message_text: Text message to send
        
        Returns:
            bool: True if sent successfully
        """
        try:
            if not self.tcp_client.is_connected():
                print("Not connected to server")
                return False
            
            # Create message data
            message_data = {
                'username': self.tcp_client.username,
                'message': message_text
            }
            
            # Send via TCP
            return self.tcp_client.send_message(MessageType.CHAT_MESSAGE, message_data)
            
        except Exception as e:
            print(f"Error sending chat message: {e}")
            return False
    
    def _handle_incoming_message(self, message_data):
        """
        Handle incoming chat message from server
        
        Args:
            message_data: Message data dictionary
        """
        try:
            username = message_data.get('username', 'Unknown')
            message = message_data.get('message', '')
            timestamp = message_data.get('timestamp', '')
            
            # Call registered callback if exists
            if self.message_callback:
                self.message_callback(username, message, timestamp)
            else:
                # Default: print to console
                print(f"[{timestamp}] {username}: {message}")
            
        except Exception as e:
            print(f"Error handling incoming message: {e}")
    
    def set_message_callback(self, callback):
        """
        Set callback for incoming messages
        
        Args:
            callback: Function(username, message, timestamp)
        """
        self.message_callback = callback
    
    def get_chat_history(self):
        """
        Request chat history from server
        
        Returns:
            bool: True if request sent
        """
        # This would need server-side implementation
        # For now, just a placeholder
        pass
