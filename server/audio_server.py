"""
Audio Mixing and Broadcasting Server
Handles UDP audio streaming and mixing from multiple clients
"""


import socket
import threading
import struct
import numpy as np
from collections import defaultdict
from .utils.logger import setup_logger
from .config import (
    SERVER_HOST, AUDIO_UDP_PORT, UDP_BUFFER_SIZE,
    AUDIO_SAMPLE_RATE, AUDIO_CHANNELS, AUDIO_CHUNK_SIZE
)



class AudioServer:
    """Manages audio streaming and mixing"""
    
    def __init__(self, connection_manager):
        self.logger = setup_logger('AudioServer')
        self.connection_manager = connection_manager
        self.udp_socket = None
        self.running = False
        
        # Store audio chunks from each client
        # {client_address: [audio_data]}
        self.audio_buffers = defaultdict(list)
        self.buffer_lock = threading.Lock()
        
        # Track client UDP addresses for broadcasting
        self.client_addresses = set()
        self.address_lock = threading.Lock()
        
    def start(self):
        """Start the audio server"""
        try:
            self.udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.udp_socket.bind((SERVER_HOST, AUDIO_UDP_PORT))
            self.running = True
            
            self.logger.info(f"Audio Server started on UDP port {AUDIO_UDP_PORT}")
            
            # Start receiving thread
            receive_thread = threading.Thread(target=self._receive_audio)
            receive_thread.daemon = True
            receive_thread.start()
            
            # Start mixing and broadcasting thread
            mix_thread = threading.Thread(target=self._mix_and_broadcast)
            mix_thread.daemon = True
            mix_thread.start()
            
        except Exception as e:
            self.logger.error(f"Failed to start audio server: {e}")
            raise
    
    def _receive_audio(self):
        """Receive audio from clients and broadcast to others"""
        self.logger.info("Audio receive thread started")
        
        while self.running:
            try:
                # Receive audio packet
                data, sender_address = self.udp_socket.recvfrom(8192)
                
                # Broadcast to all other clients
                broadcast_count = 0
                with self.connection_manager.clients_lock:
                    for client_socket, client_info in self.connection_manager.clients.items():
                        client_address = client_info.address
                        
                        # Don't send back to sender
                        if client_address[0] != sender_address[0]:
                            try:
                                # Send to client's IP on audio UDP port
                                self.udp_socket.sendto(data, (client_address[0], AUDIO_UDP_PORT))
                                broadcast_count += 1
                            except Exception as e:
                                self.logger.error(f"Error sending audio to {client_address}: {e}")
                
                if broadcast_count > 0:
                    self.logger.debug(f"[AUDIO] Broadcasted to {broadcast_count} clients")
                    
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error receiving audio: {e}")
    
    def _mix_and_broadcast(self):
        """Mix audio from all clients and broadcast"""
        import time
        
        # Mix audio at regular intervals (e.g., 20ms for 50 fps)
        mix_interval = 0.02  # 20ms
        
        while self.running:
            try:
                time.sleep(mix_interval)
                
                # Get latest audio chunks from all clients
                with self.buffer_lock:
                    if not self.audio_buffers:
                        continue
                    
                    # Collect audio data from all clients
                    audio_chunks = []
                    for client_address, chunks in self.audio_buffers.items():
                        if chunks:
                            # Get most recent chunk
                            latest_chunk = chunks[-1]['data']
                            audio_chunks.append(latest_chunk)
                
                # Mix audio if we have data
                if len(audio_chunks) > 1:
                    mixed_audio = self._mix_audio_chunks(audio_chunks)
                    self._broadcast_mixed_audio(mixed_audio)
                elif len(audio_chunks) == 1:
                    # Single client - just broadcast their audio
                    self._broadcast_mixed_audio(audio_chunks[0])
                
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error in mix and broadcast: {e}")
    
    def _mix_audio_chunks(self, audio_chunks):
        """
        Mix multiple audio chunks into single output
        
        Args:
            audio_chunks: List of audio data bytes
        
        Returns:
            bytes: Mixed audio data
        """
        try:
            # Convert bytes to numpy arrays
            arrays = []
            for chunk in audio_chunks:
                arr = np.frombuffer(chunk, dtype=np.int16)
                arrays.append(arr)
            
            # Ensure all arrays have same length (pad if necessary)
            max_length = max(len(arr) for arr in arrays)
            padded_arrays = []
            for arr in arrays:
                if len(arr) < max_length:
                    padded = np.pad(arr, (0, max_length - len(arr)), 'constant')
                    padded_arrays.append(padded)
                else:
                    padded_arrays.append(arr)
            
            # Stack arrays and compute mean
            stacked = np.stack(padded_arrays)
            mixed = np.mean(stacked, axis=0)
            
            # Normalize to prevent clipping
            max_val = np.max(np.abs(mixed))
            if max_val > 32767:  # int16 max value
                mixed = mixed * (32767 / max_val)
            
            # Convert back to int16
            mixed_int16 = mixed.astype(np.int16)
            
            return mixed_int16.tobytes()
            
        except Exception as e:
            self.logger.error(f"Error mixing audio: {e}")
            # Return first chunk as fallback
            return audio_chunks[0] if audio_chunks else b''
    
    def _broadcast_mixed_audio(self, audio_data):
        """
        Broadcast mixed audio to all clients
        
        Args:
            audio_data: Mixed audio bytes
        """
        try:
            import time
            timestamp = int(time.time() * 1000)  # milliseconds
            
            # Create packet with header
            header = struct.pack('!QI', timestamp, len(audio_data))
            packet = header + audio_data
            
            # Broadcast to all registered clients
            with self.address_lock:
                for client_address in self.client_addresses:
                    try:
                        self.udp_socket.sendto(packet, client_address)
                    except Exception as e:
                        self.logger.error(f"Error sending to {client_address}: {e}")
            
        except Exception as e:
            self.logger.error(f"Error broadcasting audio: {e}")
    
    def register_client(self, client_address):
        """
        Register client for audio broadcasting
        
        Args:
            client_address: Client's UDP address (ip, port)
        """
        with self.address_lock:
            self.client_addresses.add(client_address)
            self.logger.info(f"Audio client registered: {client_address}")
    
    def unregister_client(self, client_address):
        """
        Unregister client from audio broadcasting
        
        Args:
            client_address: Client's UDP address
        """
        with self.address_lock:
            self.client_addresses.discard(client_address)
        
        with self.buffer_lock:
            if client_address in self.audio_buffers:
                del self.audio_buffers[client_address]
        
        self.logger.info(f"Audio client unregistered: {client_address}")
    
    def stop(self):
        """Stop the audio server"""
        self.logger.info("Stopping audio server")
        self.running = False
        
        if self.udp_socket:
            self.udp_socket.close()
        
        with self.buffer_lock:
            self.audio_buffers.clear()
        
        with self.address_lock:
            self.client_addresses.clear()
