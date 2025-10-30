"""
Chat Server
Handles text messaging between clients
"""

import threading
from datetime import datetime
from .utils.logger import setup_logger
from .utils.protocol import MessageType, encode_message, decode_message


class ChatServer:
    """Handles text chat functionality"""
    
    def __init__(self, connection_manager):
        self.logger = setup_logger('ChatServer')
        self.connection_manager = connection_manager
        self.chat_history = []
        self.history_lock = threading.Lock()
        self.max_history = 1000  # Store last 1000 messages
        
    def handle_message(self, sender_username, message_text):
        """
        Handle incoming chat message
        
        Args:
            sender_username: Username of message sender
            message_text: Message content
        """
        try:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Store in history
            with self.history_lock:
                self.chat_history.append({
                    'username': sender_username,
                    'message': message_text,
                    'timestamp': timestamp
                })
                
                # Limit history size
                if len(self.chat_history) > self.max_history:
                    self.chat_history = self.chat_history[-self.max_history:]
            
            # Broadcast to all clients
            self._broadcast_message(sender_username, message_text, timestamp)
            
            self.logger.info(f"Chat from {sender_username}: {message_text[:50]}")
            
        except Exception as e:
            self.logger.error(f"Error handling chat message: {e}")
    
    def _broadcast_message(self, sender, message, timestamp):
        """
        Broadcast chat message to all clients
        
        Args:
            sender: Message sender username
            message: Message text
            timestamp: Message timestamp
        """
        try:
            chat_data = {
                'username': sender,
                'message': message,
                'timestamp': timestamp
            }
            
            encoded_msg = encode_message(MessageType.CHAT_BROADCAST, chat_data)
            self.connection_manager.broadcast(encoded_msg)
            
        except Exception as e:
            self.logger.error(f"Error broadcasting message: {e}")
    
    def get_history(self, limit=100):
        """
        Get chat history
        
        Args:
            limit: Maximum number of messages to return
        
        Returns:
            list: List of chat messages
        """
        with self.history_lock:
            return self.chat_history[-limit:]
    
    def clear_history(self):
        """Clear chat history"""
        with self.history_lock:
            self.chat_history.clear()
            self.logger.info("Chat history cleared")
