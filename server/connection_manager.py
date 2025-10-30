"""
Client Connection Manager
Handles TCP connections and client tracking
"""


import socket
import threading
from datetime import datetime
from .utils.logger import setup_logger
from .utils.protocol import MessageType, encode_message, decode_message
from .config import (
    SERVER_HOST, TCP_PORT, TCP_BUFFER_SIZE, 
    MAX_CLIENTS, HEARTBEAT_INTERVAL
)



class ClientConnection:
    """Represents a connected client"""
    
    def __init__(self, socket, address, username):
        self.socket = socket
        self.address = address
        self.username = username
        self.connected_at = datetime.now()
        self.last_heartbeat = datetime.now()
        self.is_active = True



class ConnectionManager:
    """Manages all client connections"""
    
    def __init__(self):
        self.logger = setup_logger('ConnectionManager')
        self.clients = {}  # {socket: ClientConnection}
        self.clients_lock = threading.Lock()
        self.server_socket = None
        self.running = False
        
    def start(self):
        """Start the connection manager"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((SERVER_HOST, TCP_PORT))
            self.server_socket.listen(MAX_CLIENTS)
            self.running = True
            
            self.logger.info(f"Connection Manager started on {SERVER_HOST}:{TCP_PORT}")
            
            # Start accepting connections
            accept_thread = threading.Thread(target=self._accept_connections)
            accept_thread.daemon = True
            accept_thread.start()
            
            # Start heartbeat monitor
            heartbeat_thread = threading.Thread(target=self._monitor_heartbeats)
            heartbeat_thread.daemon = True
            heartbeat_thread.start()
            
        except Exception as e:
            self.logger.error(f"Failed to start connection manager: {e}")
            raise
    
    def _accept_connections(self):
        """Accept incoming client connections"""
        while self.running:
            try:
                client_socket, address = self.server_socket.accept()
                self.logger.info(f"New connection from {address}")
                
                # Handle connection in separate thread
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()
                
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error accepting connection: {e}")
    
    def _handle_client(self, client_socket, address):
        """Handle individual client connection"""
        username = None
        
        try:
            # Receive initial connection message
            data = client_socket.recv(TCP_BUFFER_SIZE)
            msg_type, msg_data = decode_message(data)
            
            if msg_type == MessageType.CONNECT:
                username = msg_data.get('username', f"User_{address[1]}")
                
                # Check if max clients reached
                with self.clients_lock:
                    if len(self.clients) >= MAX_CLIENTS:
                        self.logger.warning(f"Max clients reached, rejecting {username}")
                        response = encode_message(MessageType.DISCONNECT, 
                                                 {'reason': 'Server full'})
                        client_socket.send(response)
                        client_socket.close()
                        return
                    
                    # Add client
                    client_conn = ClientConnection(client_socket, address, username)
                    self.clients[client_socket] = client_conn
                
                # Send success response
                response = encode_message(MessageType.CONNECT, 
                                         {'status': 'success', 'message': 'Connected'})
                client_socket.send(response)
                
                self.logger.info(f"Client {username} connected from {address}")
                
                # Notify other clients
                self.broadcast_user_list()
                
                # Keep connection alive and handle messages
                self._client_message_loop(client_socket)
                
        except Exception as e:
            self.logger.error(f"Error handling client {address}: {e}")
        finally:
            self._remove_client(client_socket, username)
    
    def _client_message_loop(self, client_socket):
        """Handle messages from client"""
        client_username = "Unknown"
        
        while self.running:
            try:
                data = client_socket.recv(TCP_BUFFER_SIZE)
                if not data:
                    break
                
                # Decode message
                msg_type, msg_data = decode_message(data)
                
                # Get client info
                with self.clients_lock:
                    if client_socket in self.clients:
                        client_username = self.clients[client_socket].username
                
                # Handle different message types
                if msg_type == MessageType.HEARTBEAT:
                    # Update heartbeat timestamp
                    with self.clients_lock:
                        if client_socket in self.clients:
                            self.clients[client_socket].last_heartbeat = datetime.now()
                
                elif msg_type == MessageType.CHAT_MESSAGE or msg_type == MessageType.CHAT_BROADCAST:
                    # Chat message received
                    message = msg_data.get('message', '')
                    self.logger.info(f"[CHAT] From {client_username}: {message}")
                    
                    # Add username if not present
                    if 'username' not in msg_data:
                        msg_data['username'] = client_username
                    
                    # Re-encode as CHAT_BROADCAST
                    broadcast_data = encode_message(MessageType.CHAT_BROADCAST, msg_data)
                    
                    # Broadcast to ALL other clients (exclude sender)
                    sent = self.broadcast(broadcast_data, exclude_socket=client_socket)
                    self.logger.info(f"[CHAT] Broadcasted to {sent} clients")
                
                elif msg_type == MessageType.DISCONNECT:
                    self.logger.info(f"Client {client_username} requested disconnect")
                    break
                
                else:
                    self.logger.debug(f"Unhandled message type from {client_username}: {msg_type}")
                    
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error in message loop for {client_username}: {e}")
                    import traceback
                    traceback.print_exc()
                break
    
    def _remove_client(self, client_socket, username):
        """Remove client from active connections"""
        try:
            with self.clients_lock:
                if client_socket in self.clients:
                    del self.clients[client_socket]
            
            client_socket.close()
            self.logger.info(f"Client {username} disconnected")
            
            # Notify remaining clients
            self.broadcast_user_list()
            
        except Exception as e:
            self.logger.error(f"Error removing client: {e}")
    
    def _monitor_heartbeats(self):
        """Monitor client heartbeats and remove inactive clients"""
        while self.running:
            try:
                threading.Event().wait(HEARTBEAT_INTERVAL)
                
                current_time = datetime.now()
                inactive_clients = []
                
                with self.clients_lock:
                    for sock, client in self.clients.items():
                        time_since_heartbeat = (current_time - client.last_heartbeat).seconds
                        if time_since_heartbeat > HEARTBEAT_INTERVAL * 2:
                            inactive_clients.append((sock, client.username))
                
                # Remove inactive clients
                for sock, username in inactive_clients:
                    self.logger.warning(f"Client {username} timed out")
                    self._remove_client(sock, username)
                    
            except Exception as e:
                self.logger.error(f"Error in heartbeat monitor: {e}")
    
    def broadcast_user_list(self):
        """
        Broadcast current user list to all clients
        Sends updated list of online users to everyone
        """
        try:
            # Get list of all connected usernames from ClientConnection objects
            with self.clients_lock:
                usernames = [client.username for client in self.clients.values()]
            
            self.logger.info(f"Broadcasting user list: {usernames}")
            
            # Create message with user list
            message = encode_message(MessageType.USER_LIST, {
                'users': usernames,
                'count': len(usernames)
            })
            
            # Send to all connected clients
            self.broadcast(message)
            
            self.logger.info(f"User list broadcast complete: {len(usernames)} users")
            
        except Exception as e:
            self.logger.error(f"Error broadcasting user list: {e}")
            import traceback
            traceback.print_exc()
    
    def broadcast(self, data, exclude_socket=None):
        """
        Broadcast data to all connected clients via TCP
        
        Args:
            data: Data bytes to broadcast
            exclude_socket: Socket to exclude (usually the sender)
            
        Returns:
            int: Number of clients successfully sent to
        """
        sent_count = 0
        failed_count = 0
        
        with self.clients_lock:
            for client_socket, client_info in list(self.clients.items()):
                # Skip the excluded socket (sender)
                if client_socket == exclude_socket:
                    continue
                
                try:
                    client_socket.send(data)
                    sent_count += 1
                    self.logger.debug(f"Sent to {client_info.username}")
                except Exception as e:
                    failed_count += 1
                    self.logger.error(f"Failed to send to {client_info.username}: {e}")
        
        if sent_count > 0 or failed_count > 0:
            self.logger.debug(f"Broadcast: {sent_count} sent, {failed_count} failed")
        
        return sent_count
    
    def get_client_sockets(self):
        """Get list of all client sockets"""
        with self.clients_lock:
            return list(self.clients.keys())
    
    def get_client_count(self):
        """Get number of connected clients"""
        with self.clients_lock:
            return len(self.clients)
    
    def stop(self):
        """Stop the connection manager"""
        self.logger.info("Stopping connection manager")
        self.running = False
        
        with self.clients_lock:
            for client_socket in list(self.clients.keys()):
                try:
                    client_socket.close()
                except:
                    pass
            self.clients.clear()
        
        if self.server_socket:
            self.server_socket.close()
