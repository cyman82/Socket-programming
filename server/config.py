"""
Server Configuration Settings
"""

# Network Configuration
SERVER_HOST = '0.0.0.0'  # Listen on all network interfaces
TCP_PORT = 5000          # Main TCP port for control messages
VIDEO_UDP_PORT = 5001    # UDP port for video streaming
AUDIO_UDP_PORT = 5002    # UDP port for audio streaming
FILE_PORT = 5003         # TCP port for file transfers
SCREEN_SHARE_PORT = 5004 # TCP port for screen sharing

# Buffer Sizes
TCP_BUFFER_SIZE = 4096
UDP_BUFFER_SIZE = 65507  # Maximum UDP packet size
FILE_BUFFER_SIZE = 8192

# Video Configuration
VIDEO_QUALITY = 85       # JPEG quality (0-100)
MAX_VIDEO_PACKET_SIZE = 46080  # Size of each video packet

# Audio Configuration
AUDIO_SAMPLE_RATE = 44100
AUDIO_CHANNELS = 2
AUDIO_CHUNK_SIZE = 1024
AUDIO_FORMAT = 'int16'

# Session Configuration
MAX_CLIENTS = 20
SESSION_TIMEOUT = 300    # seconds
HEARTBEAT_INTERVAL = 30  # seconds

# File Transfer Configuration
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB
UPLOAD_DIRECTORY = './uploads'

# Logging Configuration
LOG_LEVEL = 'INFO'
LOG_FILE = './logs/server.log'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
