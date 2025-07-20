import logging
import time
import random
from src.utils.config import Config

# Basic logging setup
# You might want a more sophisticated logging configuration in a real application
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler()
    ]
)

def get_logger(name):
    """Returns a logger instance for a given module name."""
    return logging.getLogger(name)

def sleep_random_interval(min_sec=2, max_sec=5):
    """Pauses execution for a random interval within the specified range."""
    delay = random.uniform(min_sec, max_sec)
    get_logger(__name__).info(f"Pausing for {delay:.2f} seconds...")
    time.sleep(delay)

def retry(attempts=Config.MAX_RETRIES, delay=2, backoff=2):
    """
    Decorator for retrying a function multiple times with exponential backoff.
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            _attempts = attempts
            _delay = delay
            while _attempts > 0:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    get_logger(__name__).warning(f"Attempt failed: {e}. Retrying in {_delay} seconds...")
                    time.sleep(_delay)
                    _attempts -= 1
                    _delay *= backoff
            get_logger(__name__).error(f"Function {func.__name__} failed after {attempts} attempts.")
            raise Exception(f"Failed after {attempts} attempts.")
        return wrapper
    return decorator