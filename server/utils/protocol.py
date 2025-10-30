"""
Network Protocol Definitions
"""

import json
import struct
from enum import IntEnum


class MessageType(IntEnum):
    """Message type constants"""
    # Connection messages
    CONNECT = 1
    DISCONNECT = 2
    HEARTBEAT = 3
    
    # Chat messages
    CHAT_MESSAGE = 10
    CHAT_BROADCAST = 11
    
    # Video messages
    VIDEO_FRAME = 20
    VIDEO_START = 21
    VIDEO_STOP = 22
    
    # Audio messages
    AUDIO_CHUNK = 30
    AUDIO_START = 31
    AUDIO_STOP = 32
    
    # Screen sharing messages
    SCREEN_FRAME = 40
    SCREEN_START = 41
    SCREEN_STOP = 42
    
    # File transfer messages
    FILE_OFFER = 50
    FILE_REQUEST = 51
    FILE_CHUNK = 52
    FILE_COMPLETE = 53
    FILE_ERROR = 54
    
    # User management
    USER_LIST = 60
    USER_JOIN = 61
    USER_LEAVE = 62


def encode_message(msg_type, data):
    """
    Encode message with type and data
    
    Args:
        msg_type: MessageType enum value
        data: Dictionary containing message data
    
    Returns:
        bytes: Encoded message
    """
    try:
        json_data = json.dumps(data).encode('utf-8')
        # Format: [msg_type (4 bytes)][data_length (4 bytes)][json_data]
        header = struct.pack('!II', int(msg_type), len(json_data))
        return header + json_data
    except Exception as e:
        raise ValueError(f"Failed to encode message: {e}")


def decode_message(data):
    """
    Decode message to get type and data
    
    Args:
        data: Bytes received from socket
    
    Returns:
        tuple: (MessageType, dict) or (None, None) if invalid
    """
    try:
        if len(data) < 8:
            return None, None
        
        # Unpack header
        msg_type, data_length = struct.unpack('!II', data[:8])
        
        # Extract JSON data
        json_data = data[8:8+data_length]
        message_data = json.loads(json_data.decode('utf-8'))
        
        return MessageType(msg_type), message_data
    except Exception as e:
        print(f"Failed to decode message: {e}")
        return None, None


def create_packet_header(packet_id, total_packets, packet_size):
    """
    Create header for UDP packets (video/audio)
    
    Args:
        packet_id: Current packet number
        total_packets: Total number of packets in frame
        packet_size: Size of data in this packet
    
    Returns:
        bytes: Packet header (12 bytes)
    """
    return struct.pack('!III', packet_id, total_packets, packet_size)


def parse_packet_header(header):
    """
    Parse UDP packet header
    
    Args:
        header: First 12 bytes of packet
    
    Returns:
        tuple: (packet_id, total_packets, packet_size)
    """
    return struct.unpack('!III', header)
