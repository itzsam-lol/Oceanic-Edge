import logging
import sys
import os

def get_logger(name: str) -> logging.Logger:
    """
    Creates and returns a pre-configured logger for the Oceanic Edge pipeline.
    Ensures that logs are both output to the console and structured professionally.
    
    Args:
        name (str): The name of the module calling the logger.
        
    Returns:
        logging.Logger: Configured logger instance.
    """
    logger = logging.getLogger(name)
    
    # Avoid duplicate logs if the logger is already initialized
    if logger.hasHandlers():
        return logger

    logger.setLevel(logging.INFO)
    
    # Create console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    
    # Formatting: Timestamp - Level - Module - Message
    formatter = logging.Formatter(
        '%(asctime)s - [%(levelname)s] - %(name)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    
    return logger
