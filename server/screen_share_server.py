"""
Screen Sharing Server
Handles screen/presentation sharing relay
"""

import socket
import threading
import struct
from collections import defaultdict
from .utils.logger import setup_logger
from .utils.protocol import MessageType, encode_message, decode_message, parse_packet_header
from .config import SERVER_HOST, SCREEN_SHARE_PORT, UDP_BUFFER_SIZE, MAX_VIDEO_PACKET_SIZE


class ScreenShareServer:
    """Manages screen sharing between presenter and viewers"""
    
    def __init__(self, connection_manager, session_manager):
        self.logger = setup_logger('ScreenShareServer')
        self.connection_manager = connection_manager
        self.session_manager = session_manager
        self.tcp_socket = None
        self.running = False
        
        # Store screen frame packets
        # {frame_id: {packet_id: packet_data}}
        self.frame_buffers = defaultdict(dict)
        self.frame_lock = threading.Lock()
        self.frame_metadata = {}
        
        # Current presenter info
        self.presenter_socket = None
        self.presenter_lock = threading.Lock()
        
    def start(self):
        """Start the screen share server"""
        try:
            self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.tcp_socket.bind((SERVER_HOST, SCREEN_SHARE_PORT))
            self.tcp_socket.listen(10)
            self.running = True
            
            self.logger.info(f"Screen Share Server started on TCP port {SCREEN_SHARE_PORT}")
            
            # Start accepting connections
            accept_thread = threading.Thread(target=self._accept_connections)
            accept_thread.daemon = True
            accept_thread.start()
            
        except Exception as e:
            self.logger.error(f"Failed to start screen share server: {e}")
            raise
    
    def _accept_connections(self):
        """Accept screen share connections"""
        while self.running:
            try:
                client_socket, address = self.tcp_socket.accept()
                self.logger.info(f"Screen share connection from {address}")
                
                # Handle in separate thread
                share_thread = threading.Thread(
                    target=self._handle_screen_share,
                    args=(client_socket, address)
                )
                share_thread.daemon = True
                share_thread.start()
                
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error accepting screen share connection: {e}")
    
    def _handle_screen_share(self, client_socket, address):
        """
        Handle screen share stream from presenter
        
        Args:
            client_socket: Client socket
            address: Client address
        """
        try:
            # Receive initial message to determine role
            header_data = client_socket.recv(4096)
            msg_type, msg_data = decode_message(header_data)
            
            if msg_type == MessageType.SCREEN_START:
                username = msg_data.get('username')
                
                # Verify user is allowed to present
                if not self._can_present(username):
                    response = encode_message(MessageType.SCREEN_STOP, 
                                             {'error': 'Another user is presenting'})
                    client_socket.send(response)
                    client_socket.close()
                    return
                
                # Set as presenter
                with self.presenter_lock:
                    self.presenter_socket = client_socket
                
                self.session_manager.set_presenter(username)
                self.logger.info(f"{username} started screen sharing")
                
                # Notify all clients that presentation started
                self._notify_presentation_start(username)
                
                # Receive and relay screen frames
                self._receive_screen_frames(client_socket, username)
                
        except Exception as e:
            self.logger.error(f"Error handling screen share: {e}")
        finally:
            self._cleanup_presenter(client_socket)
    
    def _can_present(self, username):
        """
        Check if user can start presenting
        
        Args:
            username: Username requesting to present
        
        Returns:
            bool: True if allowed to present
        """
        current_presenter = self.session_manager.get_presenter()
        return current_presenter is None or current_presenter == username
    
    def _receive_screen_frames(self, presenter_socket, username):
        """
        Receive screen frames from presenter and broadcast
        
        Args:
            presenter_socket: Presenter's socket
            username: Presenter's username
        """
        frame_id = 0
        
        while self.running:
            try:
                # Receive frame header: [frame_size (4 bytes)]
                size_data = self._recv_exact(presenter_socket, 4)
                if not size_data:
                    break
                
                frame_size = struct.unpack('!I', size_data)[0]
                
                # Receive frame data
                frame_data = self._recv_exact(presenter_socket, frame_size)
                if not frame_data:
                    break
                
                # Broadcast frame to all viewers
                self._broadcast_screen_frame(frame_data, frame_id, username)
                frame_id += 1
                
            except Exception as e:
                self.logger.error(f"Error receiving screen frame: {e}")
                break
    
    def _recv_exact(self, sock, num_bytes):
        """
        Receive exact number of bytes from socket
        
        Args:
            sock: Socket to receive from
            num_bytes: Exact number of bytes to receive
        
        Returns:
            bytes: Received data or None if connection closed
        """
        data = b''
        while len(data) < num_bytes:
            chunk = sock.recv(num_bytes - len(data))
            if not chunk:
                return None
            data += chunk
        return data
    
    def _broadcast_screen_frame(self, frame_data, frame_id, presenter):
        """
        Broadcast screen frame to all viewers
        
        Args:
            frame_data: Screen frame data
            frame_id: Frame identifier
            presenter: Presenter's username
        """
        try:
            # Create message with frame
            message_data = {
                'presenter': presenter,
                'frame_id': frame_id,
                'frame_size': len(frame_data)
            }
            
            # Send header through main connection manager
            header = encode_message(MessageType.SCREEN_FRAME, message_data)
            
            # For TCP broadcast, send header + data to each client
            client_sockets = self.connection_manager.get_client_sockets()
            
            for client_socket in client_sockets:
                if client_socket != self.presenter_socket:
                    try:
                        # Send header
                        client_socket.send(header)
                        # Send frame size
                        client_socket.send(struct.pack('!I', len(frame_data)))
                        # Send frame data
                        client_socket.send(frame_data)
                    except Exception as e:
                        self.logger.error(f"Error sending frame to client: {e}")
            
        except Exception as e:
            self.logger.error(f"Error broadcasting screen frame: {e}")
    
    def _notify_presentation_start(self, presenter):
        """
        Notify all clients that presentation started
        
        Args:
            presenter: Username of presenter
        """
        try:
            message = encode_message(MessageType.SCREEN_START, 
                                    {'presenter': presenter, 'status': 'started'})
            self.connection_manager.broadcast(message)
            
        except Exception as e:
            self.logger.error(f"Error notifying presentation start: {e}")
    
    def _notify_presentation_stop(self, presenter):
        """
        Notify all clients that presentation stopped
        
        Args:
            presenter: Username of presenter
        """
        try:
            message = encode_message(MessageType.SCREEN_STOP, 
                                    {'presenter': presenter, 'status': 'stopped'})
            self.connection_manager.broadcast(message)
            
        except Exception as e:
            self.logger.error(f"Error notifying presentation stop: {e}")
    
    def _cleanup_presenter(self, presenter_socket):
        """
        Clean up after presenter disconnects
        
        Args:
            presenter_socket: Presenter's socket
        """
        with self.presenter_lock:
            if self.presenter_socket == presenter_socket:
                presenter = self.session_manager.get_presenter()
                if presenter:
                    self.logger.info(f"{presenter} stopped screen sharing")
                    self._notify_presentation_stop(presenter)
                    self.session_manager.clear_presenter()
                
                self.presenter_socket = None
        
        try:
            presenter_socket.close()
        except:
            pass
    
    def stop_presentation(self, username):
        """
        Stop presentation for specific user
        
        Args:
            username: Username of presenter to stop
        """
        current_presenter = self.session_manager.get_presenter()
        if current_presenter == username:
            with self.presenter_lock:
                if self.presenter_socket:
                    try:
                        message = encode_message(MessageType.SCREEN_STOP, 
                                               {'reason': 'Stopped by server'})
                        self.presenter_socket.send(message)
                        self.presenter_socket.close()
                    except:
                        pass
                    self.presenter_socket = None
            
            self.session_manager.clear_presenter()
            self._notify_presentation_stop(username)
            self.logger.info(f"Stopped presentation for {username}")
    
    def stop(self):
        """Stop the screen share server"""
        self.logger.info("Stopping screen share server")
        self.running = False
        
        # Close presenter connection
        with self.presenter_lock:
            if self.presenter_socket:
                try:
                    self.presenter_socket.close()
                except:
                    pass
                self.presenter_socket = None
        
        if self.tcp_socket:
            self.tcp_socket.close()
