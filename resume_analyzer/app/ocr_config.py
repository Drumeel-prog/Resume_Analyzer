"""
OCR Configuration Helper
Handles pytesseract path configuration across different operating systems
This is OPTIONAL and non-blocking - app works fine without it
"""
import sys
import os
from pathlib import Path

def configure_ocr():
    """Configure pytesseract with platform-specific paths (optional)"""
    try:
        import pytesseract
        
        if sys.platform == 'win32':
            # Try common Windows installation paths
            possible_paths = [
                r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
            ]
            
            for path in possible_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.pytesseract_cmd = path
                    return True
            
            return False
        
        elif sys.platform == 'darwin':
            # macOS - typically installed via homebrew
            possible_paths = [
                '/usr/local/bin/tesseract',
                '/opt/homebrew/bin/tesseract',
            ]
            
            for path in possible_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.pytesseract_cmd = path
                    return True
            
            return False
        
        else:
            # Linux - usually in PATH
            return True
    
    except ImportError:
        # pytesseract not installed - that's OK
        return False
    except Exception:
        # Any other error - that's OK too
        return False

# Try to configure on import (non-blocking)
try:
    configure_ocr()
except Exception:
    pass
