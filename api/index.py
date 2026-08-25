import sys
import os

# Add root directory to sys.path so app and templates can be found
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
