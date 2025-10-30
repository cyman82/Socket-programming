"""
Audio Capture Module
Handles microphone input
"""

import pyaudio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from server.config import AUDIO_SAMPLE_RATE, AUDIO_CHANNELS, AUDIO_CHUNK_SIZE


class AudioCapture:
    """Manages audio capture from microphone"""
    
    def __init__(self):
        """Initialize audio capture"""
        self.audio = None
        self.stream = None
        self.running = False
        
    def start(self):
        """Start audio capture"""
        try:
            self.audio = pyaudio.PyAudio()
            
            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=AUDIO_CHANNELS,
                rate=AUDIO_SAMPLE_RATE,
                input=True,
                frames_per_buffer=AUDIO_CHUNK_SIZE
            )
            
            self.running = True
            print("Audio capture started")
            return True
            
        except Exception as e:
            print(f"Error starting audio capture: {e}")
            return False
    
    def read_chunk(self):
        """
        Read audio chunk
        
        Returns:
            bytes: Audio data or None
        """
        try:
            if not self.running:
                return None
            
            return self.stream.read(AUDIO_CHUNK_SIZE, exception_on_overflow=False)
            
        except Exception as e:
            print(f"Error reading audio chunk: {e}")
            return None
    
    def stop(self):
        """Stop audio capture"""
        self.running = False
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        
        if self.audio:
            self.audio.terminate()
        
        print("Audio capture stopped")
