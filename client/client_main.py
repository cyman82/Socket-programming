"""
Main Client Application
Entry point for the LAN communication client
"""

import sys
import signal
import time
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from client.network.tcp_client import TCPClient
from client.network.video_sender import VideoSender
from client.network.screen_sender import ScreenSender
from client.network.audio_sender import AudioSender
from client.network.chat_client import ChatClient
from client.network.file_transfer import FileTransfer
from server.config import VIDEO_UDP_PORT, AUDIO_UDP_PORT


class LANCommClient:
    """Main client application"""
    
    def __init__(self, server_ip, username):
        """
        Initialize client
        
        Args:
            server_ip: Server IP address
            username: Username for this client
        """
        self.server_ip = server_ip
        self.username = username
        
        # Network components
        self.tcp_client = None
        self.video_sender = None
        self.audio_sender = None
        self.screen_sender = None 
        self.chat_client = None
        self.file_transfer = None
        
        # State
        self.connected = False
        self.video_enabled = False
        self.audio_enabled = False
        self.screen_share_enabled = False
        self.main_window = None 
        
    def connect(self):
        """Connect to server"""
        try:
            print("=" * 60)
            print(f"Connecting to server at {self.server_ip}...")
            print("=" * 60)
            
            # Initialize TCP client
            self.tcp_client = TCPClient(self.server_ip)
            
            if not self.tcp_client.connect(self.username):
                print("Failed to connect to server")
                return False
            
            # Initialize chat client
            self.chat_client = ChatClient(self.tcp_client)
            self.chat_client.set_message_callback(self._on_chat_message)
            
            # Register user list callback with better error checking
            print("[DEBUG] Checking for register_user_list_callback method...")
            if hasattr(self.tcp_client, 'register_user_list_callback'):
                print("[DEBUG] Method found! Registering callback...")
                self.tcp_client.register_user_list_callback(self._handle_user_list)
                print("[DEBUG] Callback registered successfully!")
            else:
                print("[WARNING] register_user_list_callback method NOT FOUND!")
            
            # Initialize file transfer
            self.file_transfer = FileTransfer(self.server_ip, self.username)
            
            self.connected = True
            
            print("=" * 60)
            print("Connected successfully!")
            print("=" * 60)
            
            return True
            
        except Exception as e:
            print(f"Error connecting: {e}")
            import traceback
            traceback.print_exc()
            return False


    
    def start_video(self):
        """Start video streaming"""
        try:
            if self.video_enabled:
                print("Video already enabled")
                return
            
            print("Starting video...")
            
            # Initialize video sender
            self.video_sender = VideoSender(self.server_ip)
            
            if not self.video_sender.start():
                print("Failed to start video")
                return False
            
            self.video_enabled = True
            print("Video started successfully!")
            return True
            
        except Exception as e:
            print(f"Error starting video: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def stop_video(self):
        """Stop video streaming"""
        try:
            if not self.video_enabled:
                return
            
            print("Stopping video...")
            
            if self.video_sender:
                self.video_sender.stop()
            
            self.video_enabled = False
            print("Video stopped")
            
        except Exception as e:
            print(f"Error stopping video: {e}")
    
    def start_audio(self):
        """Start audio streaming"""
        try:
            if self.audio_enabled:
                print("Audio already enabled")
                return
            
            print("Starting audio...")
            
            # Initialize audio sender
            self.audio_sender = AudioSender(self.server_ip)
            
            if not self.audio_sender.start():
                print("Failed to start audio")
                return False
            
            self.audio_enabled = True
            print("Audio started successfully!")
            return True
            
        except Exception as e:
            print(f"Error starting audio: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def stop_audio(self):
        """Stop audio streaming"""
        try:
            if not self.audio_enabled:
                return
            
            print("Stopping audio...")
            
            if self.audio_sender:
                self.audio_sender.stop()
            
            self.audio_enabled = False
            print("Audio stopped")
            
        except Exception as e:
            print(f"Error stopping audio: {e}")
    
    def toggle_video(self):
        """Toggle video on/off"""
        if self.video_enabled:
            self.stop_video()
        else:
            self.start_video()
    
    def toggle_audio(self):
        """Toggle audio on/off"""
        if self.audio_enabled:
            self.stop_audio()
        else:
            self.start_audio()
    
    def send_message(self, message):
        """
        Send chat message
        
        Args:
            message: Text message to send
        """
        if not self.connected:
            print("Not connected")
            return
        
        self.chat_client.send_message(message)
    
    def upload_file(self, filepath):
        """
        Upload file to server
        
        Args:
            filepath: Path to file
        """
        if not self.connected:
            print("Not connected")
            return
        
        self.file_transfer.upload_file(filepath)
    
    def download_file(self, file_id, save_dir='./downloads'):
        """
        Download file from server
        
        Args:
            file_id: File ID
            save_dir: Directory to save file
        """
        if not self.connected:
            print("Not connected")
            return
        
        self.file_transfer.download_file(file_id, save_dir)
    
    def _on_chat_message(self, username, message, timestamp):
        """Handle incoming chat message"""
        print(f"\n[{timestamp}] {username}: {message}")
        print("> ", end='', flush=True)  # Restore prompt

    def _handle_user_list(self, data):
        """
        Handle user list update from server
        
        Args:
            data: Dictionary containing 'users' (list) and 'count' (int)
        """
        try:
            users = data.get('users', [])
            count = data.get('count', 0)
            
            print(f"\n{'='*60}")
            print(f"USER LIST UPDATE: {count} users online")
            print(f"Users: {', '.join(users)}")
            print(f"{'='*60}\n")
            
            # Update GUI if available
            if self.main_window and hasattr(self.main_window, 'users_widget'):
                # Clear existing users
                self.main_window.users_widget.clear_users()
                
                # Add all users except self
                for username in users:
                    if username != self.username:
                        self.main_window.users_widget.add_user(username)
                        print(f"[GUI] Added user to list: {username}")
            else:
                print("[INFO] GUI not initialized - user list update pending")
            
        except Exception as e:
            print(f"Error handling user list: {e}")
            import traceback
            traceback.print_exc()

    
    def disconnect(self):
        """Disconnect from server"""
        try:
            print("\nDisconnecting...")
            
            # Stop media streams
            self.stop_video()
            self.stop_audio()
            
            # Disconnect TCP
            if self.tcp_client:
                self.tcp_client.disconnect()
            
            self.connected = False
            print("Disconnected")
            
        except Exception as e:
            print(f"Error disconnecting: {e}")
    
    def run_interactive(self):
        """Run interactive command-line interface"""
        print("\n" + "=" * 60)
        print("LAN Communication Client - Interactive Mode")
        print("=" * 60)
        print("\nCommands:")
        print("  video     - Toggle video on/off")
        print("  audio     - Toggle audio on/off")
        print("  upload    - Upload a file")
        print("  download  - Download a file")
        print("  quit/exit - Disconnect and quit")
        print("  Any other text will be sent as chat message")
        print("=" * 60)
        print()
        
        while self.connected:
            try:
                user_input = input("> ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['quit', 'exit']:
                    break
                
                elif user_input.lower() == 'video':
                    self.toggle_video()
                
                elif user_input.lower() == 'audio':
                    self.toggle_audio()
                
                elif user_input.lower() == 'upload':
                    filepath = input("Enter file path: ").strip()
                    self.upload_file(filepath)
                
                elif user_input.lower() == 'download':
                    file_id = input("Enter file ID: ").strip()
                    self.download_file(file_id)
                
                else:
                    # Send as chat message
                    self.send_message(user_input)
                
            except KeyboardInterrupt:
                print("\nInterrupted")
                break
            except Exception as e:
                print(f"Error: {e}")
        
        self.disconnect()

    def start_screen_share(self):
        """Start screen sharing"""
        try:
            if self.screen_share_enabled:
                print("Screen sharing already enabled")
                return
            
            print("Starting screen share...")
            
            # Initialize screen sender
            self.screen_sender = ScreenSender(self.server_ip, monitor_number=1)
            
            if not self.screen_sender.start():
                print("Failed to start screen share")
                return False
            
            self.screen_share_enabled = True
            print("Screen share started successfully!")
            return True
            
        except Exception as e:
            print(f"Error starting screen share: {e}")
            import traceback
            traceback.print_exc()
            return False

    def stop_screen_share(self):
        """Stop screen sharing"""
        try:
            if not self.screen_share_enabled:
                return
            
            print("Stopping screen share...")
            
            if self.screen_sender:
                self.screen_sender.stop()
            
            self.screen_share_enabled = False
            print("Screen share stopped")
            
        except Exception as e:
            print(f"Error stopping screen share: {e}")

    def toggle_screen_share(self):
        """Toggle screen sharing on/off"""
        if self.screen_share_enabled:
            self.stop_screen_share()
        else:
            self.start_screen_share()



if __name__ == '__main__':
    def signal_handler(sig, frame):
        print("\nShutdown signal received")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    print("=" * 60)
    print("LAN Multi-User Communication Client")
    print("=" * 60)
    
    server_ip = input("Enter server IP address: ").strip()
    if not server_ip:
        print("Server IP required")
        sys.exit(1)
    
    username = input("Enter your username: ").strip()
    if not username:
        print("Username required")
        sys.exit(1)
    
    client = LANCommClient(server_ip, username)
    
    if not client.connect():
        print("Failed to connect to server")
        sys.exit(1)
    
    try:
        client.run_interactive()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        client.disconnect()
