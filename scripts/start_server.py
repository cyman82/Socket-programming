"""
Server Launch Script
Simplified startup for the server
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from server.server_main import main

if __name__ == '__main__':
    print("=" * 60)
    print("LAN Multi-User Communication Server")
    print("=" * 60)
    print()
    
    main()
