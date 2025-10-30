"""
Audio Sender
Captures microphone audio and sends to server via UDP
"""

import pyaudio
import struct
import threading
import time
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from server.config import (
    AUDIO_UDP_PORT, 
    AUDIO_SAMPLE_RATE, 
    AUDIO_CHANNELS,
    AUDIO_CHUNK_SIZE
)

try:
    from .udp_client import UDPClient
except ImportError:
    from client.network.udp_client import UDPClient


class AudioSender:
    """Captures and sends audio to server"""
    
    def __init__(self, server_ip):
        """
        Initialize audio sender
        
        Args:
            server_ip: Server IP address
        """
        self.server_ip = server_ip
        self.udp_client = UDPClient(server_ip, AUDIO_UDP_PORT)  # FIXED: Added AUDIO_UDP_PORT
        
        self.audio = None
        self.stream = None
        self.running = False
        self.sending = False
        
        self.send_thread = None
        
    def start(self):
        """Start audio capture and sending"""
        try:
            # Initialize UDP client
            if not self.udp_client.start():
                return False
            
            # Initialize PyAudio
            self.audio = pyaudio.PyAudio()
            
            # Open microphone stream
            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=AUDIO_CHANNELS,
                rate=AUDIO_SAMPLE_RATE,
                input=True,
                frames_per_buffer=AUDIO_CHUNK_SIZE
            )
            
            self.running = True
            self.sending = True
            
            # Start sending thread
            self.send_thread = threading.Thread(target=self._send_audio)
            self.send_thread.daemon = True
            self.send_thread.start()
            
            print("Audio sender started")
            return True
            
        except Exception as e:
            print(f"Error starting audio sender: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _send_audio(self):
        """Capture and send audio chunks"""
        while self.running and self.sending:
            try:
                # Read audio chunk from microphone
                audio_data = self.stream.read(AUDIO_CHUNK_SIZE, exception_on_overflow=False)
                
                # Create packet with header
                # Header: [timestamp (8 bytes)][chunk_size (4 bytes)]
                timestamp = int(time.time() * 1000)  # milliseconds
                header = struct.pack('!QI', timestamp, len(audio_data))
                
                packet = header + audio_data
                
                # Send packet
                self.udp_client.send_data(packet)
                
            except Exception as e:
                if self.running:
                    print(f"Error in audio send loop: {e}")
                time.sleep(0.01)
    
    def pause(self):
        """Pause audio sending (mute)"""
        self.sending = False
        print("Audio muted")
    
    def resume(self):
        """Resume audio sending (unmute)"""
        if self.running and not self.sending:
            self.sending = True
            
            # Restart send thread if needed
            if not self.send_thread.is_alive():
                self.send_thread = threading.Thread(target=self._send_audio)
                self.send_thread.daemon = True
                self.send_thread.start()
            
            print("Audio unmuted")
    
    def stop(self):
        """Stop audio sender"""
        self.running = False
        self.sending = False
        
        # Wait for send thread
        if self.send_thread and self.send_thread.is_alive():
            self.send_thread.join(timeout=2)
        
        # Stop and close stream
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        
        # Terminate PyAudio
        if self.audio:
            self.audio.terminate()
        
        # Stop UDP client
        self.udp_client.stop()
        
        print("Audio sender stopped")
    
    def is_sending(self):
        """Check if currently sending audio"""
        return self.sending
