"""
Optional: Data Encryption Utilities
"""

import hashlib
import base64
from cryptography.fernet import Fernet
import os


class Encryptor:
    """Simple encryption/decryption handler"""
    
    def __init__(self, key=None):
        """
        Initialize encryptor
        
        Args:
            key: Encryption key (generates new if None)
        """
        if key is None:
            self.key = Fernet.generate_key()
        else:
            self.key = key
        self.cipher = Fernet(self.key)
    
    def encrypt(self, data):
        """
        Encrypt data
        
        Args:
            data: Bytes to encrypt
        
        Returns:
            bytes: Encrypted data
        """
        return self.cipher.encrypt(data)
    
    def decrypt(self, encrypted_data):
        """
        Decrypt data
        
        Args:
            encrypted_data: Encrypted bytes
        
        Returns:
            bytes: Decrypted data
        """
        return self.cipher.decrypt(encrypted_data)
    
    def get_key(self):
        """Get encryption key"""
        return self.key


def hash_password(password, salt=None):
    """
    Hash password with salt
    
    Args:
        password: Plain text password
        salt: Salt bytes (generates if None)
    
    Returns:
        tuple: (hashed_password, salt)
    """
    if salt is None:
        salt = os.urandom(32)
    
    key = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt,
        100000
    )
    return key, salt


def verify_password(stored_password, stored_salt, provided_password):
    """
    Verify password against stored hash
    
    Args:
        stored_password: Stored password hash
        stored_salt: Stored salt
        provided_password: Password to verify
    
    Returns:
        bool: True if password matches
    """
    key, _ = hash_password(provided_password, stored_salt)
    return key == stored_password
