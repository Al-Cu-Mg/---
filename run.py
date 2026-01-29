#!/usr/bin/env python3
"""Simple script to run the application."""
import uvicorn
import os
import sys

# Get the directory of this script
base_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(base_dir, 'backend')

# Change to backend directory so relative imports work
os.chdir(backend_dir)

# Add backend to Python path
sys.path.insert(0, backend_dir)

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=[backend_dir]
    )
