import sys
import os

# Add the parent directory to sys.path so that absolute imports work
# when running from the paper_downloader directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
