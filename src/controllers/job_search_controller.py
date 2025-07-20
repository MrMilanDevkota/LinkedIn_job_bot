from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from src.services.browser_service import BrowserService
from src.utils.config import Config
from src.utils.helpers import get_logger, sleep_random_interval
from src.models.job_model import Job

logger = get_logger(__name__)

class JobSearchController:
    def __init__(self, browser_service: BrowserService):
        self.browser = browser_service

    def navigate_and_search(self, job_title: str, location: str) -> bool:
        """Navigates to LinkedIn Jobs and performs a search."""
        logger.info(f"Navigating to jobs page and searching for '{job_title}' in '{location}'...")
        self.browser.navigate_to(Config.LINKEDIN_JOBS_URL)
        sleep_random_interval(3, 5)

        try:
            # Find and fill job title input
            job_title_input_selector = "input[aria-label='Search by title, skill, or company'], input[id*='jobs-search-box-keyword']"
            job_title_input = self.browser.find_element(By.CSS_SELECTOR, job_title_input_selector, clickable=True)
            self.browser.enter_text(By.CSS_SELECTOR, job_title_input_selector, job_title)
            sleep_random_interval(1, 2)
            
            # Find and fill location input
            location_input_selector = "input[aria-label='City, state, or zip code'], input[id*='jobs-search-box-location']"
            location_input = self.browser.find_element(By.CSS_SELECTOR, location_input_selector, clickable=True)
            self.browser.enter_text(By.CSS_SELECTOR, location_input_selector, location)
            sleep_random_interval(1, 2)
            
            # Press Enter to submit the search from the location field
            location_input.send_keys(Keys.RETURN)
            
            if self.browser.wait_for_url_contains("linkedin.com/jobs/search", timeout=15):
                logger.info("Job search initiated successfully.")
                sleep_random_interval(5, 7) # Wait for results to load
                return True
            else:
                logger.error("Job search URL not detected after submission.")
                self.browser.take_screenshot("search_fail_url.png")
                return False
        except Exception as e:
            logger.error(f"Error during job search input or submission: {e}")
            self.browser.take_screenshot("search_fail_exception.png")
            return False

    def apply_easy_apply_filter(self) -> bool:
        """Applies the 'Easy Apply' filter to the job search results."""
        logger.info("Applying 'Easy Apply' filter...")
        try:
            # Try multiple selectors for the Easy Apply filter button
            easy_apply_button_selectors = [
                "button[aria-label='Easy Apply filter.']",
                "#searchFilter_applyWithLinkedin", # This ID might be dynamic but was in original
                ".jobs-search-box__filter-button[data-tracking-filter-name='Easy Apply']",
                "button.artdeco-button--tertiary[id^='searchFilter_applyWithLinkedin']"
            ]
            
            easy_apply_button = None
            for selector in easy_apply_button_selectors:
                try:
                    easy_apply_button = self.browser.find_element(By.CSS_SELECTOR, selector, clickable=True, timeout=5)
                    logger.info(f"Found Easy Apply filter button using selector: {selector}")
                    break
                except (NoSuchElementException, TimeoutException):
                    continue
            
            if not easy_apply_button:
                logger.error("Could not find Easy Apply filter button using any known selectors.")
                self.browser.take_screenshot("easy_apply_filter_not_found.png")
                return False
            
            self.browser.click_element(By.CSS_SELECTOR, easy_apply_button.get_attribute("id") or easy_apply_button_selectors[0]) # Use ID if found, else first selector
            sleep_random_interval(3, 5) # Wait for filter to apply and results to refresh

            # Verify if the filter is applied
            # Look for an 'aria-checked=true' attribute on the button, or a visible selected state
            try:
                # Re-find the button to check its updated state
                applied_button = self.browser.find_element(
                    By.CSS_SELECTOR, 
                    "button[aria-label='Easy Apply filter.'][aria-checked='true'], button[id*='searchFilter_applyWithLinkedin'][aria-checked='true']",
                    timeout=5
                )
                logger.info("Easy Apply filter successfully applied and confirmed.")
                return True
            except (NoSuchElementException, TimeoutException):
                logger.warning("Could not confirm Easy Apply filter was applied (aria-checked not found).")
                self.browser.take_screenshot("easy_apply_filter_not_confirmed.png")
                return False

        except Exception as e:
            logger.error(f"Error applying Easy Apply filter: {e}")
            self.browser.take_screenshot("easy_apply_filter_exception.png")
            return False

    def get_job_listings(self) -> list[Job]:
        """
        Extracts visible job listings from the search results page.
        Returns a list of Job objects.
        """
        logger.info("Extracting job listings...")
        job_listings = []
        
        # Scroll the job list container to load all visible jobs
        self.browser.scroll_to_end(".jobs-search-results-list")

        # Selectors for job cards in the left pane
        job_card_selectors = [
            ".job-card-container",
            "li.jobs-search-results__list-item",
            ".artdeco-list__item.jobs-search-results__list-item"
        ]

        job_elements = []
        for selector in job_card_selectors:
            try:
                job_elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                if job_elements:
                    logger.info(f"Found {len(job_elements)} job elements using selector: {selector}")
                    break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue

        if not job_elements:
            logger.warning("No job listing elements found on the page.")
            return []

        for element in job_elements:
            try:
                title_element = element.find_element(By.CSS_SELECTOR, ".job-card-container__title, .artdeco-list__item_title")
                company_element = element.find_element(By.CSS_SELECTOR, ".job-card-container__company-name, .job-card-container__primary-description")
                location_element = element.find_element(By.CSS_SELECTOR, ".job-card-container__metadata-item, .job-card-container__secondary-description")
                job_id = element.get_attribute("data-entity-urn").split(":")[-1] if element.get_attribute("data-entity-urn") else None
                job_url = element.find_element(By.TAG_NAME, "a").get_attribute("href").split('?')[0] if element.find_elements(By.TAG_NAME, "a") else None

                job = Job(
                    title=title_element.text.strip(),
                    company=company_element.text.strip(),
                    location=location_element.text.strip() if location_element else None,
                    job_id=job_id,
                    url=job_url,
                    easy_apply=True # Assuming Easy Apply filter is active
                )
                job_listings.append(job)
            except Exception as e:
                logger.warning(f"Could not extract full details for a job listing: {e}. Skipping this job.")
                continue
        
        logger.info(f"Extracted {len(job_listings)} job listings.")
        return job_listings