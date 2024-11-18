# logging.py

import logging
import sys
from pathlib import Path

def setup_logger(name):
    # Create a custom logger
    logger = logging.getLogger(name)
    
    # Only add handlers if the logger doesn't already have any
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)  

        # Create handlers
        c_handler = logging.StreamHandler(sys.stdout)
        f_handler = logging.FileHandler('app.log')  
        c_handler.setLevel(logging.DEBUG)
        f_handler.setLevel(logging.ERROR)

        # Create formatters and add it to handlers
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        c_formatter = logging.Formatter(log_format)
        f_formatter = logging.Formatter(log_format)
        c_handler.setFormatter(c_formatter)
        f_handler.setFormatter(f_formatter)

        logger.addHandler(c_handler)
        logger.addHandler(f_handler)

    return logger

def get_logger():
    frame = sys._getframe(1)
    caller_file = Path(frame.f_code.co_filename).stem
    return setup_logger(caller_file)