"""
User Session Manager
Manages user sessions, permissions, and state
"""

import threading
from datetime import datetime
from .utils.logger import setup_logger


class UserSession:
    """Represents a user session"""
    
    def __init__(self, username, socket):
        self.username = username
        self.socket = socket
        self.session_id = self._generate_session_id()
        self.is_presenter = False
        self.video_enabled = False
        self.audio_enabled = False
        self.joined_at = datetime.now()
        
    def _generate_session_id(self):
        """Generate unique session ID"""
        import uuid
        return str(uuid.uuid4())


class SessionManager:
    """Manages user sessions and permissions"""
    
    def __init__(self):
        self.logger = setup_logger('SessionManager')
        self.sessions = {}  # {username: UserSession}
        self.sessions_lock = threading.Lock()
        self.current_presenter = None
        
    def create_session(self, username, socket):
        """
        Create new user session
        
        Args:
            username: User's username
            socket: User's socket connection
        
        Returns:
            UserSession: Created session object
        """
        with self.sessions_lock:
            session = UserSession(username, socket)
            self.sessions[username] = session
            self.logger.info(f"Session created for {username}")
            return session
    
    def remove_session(self, username):
        """
        Remove user session
        
        Args:
            username: Username to remove
        """
        with self.sessions_lock:
            if username in self.sessions:
                # If user was presenter, clear presenter status
                if self.current_presenter == username:
                    self.current_presenter = None
                    self.logger.info("Presenter disconnected")
                
                del self.sessions[username]
                self.logger.info(f"Session removed for {username}")
    
    def get_session(self, username):
        """
        Get user session
        
        Args:
            username: Username to lookup
        
        Returns:
            UserSession: Session object or None
        """
        with self.sessions_lock:
            return self.sessions.get(username)
    
    def get_all_sessions(self):
        """Get all active sessions"""
        with self.sessions_lock:
            return list(self.sessions.values())
    
    def set_presenter(self, username):
        """
        Set user as presenter
        
        Args:
            username: Username to set as presenter
        
        Returns:
            bool: True if successful
        """
        with self.sessions_lock:
            if username in self.sessions:
                # Clear previous presenter
                if self.current_presenter and self.current_presenter in self.sessions:
                    self.sessions[self.current_presenter].is_presenter = False
                
                # Set new presenter
                self.sessions[username].is_presenter = True
                self.current_presenter = username
                self.logger.info(f"{username} is now presenting")
                return True
            return False
    
    def clear_presenter(self):
        """Clear current presenter"""
        with self.sessions_lock:
            if self.current_presenter and self.current_presenter in self.sessions:
                self.sessions[self.current_presenter].is_presenter = False
                self.logger.info(f"{self.current_presenter} stopped presenting")
                self.current_presenter = None
    
    def get_presenter(self):
        """Get current presenter username"""
        with self.sessions_lock:
            return self.current_presenter
    
    def toggle_video(self, username, enabled):
        """Toggle user's video"""
        with self.sessions_lock:
            if username in self.sessions:
                self.sessions[username].video_enabled = enabled
                self.logger.info(f"{username} video: {enabled}")
    
    def toggle_audio(self, username, enabled):
        """Toggle user's audio"""
        with self.sessions_lock:
            if username in self.sessions:
                self.sessions[username].audio_enabled = enabled
                self.logger.info(f"{username} audio: {enabled}")
    
    def get_active_video_users(self):
        """Get list of users with video enabled"""
        with self.sessions_lock:
            return [s.username for s in self.sessions.values() if s.video_enabled]
    
    def get_active_audio_users(self):
        """Get list of users with audio enabled"""
        with self.sessions_lock:
            return [s.username for s in self.sessions.values() if s.audio_enabled]
