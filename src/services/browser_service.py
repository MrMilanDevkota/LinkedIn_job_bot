import os
import pickle
import time
from selenium import webdriver
from selenium.webdriver.safari.service import Service
from selenium.webdriver.safari.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementNotInteractableException
from src.utils.config import Config
from src.utils.helpers import get_logger, sleep_random_interval, retry

logger = get_logger(__name__)

class BrowserService:
    def __init__(self, headless=Config.HEADLESS_MODE):
        self.driver = None
        self.headless = headless
        if headless:
            logger.warning("Safari does not support headless mode. Ignoring headless setting.")

    def setup_driver(self):
        """Set up and return a configured Safari WebDriver."""
        logger.info("Setting up Safari WebDriver...")
        safari_options = Options()
        # Safari has limited options compared to Chrome
        # Most arguments are not supported
        
        service = Service()  # Safari driver is built into macOS
        self.driver = webdriver.Safari(service=service, options=safari_options)
        self.driver.maximize_window()
        logger.info("WebDriver setup complete.")
        return self.driver

    def quit_driver(self):
        """Quits the WebDriver."""
        if self.driver:
            logger.info("Quitting WebDriver...")
            self.driver.quit()
            self.driver = None

    def navigate_to(self, url: str):
        """Navigates the browser to the given URL."""
        logger.info(f"Navigating to: {url}")
        self.driver.get(url)
        sleep_random_interval(2, 4)

    def save_cookies(self):
        """Save cookies to file."""
        if self.driver:
            try:
                with open(Config.COOKIES_FILE, 'wb') as file:
                    pickle.dump(self.driver.get_cookies(), file)
                logger.info("Cookies saved successfully.")
            except Exception as e:
                logger.error(f"Error saving cookies: {e}")

    def load_cookies(self):
        """Load cookies from file."""
        if self.driver and os.path.exists(Config.COOKIES_FILE):
            try:
                with open(Config.COOKIES_FILE, 'rb') as file:
                    cookies = pickle.load(file)
                for cookie in cookies:
                    # Domain might need to be adjusted for current URL
                    if 'domain' in cookie and '.linkedin.com' not in cookie['domain']:
                        cookie['domain'] = '.linkedin.com'
                    self.driver.add_cookie(cookie)
                logger.info("Cookies loaded successfully.")
                return True
            except Exception as e:
                logger.error(f"Error loading cookies: {e}")
                return False
        logger.info("No cookies file found or driver not initialized.")
        return False

    @retry()
    def find_element(self, by, value, timeout=10, clickable=False):
        """
        Finds and returns an element by given locator, with optional waiting for clickability.
        Raises an exception if the element is not found or not clickable.
        """
        try:
            if clickable:
                element = WebDriverWait(self.driver, timeout).until(
                    EC.element_to_be_clickable((by, value))
                )
            else:
                element = WebDriverWait(self.driver, timeout).until(
                    EC.presence_of_element_located((by, value))
                )
            return element
        except TimeoutException:
            logger.error(f"Timeout: Element not found or not clickable with {by}={value}")
            raise
        except NoSuchElementException:
            logger.error(f"No such element: Element not found with {by}={value}")
            raise

    @retry()
    def click_element(self, by, value, timeout=10):
        """Clicks an element, waiting for it to be clickable."""
        element = self.find_element(by, value, timeout=timeout, clickable=True)
        try:
            element.click()
            logger.info(f"Clicked element: {by}={value}")
            sleep_random_interval(1, 2)
        except ElementNotInteractableException:
            logger.warning(f"Element {by}={value} not interactable, trying JS click.")
            self.driver.execute_script("arguments[0].click();", element)
            logger.info(f"Clicked element via JS: {by}={value}")
            sleep_random_interval(1, 2)
        except Exception as e:
            logger.error(f"Error clicking element {by}={value}: {e}")
            raise

    def enter_text(self, by, value, text, timeout=10, clear_first=True):
        """Enters text into an input field."""
        element = self.find_element(by, value, timeout=timeout)
        if clear_first:
            element.clear()
            sleep_random_interval(0.5, 1)
        element.send_keys(text)
        logger.info(f"Entered text '{text}' into {by}={value}")
        sleep_random_interval(0.5, 1.5)

    def get_current_url(self):
        """Returns the current URL of the browser."""
        return self.driver.current_url

    def get_page_source(self):
        """Returns the current page's HTML source."""
        return self.driver.page_source

    def take_screenshot(self, filename="screenshot.png"):
        """Takes a screenshot of the current page."""
        filepath = os.path.join(Config.LOGS_DIR, filename)
        try:
            self.driver.save_screenshot(filepath)
            logger.info(f"Screenshot saved to {filepath}")
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")

    def scroll_to_element(self, element):
        """Scrolls the given element into view."""
        self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", element)
        sleep_random_interval(0.5, 1)

    def scroll_to_end(self, scroll_element_selector: str = "body"):
        """Scrolls to the end of a scrollable element or the body."""
        logger.info("Scrolling to the end of the page/element...")
        try:
            scrollable_element = self.driver.find_element(By.CSS_SELECTOR, scroll_element_selector)
            last_height = self.driver.execute_script("return arguments[0].scrollHeight", scrollable_element)
            while True:
                self.driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scrollable_element)
                sleep_random_interval(2, 4)
                new_height = self.driver.execute_script("return arguments[0].scrollHeight", scrollable_element)
                if new_height == last_height:
                    break
                last_height = new_height
            logger.info("Finished scrolling.")
        except NoSuchElementException:
            logger.warning(f"Scrollable element with selector '{scroll_element_selector}' not found. Scrolling body.")
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            while True:
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                sleep_random_interval(2, 4)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
            logger.info("Finished scrolling body.")
        except Exception as e:
            logger.error(f"Error during scrolling: {e}")

    def wait_for_url_contains(self, partial_url: str, timeout: int = 10):
        """Waits until the current URL contains a specific string."""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.url_contains(partial_url)
            )
            logger.info(f"URL contains '{partial_url}' as expected.")
            return True
        except TimeoutException:
            logger.warning(f"URL did not contain '{partial_url}' within {timeout} seconds. Current URL: {self.driver.current_url}")
            return False

    def close_modal(self, timeout=5):
        """Attempts to close any open modal dialogs."""
        try:
            close_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button[aria-label='Dismiss'], button[aria-label='Close']")
            for button in close_buttons:
                if button.is_displayed():
                    self.driver.execute_script("arguments[0].click();", button)
                    logger.info("Closed an open modal.")
                    sleep_random_interval(1, 2)
                    return True
            return False
        except Exception as e:
            logger.debug(f"No modal to close or error closing modal: {e}")
            return False