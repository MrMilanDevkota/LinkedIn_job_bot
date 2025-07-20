from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementNotInteractableException
from src.services.browser_service import BrowserService
from src.services.llm_service import LLMService
from src.services.data_service import DataService
from src.services.form_handler_service import FormHandlerService
from src.models.job_model import Job
from src.models.application_model import Application
from src.models.user_profile_model import UserProfile
from src.utils.config import Config
from src.utils.helpers import get_logger, sleep_random_interval

logger = get_logger(__name__)

class ApplicationController:
    def __init__(self, browser_service: BrowserService, llm_service: LLMService, data_service: DataService, form_handler_service: FormHandlerService):
        self.browser = browser_service
        self.llm = llm_service
        self.data = data_service
        self.form_handler = form_handler_service
        self.user_profile = self.data.load_user_profile() # Load user profile once

    def process_job_listing(self, job: Job) -> bool:
        """
        Initiates and manages the application process for a single job.
        Returns True if the application was successfully submitted, False otherwise.
        """
        if self.data.has_applied_to_job(job.job_id):
            logger.info(f"Skipping '{job.title}' at '{job.company}' (Job ID: {job.job_id}) - Already applied.")
            return False

        logger.info(f"Attempting to apply to: {job.title} at {job.company} (Job ID: {job.job_id})")

        try:
            # Click on the job card to open details
            # This requires navigating back to the search results or assuming the job card is present.
            # A more robust solution might pass the WebElement of the job card from JobSearchController.
            # For simplicity, we'll try to navigate to the job URL directly if available.
            if job.url:
                self.browser.navigate_to(job.url)
            else:
                logger.error(f"Job URL not available for {job.title}. Cannot apply.")
                return False
                
            sleep_random_interval(3, 5) # Wait for job details page to load

            # Check for Easy Apply button
            easy_apply_button_selector = (
                "button[aria-label='Easy Apply'], "
                ".jobs-apply-button, "
                "button.jobs-apply-button, "
                ".jobs-apply-button--top-card, "
                "button[data-control-name='jobdetails_topcard_inapply']"
            )
            
            try:
                easy_apply_button = self.browser.find_element(
                    By.CSS_SELECTOR, easy_apply_button_selector, clickable=True, timeout=10
                )
                self.browser.click_element(By.CSS_SELECTOR, easy_apply_button_selector)
                logger.info("Clicked 'Easy Apply' button.")
                sleep_random_interval(2, 4) # Wait for the application modal to appear
            except (NoSuchElementException, TimeoutException):
                logger.warning(f"No 'Easy Apply' button found for {job.title}. Skipping.")
                self.data.add_application_to_history(
                    Application(job=job, status="Skipped - No Easy Apply", timestamp=datetime.now(), 
                                questions_answered=[], errors=[])
                )
                return False
            except ElementNotInteractableException:
                logger.error(f"Easy Apply button found but not interactable for {job.title}. Skipping.")
                self.data.add_application_to_history(
                    Application(job=job, status="Skipped - Button Not Interactable", timestamp=datetime.now(), 
                                questions_answered=[], errors=[])
                )
                return False


            # Start application wizard handling
            application_success = self._handle_application_wizard(job)

            if application_success:
                logger.info(f"Successfully applied to: {job.title} at {job.company}")
                self.data.add_application_to_history(
                    Application(job=job, status="Submitted", timestamp=datetime.now(), 
                                questions_answered=self.form_handler.questions_answered_session, 
                                errors=[], application_url=self.browser.get_current_url())
                )
                return True
            else:
                logger.warning(f"Failed to complete application for: {job.title} at {job.company}")
                self.data.add_application_to_history(
                    Application(job=job, status="Failed", timestamp=datetime.now(), 
                                questions_answered=self.form_handler.questions_answered_session, 
                                errors=self.form_handler.errors_session, application_url=self.browser.get_current_url())
                )
                return False

        except Exception as e:
            logger.error(f"An unexpected error occurred during application for {job.title}: {e}")
            self.browser.take_screenshot(f"app_error_{job.job_id}.png")
            self.data.add_application_to_history(
                Application(job=job, status="Failed - Exception", timestamp=datetime.now(), 
                            questions_answered=[], errors=[str(e)], application_url=self.browser.get_current_url())
            )
            return False
        finally:
            self.form_handler.questions_answered_session = [] # Reset for next application
            self.form_handler.errors_session = [] # Reset for next application
            self.browser.close_modal() # Try to close any lingering modals

    def _handle_application_wizard(self, job: Job) -> bool:
        """
        Navigates through the multi-step application wizard (modal).
        """
        logger.info("Starting application wizard...")
        current_step = 1
        max_steps = 5 # Arbitrary max steps to prevent infinite loop

        # Job details context for LLM
        job_context = f"Job Title: {job.title}, Company: {job.company}, Location: {job.location}, URL: {job.url}"

        while current_step <= max_steps:
            logger.info(f"Processing application step {current_step}...")
            self.browser.close_modal() # Ensure no pop-ups interfere
            sleep_random_interval(1, 2)

            # Check for different modal content types (questions, review, upload)
            # This is a simplified check, actual implementation would need more robust detection
            
            # 1. Handle common form fields (questions, inputs, selects)
            if self.form_handler.handle_form_page(self.user_profile, job_context):
                logger.info(f"Step {current_step}: Form fields processed.")
                # After filling, try to click next/review
                if self.form_handler.click_next_or_review():
                    sleep_random_interval(3, 5) # Wait