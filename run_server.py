#!/usr/bin/env python3
"""
Simple script to start the LinkedIn Job Application Bot API server
"""

import uvicorn
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    print("Starting LinkedIn Job Application Bot API...")
    print("API Documentation will be available at: http://localhost:8000/docs")
    print("Health check endpoint: http://localhost:8000/")
    print("\nPress Ctrl+C to stop the server")
    
    uvicorn.run(
        "src.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Enable auto-reload for development
        log_level="info"
    ) 