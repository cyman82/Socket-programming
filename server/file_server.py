"""
File Transfer Server
Handles file sharing between clients
"""

import socket
import threading
import os
import struct
from datetime import datetime
from .utils.logger import setup_logger
from .utils.protocol import MessageType, encode_message, decode_message
from .config import (
    SERVER_HOST, FILE_PORT, FILE_BUFFER_SIZE,
    MAX_FILE_SIZE, UPLOAD_DIRECTORY
)


class FileServer:
    """Manages file transfers between clients"""
    
    def __init__(self, connection_manager):
        self.logger = setup_logger('FileServer')
        self.connection_manager = connection_manager
        self.tcp_socket = None
        self.running = False
        
        # Store file metadata
        # {file_id: {filename, size, sender, timestamp, path}}
        self.available_files = {}
        self.files_lock = threading.Lock()
        
        # Create upload directory
        if not os.path.exists(UPLOAD_DIRECTORY):
            os.makedirs(UPLOAD_DIRECTORY)
    
    def start(self):
        """Start the file server"""
        try:
            self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.tcp_socket.bind((SERVER_HOST, FILE_PORT))
            self.tcp_socket.listen(10)
            self.running = True
            
            self.logger.info(f"File Server started on TCP port {FILE_PORT}")
            
            # Start accepting connections
            accept_thread = threading.Thread(target=self._accept_connections)
            accept_thread.daemon = True
            accept_thread.start()
            
        except Exception as e:
            self.logger.error(f"Failed to start file server: {e}")
            raise
    
    def _accept_connections(self):
        """Accept file transfer connections"""
        while self.running:
            try:
                client_socket, address = self.tcp_socket.accept()
                self.logger.info(f"File transfer connection from {address}")
                
                # Handle in separate thread
                transfer_thread = threading.Thread(
                    target=self._handle_file_transfer,
                    args=(client_socket, address)
                )
                transfer_thread.daemon = True
                transfer_thread.start()
                
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error accepting file connection: {e}")
    
    def _handle_file_transfer(self, client_socket, address):
        """
        Handle file upload or download
        
        Args:
            client_socket: Client socket
            address: Client address
        """
        try:
            # Receive header to determine operation type
            header_data = client_socket.recv(4096)
            if not header_data:
                self.logger.warning(f"No data received from {address}")
                client_socket.close()
                return
                
            msg_type, msg_data = decode_message(header_data)
            
            if msg_type == MessageType.FILE_OFFER:
                # Client wants to upload file
                self._receive_file(client_socket, msg_data)
            
            elif msg_type == MessageType.FILE_REQUEST:
                # Client wants to download file
                self._send_file(client_socket, msg_data)
            
            else:
                self.logger.warning(f"Unknown message type: {msg_type}")
            
        except Exception as e:
            self.logger.error(f"Error handling file transfer: {e}")
            import traceback
            traceback.print_exc()
        finally:
            try:
                client_socket.close()
            except:
                pass
    
    def _receive_file(self, client_socket, file_metadata):
        """
        Receive file from client
        
        Args:
            client_socket: Client socket
            file_metadata: File information dictionary
        """
        try:
            filename = file_metadata.get('filename', 'unknown_file')
            filesize = file_metadata.get('filesize', 0)
            sender = file_metadata.get('sender', 'Unknown')
            
            self.logger.info(f"Receiving file: {filename} ({filesize} bytes) from {sender}")
            
            # Check file size limit
            if filesize > MAX_FILE_SIZE:
                self.logger.warning(f"File {filename} exceeds size limit")
                response = encode_message(MessageType.FILE_ERROR, 
                                         {'error': 'File too large'})
                client_socket.send(response)
                return
            
            # Generate unique filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safe_filename = f"{timestamp}_{filename}"
            filepath = os.path.join(UPLOAD_DIRECTORY, safe_filename)
            
            # Send acknowledgment
            response = encode_message(MessageType.FILE_OFFER, {'status': 'ready'})
            client_socket.send(response)
            
            self.logger.info(f"Sent ready signal, waiting for file data...")
            
            # Receive file data
            received_bytes = 0
            with open(filepath, 'wb') as f:
                while received_bytes < filesize:
                    chunk = client_socket.recv(min(FILE_BUFFER_SIZE, filesize - received_bytes))
                    if not chunk:
                        self.logger.warning("Connection closed before file transfer completed")
                        break
                    f.write(chunk)
                    received_bytes += len(chunk)
                    
                    # Log progress every 20%
                    if filesize > 0 and received_bytes % max(1, filesize // 5) < FILE_BUFFER_SIZE:
                        progress = (received_bytes / filesize) * 100
                        self.logger.info(f"Progress: {progress:.1f}%")
            
            if received_bytes == filesize:
                # Store file metadata
                file_id = self._generate_file_id()
                with self.files_lock:
                    self.available_files[file_id] = {
                        'file_id': file_id,
                        'filename': filename,
                        'filesize': filesize,
                        'sender': sender,
                        'timestamp': datetime.now().isoformat(),
                        'path': filepath
                    }
                
                # Send success
                response = encode_message(MessageType.FILE_COMPLETE, 
                                         {'file_id': file_id, 'status': 'success'})
                client_socket.send(response)
                
                self.logger.info(f"File received successfully: {filename} ({filesize} bytes) - File ID: {file_id}")
                
                # Notify all clients about new file
                self._notify_file_available(file_id)
            else:
                self.logger.error(f"File transfer incomplete: {received_bytes}/{filesize}")
                # Send error response
                try:
                    response = encode_message(MessageType.FILE_ERROR, 
                                             {'error': 'Transfer incomplete'})
                    client_socket.send(response)
                except:
                    pass
                    
        except Exception as e:
            self.logger.error(f"Error receiving file: {e}")
            import traceback
            traceback.print_exc()
            try:
                response = encode_message(MessageType.FILE_ERROR, 
                                         {'error': str(e)})
                client_socket.send(response)
            except:
                pass
    
    def _send_file(self, client_socket, request_data):
        """
        Send file to client
        
        Args:
            client_socket: Client socket
            request_data: Request information
        """
        try:
            file_id = request_data.get('file_id')
            
            if not file_id:
                self.logger.warning("File request missing file_id")
                response = encode_message(MessageType.FILE_ERROR, 
                                         {'error': 'Missing file_id'})
                client_socket.send(response)
                return
            
            with self.files_lock:
                if file_id not in self.available_files:
                    self.logger.warning(f"File not found: {file_id}")
                    response = encode_message(MessageType.FILE_ERROR, 
                                             {'error': 'File not found'})
                    client_socket.send(response)
                    return
                
                file_info = self.available_files[file_id].copy()
            
            filepath = file_info.get('path')
            filesize = file_info.get('filesize')
            filename = file_info.get('filename')
            
            if not os.path.exists(filepath):
                self.logger.error(f"File missing from disk: {filepath}")
                response = encode_message(MessageType.FILE_ERROR, 
                                         {'error': 'File not found on server'})
                client_socket.send(response)
                return
            
            self.logger.info(f"Sending file: {filename} ({filesize} bytes)")
            
            # Send file metadata
            response = encode_message(MessageType.FILE_OFFER, file_info)
            client_socket.send(response)
            
            # Wait for client ready signal
            ready_data = client_socket.recv(4096)
            if not ready_data:
                self.logger.warning("Client disconnected before receiving file")
                return
            
            # Send file data
            sent_bytes = 0
            with open(filepath, 'rb') as f:
                while sent_bytes < filesize:
                    chunk = f.read(FILE_BUFFER_SIZE)
                    if not chunk:
                        break
                    client_socket.send(chunk)
                    sent_bytes += len(chunk)
                    
                    # Log progress every 20%
                    if filesize > 0 and sent_bytes % max(1, filesize // 5) < FILE_BUFFER_SIZE:
                        progress = (sent_bytes / filesize) * 100
                        self.logger.info(f"Progress: {progress:.1f}%")
            
            self.logger.info(f"File sent successfully: {filename} ({sent_bytes} bytes)")
            
        except Exception as e:
            self.logger.error(f"Error sending file: {e}")
            import traceback
            traceback.print_exc()
    
    def _generate_file_id(self):
        """Generate unique file ID"""
        import uuid
        return str(uuid.uuid4())
    
    def _notify_file_available(self, file_id):
        """
        Notify all clients about available file
        
        Args:
            file_id: ID of available file
        """
        try:
            with self.files_lock:
                if file_id not in self.available_files:
                    return
                    
                file_info = self.available_files[file_id].copy()
                # Remove local path before sending
                file_info.pop('path', None)
            
            message = encode_message(MessageType.FILE_OFFER, file_info)
            self.connection_manager.broadcast(message)
            
            self.logger.info(f"Notified clients about new file: {file_info.get('filename')}")
            
        except Exception as e:
            self.logger.error(f"Error notifying file available: {e}")
    
    def get_available_files(self):
        """Get list of available files"""
        with self.files_lock:
            return [
                {k: v for k, v in file_info.items() if k != 'path'}
                for file_info in self.available_files.values()
            ]
    
    def stop(self):
        """Stop the file server"""
        self.logger.info("Stopping file server")
        self.running = False
        
        if self.tcp_socket:
            try:
                self.tcp_socket.close()
            except:
                pass
