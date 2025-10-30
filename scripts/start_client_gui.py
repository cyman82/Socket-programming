"""
GUI Client Launcher
Starts the client with graphical interface
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from PyQt5.QtWidgets import QApplication, QMessageBox
from client.gui.login_dialog import LoginDialog
from client.gui.main_window import MainWindow
from client.client_main import LANCommClient


def main():
    """Main entry point for GUI client"""
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("LAN Communication")
    app.setStyle('Fusion')
    
    # Show login dialog
    login_dialog = LoginDialog()
    
    if login_dialog.exec_() != LoginDialog.Accepted:
        sys.exit(0)
    
    # Get credentials
    server_ip, username = login_dialog.get_credentials()
    
    # Create client instance
    client = LANCommClient(server_ip, username)
    
    # Create main window FIRST (before connecting)
    main_window = MainWindow(client)
    
    # Link client to GUI BEFORE connecting
    client.main_window = main_window
    
    # Try to connect
    try:
        if not client.connect():
            QMessageBox.critical(
                None, 
                "Connection Failed", 
                f"Could not connect to server at {server_ip}"
            )
            sys.exit(1)
    except Exception as e:
        QMessageBox.critical(
            None,
            "Connection Error",
            f"Error connecting to server:\n{e}"
        )
        sys.exit(1)
    
    # Setup callback for incoming chat messages
    client.chat_client.set_message_callback(
        lambda username, message, timestamp: main_window.add_chat_message(username, message, timestamp)
    )
    
    # Show window
    main_window.show()
    
    # Run application
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
