"""
Client Launch Script
Simplified startup for the client
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import and run
if __name__ == '__main__':
    print("=" * 60)
    print("LAN Multi-User Communication Client")
    print("=" * 60)
    print()
    
    # Import here to avoid issues
    from client.client_main import LANCommClient
    import signal
    
    def signal_handler(sig, frame):
        print("\nShutdown signal received")
        sys.exit(0)
    
    # Register signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # Get server IP and username
    server_ip = input("Enter server IP address: ").strip()
    if not server_ip:
        print("Server IP required")
        sys.exit(1)
    
    username = input("Enter your username: ").strip()
    if not username:
        print("Username required")
        sys.exit(1)
    
    # Create and connect client
    client = LANCommClient(server_ip, username)
    
    if not client.connect():
        print("Failed to connect to server")
        sys.exit(1)
    
    # Run interactive mode
    try:
        client.run_interactive()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        client.disconnect()
