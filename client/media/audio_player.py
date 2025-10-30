"""
Audio Player
Handles playback of received audio streams
"""

import pyaudio
import struct
import threading
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from server.config import AUDIO_SAMPLE_RATE, AUDIO_CHANNELS, AUDIO_CHUNK_SIZE


class AudioPlayer:
    """Plays audio received from server"""
    
    def __init__(self, udp_client):
        """
        Initialize audio player
        
        Args:
            udp_client: UDPClient instance for receiving
        """
        self.udp_client = udp_client
        self.audio = None
        self.stream = None
        self.running = False
        
        self.receive_thread = None
        
    def start(self):
        """Start audio playback"""
        try:
            # Initialize PyAudio
            self.audio = pyaudio.PyAudio()
            
            # Open output stream
            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=AUDIO_CHANNELS,
                rate=AUDIO_SAMPLE_RATE,
                output=True,
                frames_per_buffer=AUDIO_CHUNK_SIZE
            )
            
            self.running = True
            
            # Start receive thread
            self.receive_thread = threading.Thread(target=self._receive_and_play)
            self.receive_thread.daemon = True
            self.receive_thread.start()
            
            print("Audio player started")
            return True
            
        except Exception as e:
            print(f"Error starting audio player: {e}")
            return False
    
    def _receive_and_play(self):
        """Receive and play audio"""
        while self.running:
            try:
                # Receive audio packet
                data, _ = self.udp_client.receive_data()
                
                if data is None or len(data) < 12:
                    continue
                
                # Parse header
                timestamp = struct.unpack('!Q', data[:8])[0]
                chunk_size = struct.unpack('!I', data[8:12])[0]
                
                # Extract audio data
                audio_data = data[12:12+chunk_size]
                
                # Play audio
                self.stream.write(audio_data)
                
            except Exception as e:
                if self.running:
                    print(f"Error in audio playback: {e}")
    
    def stop(self):
        """Stop audio player"""
        self.running = False
        
        if self.receive_thread and self.receive_thread.is_alive():
            self.receive_thread.join(timeout=2)
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        
        if self.audio:
            self.audio.terminate()
        
        print("Audio player stopped")
