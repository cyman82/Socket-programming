"""
Main Server Entry Point
Coordinates all server components
"""

import signal
import sys
import threading
import time
from .utils.logger import setup_logger
from .config import SERVER_HOST, TCP_PORT
from .connection_manager import ConnectionManager
from .session_manager import SessionManager
from .video_server import VideoServer
from .audio_server import AudioServer
from .chat_server import ChatServer
from .file_server import FileServer
from .screen_share_server import ScreenShareServer
from .utils.protocol import MessageType, decode_message


class LANCommServer:
    """Main server class coordinating all components"""
    
    def __init__(self):
        self.logger = setup_logger('LANCommServer')
        self.running = False
        
        # Initialize components
        self.connection_manager = ConnectionManager()
        self.session_manager = SessionManager()
        self.video_server = VideoServer(self.connection_manager)
        self.audio_server = AudioServer(self.connection_manager)
        self.chat_server = ChatServer(self.connection_manager)
        self.file_server = FileServer(self.connection_manager)
        self.screen_share_server = ScreenShareServer(
            self.connection_manager, 
            self.session_manager
        )
        
        # Message handler mapping
        self.message_handlers = {
            MessageType.CHAT_MESSAGE: self._handle_chat_message,
            MessageType.VIDEO_START: self._handle_video_control,
            MessageType.VIDEO_STOP: self._handle_video_control,
            MessageType.AUDIO_START: self._handle_audio_control,
            MessageType.AUDIO_STOP: self._handle_audio_control,
            MessageType.SCREEN_START: self._handle_screen_control,
            MessageType.SCREEN_STOP: self._handle_screen_control,
        }
    
    def start(self):
        """Start all server components"""
        try:
            self.logger.info("=" * 60)
            self.logger.info("LAN Multi-User Communication Server Starting...")
            self.logger.info("=" * 60)
            
            # Start all components
            self.logger.info("Starting Connection Manager...")
            self.connection_manager.start()
            
            self.logger.info("Starting Video Server...")
            self.video_server.start()
            
            self.logger.info("Starting Audio Server...")
            self.audio_server.start()
            
            self.logger.info("Starting File Server...")
            self.file_server.start()
            
            self.logger.info("Starting Screen Share Server...")
            self.screen_share_server.start()
            
            self.running = True
            
            self.logger.info("=" * 60)
            self.logger.info(f"Server running on {SERVER_HOST}:{TCP_PORT}")
            self.logger.info("Press Ctrl+C to stop the server")
            self.logger.info("=" * 60)
            
            # Start message processing thread
            message_thread = threading.Thread(target=self._process_messages)
            message_thread.daemon = True
            message_thread.start()
            
            # Start status monitor thread
            monitor_thread = threading.Thread(target=self._status_monitor)
            monitor_thread.daemon = True
            monitor_thread.start()
            
            # Keep main thread alive
            while self.running:
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.logger.info("\nShutdown signal received")
            self.stop()
        except Exception as e:
            self.logger.error(f"Error starting server: {e}")
            self.stop()
            raise
    
    def _process_messages(self):
        """Process incoming messages from clients"""
        while self.running:
            try:
                # This is a simplified version
                # In production, integrate with connection_manager's message loop
                time.sleep(0.1)
                
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error processing messages: {e}")
    
    def _handle_chat_message(self, sender_socket, message_data):
        """Handle chat message"""
        self.chat_server.handle_chat_message(sender_socket, message_data)
    
    def _handle_video_control(self, sender_socket, message_data):
        """Handle video control messages"""
        username = message_data.get('username')
        msg_type = message_data.get('type')
        
        if msg_type == 'start':
            self.session_manager.toggle_video(username, True)
            self.logger.info(f"{username} started video")
        else:
            self.session_manager.toggle_video(username, False)
            self.logger.info(f"{username} stopped video")
    
    def _handle_audio_control(self, sender_socket, message_data):
        """Handle audio control messages"""
        username = message_data.get('username')
        msg_type = message_data.get('type')
        
        if msg_type == 'start':
            self.session_manager.toggle_audio(username, True)
            self.logger.info(f"{username} started audio")
        else:
            self.session_manager.toggle_audio(username, False)
            self.logger.info(f"{username} stopped audio")
    
    def _handle_screen_control(self, sender_socket, message_data):
        """Handle screen sharing control messages"""
        username = message_data.get('username')
        msg_type = message_data.get('type')
        
        if msg_type == 'start':
            if self.session_manager.set_presenter(username):
                self.logger.info(f"{username} started presenting")
        else:
            self.screen_share_server.stop_presentation(username)
    
    def _status_monitor(self):
        """Monitor and log server status periodically"""
        while self.running:
            try:
                time.sleep(60)  # Log status every minute
                
                client_count = self.connection_manager.get_client_count()
                active_sessions = len(self.session_manager.get_all_sessions())
                presenter = self.session_manager.get_presenter()
                
                self.logger.info(
                    f"Status - Clients: {client_count}, "
                    f"Sessions: {active_sessions}, "
                    f"Presenter: {presenter or 'None'}"
                )
                
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error in status monitor: {e}")
    
    def stop(self):
        """Stop all server components"""
        if not self.running:
            return
        
        self.logger.info("=" * 60)
        self.logger.info("Shutting down server...")
        self.logger.info("=" * 60)
        
        self.running = False
        
        # Stop all components
        self.logger.info("Stopping Screen Share Server...")
        self.screen_share_server.stop()
        
        self.logger.info("Stopping File Server...")
        self.file_server.stop()
        
        self.logger.info("Stopping Audio Server...")
        self.audio_server.stop()
        
        self.logger.info("Stopping Video Server...")
        self.video_server.stop()
        
        self.logger.info("Stopping Connection Manager...")
        self.connection_manager.stop()
        
        self.logger.info("=" * 60)
        self.logger.info("Server stopped successfully")
        self.logger.info("=" * 60)


def signal_handler(sig, frame):
    """Handle shutdown signals"""
    print("\nShutdown signal received")
    sys.exit(0)


def main():
    """Main entry point"""
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create and start server
    server = LANCommServer()
    
    try:
        server.start()
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
