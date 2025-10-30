"""
File Transfer Client
Handles file upload and download
"""

import socket
import os
import struct
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from server.utils.protocol import MessageType, encode_message, decode_message
from server.config import FILE_PORT, FILE_BUFFER_SIZE


class FileTransfer:
    """Manages file transfers with server"""
    
    def __init__(self, server_ip, username):
        """
        Initialize file transfer client
        
        Args:
            server_ip: Server IP address
            username: Current username
        """
        self.server_ip = server_ip
        self.username = username
        
        # Callback for file availability notifications
        self.file_available_callback = None
        
        # Progress callback: callback(filename, sent_bytes, total_bytes)
        self.progress_callback = None
    
    def upload_file(self, filepath):
        """
        Upload file to server
        
        Args:
            filepath: Path to file to upload
        
        Returns:
            bool: True if uploaded successfully
        """
        try:
            if not os.path.exists(filepath):
                print(f"File not found: {filepath}")
                return False
            
            filename = os.path.basename(filepath)
            filesize = os.path.getsize(filepath)
            
            print(f"Uploading {filename} ({filesize} bytes)...")
            
            # Create connection for file transfer
            file_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            file_socket.connect((self.server_ip, FILE_PORT))
            
            # Send file offer message
            file_metadata = {
                'filename': filename,
                'filesize': filesize,
                'sender': self.username
            }
            
            offer_msg = encode_message(MessageType.FILE_OFFER, file_metadata)
            file_socket.send(offer_msg)
            
            # Wait for server acknowledgment
            response_data = file_socket.recv(4096)
            msg_type, msg_data = decode_message(response_data)
            
            if msg_type != MessageType.FILE_OFFER or msg_data.get('status') != 'ready':
                print(f"Server not ready to receive file")
                file_socket.close()
                return False
            
            # Send file data
            sent_bytes = 0
            with open(filepath, 'rb') as f:
                while sent_bytes < filesize:
                    chunk = f.read(FILE_BUFFER_SIZE)
                    if not chunk:
                        break
                    
                    file_socket.send(chunk)
                    sent_bytes += len(chunk)
                    
                    # Call progress callback
                    if self.progress_callback:
                        self.progress_callback(filename, sent_bytes, filesize)
                    
                    # Print progress
                    progress = (sent_bytes / filesize) * 100
                    print(f"\rProgress: {progress:.1f}%", end='')
            
            print()  # New line after progress
            
            # Wait for completion confirmation
            response_data = file_socket.recv(4096)
            msg_type, msg_data = decode_message(response_data)
            
            if msg_type == MessageType.FILE_COMPLETE:
                file_id = msg_data.get('file_id')
                print(f"File uploaded successfully! File ID: {file_id}")
                file_socket.close()
                return True
            else:
                print("File upload failed")
                file_socket.close()
                return False
            
        except Exception as e:
            print(f"Error uploading file: {e}")
            return False
    
    def download_file(self, file_id, save_directory='./downloads'):
        """
        Download file from server
        
        Args:
            file_id: ID of file to download
            save_directory: Directory to save file
        
        Returns:
            bool: True if downloaded successfully
        """
        try:
            # Create save directory if it doesn't exist
            if not os.path.exists(save_directory):
                os.makedirs(save_directory)
            
            print(f"Requesting file {file_id}...")
            
            # Create connection for file transfer
            file_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            file_socket.connect((self.server_ip, FILE_PORT))
            
            # Send file request
            request_data = {
                'file_id': file_id,
                'username': self.username
            }
            
            request_msg = encode_message(MessageType.FILE_REQUEST, request_data)
            file_socket.send(request_msg)
            
            # Receive file metadata
            metadata = file_socket.recv(4096)
            msg_type, file_info = decode_message(metadata)
            
            if msg_type == MessageType.FILE_ERROR:
                print(f"Error: {file_info.get('error')}")
                file_socket.close()
                return False
            
            filename = file_info['filename']
            filesize = file_info['filesize']
            
            print(f"Downloading {filename} ({filesize} bytes)...")
            
            # Send ready signal
            ready_msg = encode_message(MessageType.FILE_REQUEST, {'status': 'ready'})
            file_socket.send(ready_msg)
            
            # Receive file data
            filepath = os.path.join(save_directory, filename)
            received_bytes = 0
            
            with open(filepath, 'wb') as f:
                while received_bytes < filesize:
                    chunk = file_socket.recv(
                        min(FILE_BUFFER_SIZE, filesize - received_bytes)
                    )
                    if not chunk:
                        break
                    
                    f.write(chunk)
                    received_bytes += len(chunk)
                    
                    # Call progress callback
                    if self.progress_callback:
                        self.progress_callback(filename, received_bytes, filesize)
                    
                    # Print progress
                    progress = (received_bytes / filesize) * 100
                    print(f"\rProgress: {progress:.1f}%", end='')
            
            print()  # New line after progress
            
            file_socket.close()
            
            if received_bytes == filesize:
                print(f"File downloaded successfully: {filepath}")
                return True
            else:
                print(f"Download incomplete: {received_bytes}/{filesize} bytes")
                return False
            
        except Exception as e:
            print(f"Error downloading file: {e}")
            return False
    
    def set_file_available_callback(self, callback):
        """
        Set callback for file availability notifications
        
        Args:
            callback: Function(file_info)
        """
        self.file_available_callback = callback
    
    def set_progress_callback(self, callback):
        """
        Set callback for transfer progress
        
        Args:
            callback: Function(filename, current_bytes, total_bytes)
        """
        self.progress_callback = callback
    
    def get_available_files(self):
        """
        Get list of available files from server
        This would require additional server-side implementation
        """
        # Placeholder for future implementation
        pass
