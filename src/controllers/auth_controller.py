from selenium.webdriver.common.by import By
from src.services.browser_service import BrowserService
from src.utils.config import Config
from src.utils.helpers import get_logger, sleep_random_interval

logger = get_logger(__name__)

class AuthController:
    def __init__(self, browser_service: BrowserService):
        self.browser = browser_service

    def login(self) -> bool:
        """
        Handles the LinkedIn login process. Attempts to load cookies first,
        then falls back to logging in with credentials if cookies fail or are not present.
        """
        if self._login_with_cookies():
            return True
        
        logger.info("Cookie login failed or cookies not found. Attempting login with credentials...")
        return self._login_with_credentials()

    def _login_with_cookies(self) -> bool:
        """Attempt to login using saved cookies."""
        logger.info("Attempting to log in with cookies...")
        self.browser.navigate_to(Config.LINKEDIN_BASE_URL)
        
        if self.browser.load_cookies():
            self.browser.navigate_to(Config.LINKEDIN_FEED_URL)
            # Check if login was successful by verifying the URL
            if self.browser.wait_for_url_contains("linkedin.com/feed", timeout=10):
                logger.info("Successfully logged in using cookies.")
                return True
            else:
                logger.warning("Cookie login did not lead to feed page.")
        logger.warning("Cookie login failed or cookies not valid.")
        return False

    def _login_with_credentials(self) -> bool:
        """Login to LinkedIn using credentials from .env file."""
        logger.info("Logging in with credentials...")
        self.browser.navigate_to(Config.LINKEDIN_LOGIN_URL)
        
        try:
            self.browser.enter_text(By.ID, "username", Config.LINKEDIN_EMAIL)
            self.browser.enter_text(By.ID, "password", Config.LINKEDIN_PASSWORD)
            self.browser.click_element(By.CSS_SELECTOR, "button[type='submit']")
            
            if self.browser.wait_for_url_contains("linkedin.com/feed", timeout=15):
                logger.info("Successfully logged in with credentials.")
                self.browser.save_cookies() # Save new cookies
                return True
            else:
                logger.error("Login with credentials failed: Did not reach feed page.")
                self.browser.take_screenshot("login_failed.png")
                # Check for common login errors (e.g., CAPTCHA, MFA, incorrect credentials)
                if "security" in self.browser.get_current_url() or "checkpoint" in self.browser.get_current_url():
                    logger.error("LinkedIn security challenge detected (CAPTCHA/MFA). Manual intervention needed.")
                return False
        except Exception as e:
            logger.error(f"Error during credential login: {e}")
            self.browser.take_screenshot("login_exception.png")
            return False

    def is_logged_in(self) -> bool:
        """Checks if the current session appears to be logged in."""
        current_url = self.browser.get_current_url()
        return "linkedin.com/feed" in current_url or "linkedin.com/jobs" in current_url