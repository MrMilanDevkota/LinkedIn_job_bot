import sys
import os

# Add the src directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.controllers.main_controller import MainController
from src.utils.helpers import get_logger

logger = get_logger(__name__)

if __name__ == "__main__":
    main_controller = MainController()
    try:
        main_controller.run()
    except Exception as e:
        logger.critical(f"An unhandled exception occurred in main: {e}", exc_info=True)
    finally:
        logger.info("Application terminated.")