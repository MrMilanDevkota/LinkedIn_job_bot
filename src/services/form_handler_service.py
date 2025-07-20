import re
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import NoSuchElementException, ElementNotInteractableException, TimeoutException
from src.services.browser_service import BrowserService
from src.services.llm_service import LLMService
from src.models.user_profile_model import UserProfile
from src.utils.helpers import get_logger, sleep_random_interval, retry

logger = get_logger(__name__)

class FormHandlerService:
    def __init__(self, browser_service: BrowserService, llm_service: LLMService):
        self.browser = browser_service
        self.llm = llm_service

    @retry(attempts=2, delay=3)
    def handle_form_page(self, user_profile: UserProfile, job_context: str) -> bool:
        """
        Handles a single page of the Easy Apply form.
        Identifies questions and input fields, uses LLM to answer, and fills them.
        Returns True if the page was successfully processed, False otherwise.
        """
        logger.info("Attempting to handle Easy Apply form page...")
        questions_answered_on_page = []
        errors_on_page = []
        
        sleep_random_interval(2, 4) # Give page time to load forms
        
        # Check for presence of application form content
        try:
            WebDriverWait(self.browser.driver, 10).until(
                lambda driver: driver.find_elements(By.CSS_SELECTOR, "form") or
                              driver.find_elements(By.CSS_SELECTOR, ".jobs-easy-apply-form-section__grouping")
            )
        except TimeoutException:
            logger.warning("No application form elements found on the page within timeout.")
            return False

        # Iterate through common question/input elements
        form_elements = self.browser.driver.find_elements(By.CSS_SELECTOR, 
            "div.jobs-easy-apply-form-section__grouping, label, input, textarea, select, fieldset")

        for element in form_elements:
            try:
                question_text = self._extract_question_from_element(element)
                if not question_text:
                    continue
                
                logger.info(f"Found question: '{question_text}'")
                
                # First, try to answer based on direct mapping from resume_data
                answer = self.llm.map_question_to_resume_data(question_text, user_profile.__dict__)
                
                # If direct mapping failed or was empty, try LLM for more complex questions
                if not answer:
                    logger.info(f"No direct resume data mapping for '{question_text}', attempting LLM generation.")
                    answer = self.llm.generate_answer(question_text, job_context, user_profile.__dict__)
                
                if answer:
                    if self._fill_field(element, question_text, answer):
                        questions_answered_on_page.append(question_text)
                    else:
                        errors_on_page.append(f"Failed to fill field for: {question_text}")
                else:
                    logger.warning(f"Could not generate an answer for question: '{question_text}'")
                    errors_on_page.append(f"No answer generated for: {question_text}")

            except Exception as e:
                logger.error(f"Error processing form element: {e}")
                errors_on_page.append(f"Error processing an element: {e}")
                
        # Handle resume/document upload if present
        if not self._handle_file_upload(user_profile.get_personal_info("resume_path")):
            errors_on_page.append("Failed to upload resume.")
            
        # Check if there are unhandled input fields (e.g., hidden fields, or fields not covered by general selectors)
        unfilled_inputs = self.browser.driver.find_elements(By.CSS_SELECTOR, "input[type='text'], textarea")
        for inp in unfilled_inputs:
            if inp.is_displayed() and inp.get_attribute("value") == "" and not inp.get_attribute("readonly"):
                logger.warning(f"Found visible, empty, and non-readonly input field not handled: {inp.get_attribute('aria-label') or inp.get_attribute('name') or inp.get_attribute('placeholder')}")
                # Potentially try LLM again for these or add specific handlers
                
        if errors_on_page:
            logger.warning(f"Form page processed with errors: {errors_on_page}")
            # Decide whether to proceed or fail the application based on severity of errors
            return False # For now, if errors, consider it failed for this page
        
        logger.info("Form page processed successfully.")
        return True

    def _extract_question_from_element(self, element) -> str:
        """Tries to extract a meaningful question text from a form element."""
        question_text = ""
        try:
            # Try getting text from parent label or aria-label
            if element.tag_name == 'label':
                question_text = element.text.strip()
            elif element.get_attribute('aria-label'):
                question_text = element.get_attribute('aria-label').strip()
            elif element.get_attribute('placeholder'):
                question_text = element.get_attribute('placeholder').strip()
            
            # Look for associated label text if it's an input/select/textarea
            if not question_text and element.get_attribute('id'):
                try:
                    label = self.browser.driver.find_element(By.CSS_SELECTOR, f"label[for='{element.get_attribute('id')}']")
                    question_text = label.text.strip()
                except NoSuchElementException:
                    pass
            
            # Fallback to parent text if available, especially for grouped questions
            if not question_text:
                parent_group = element.find_element(By.XPATH, "./ancestor::div[contains(@class, 'jobs-easy-apply-form-section__grouping')]")
                if parent_group:
                    header = parent_group.find_elements(By.CSS_SELECTOR, "h3, h4")
                    if header:
                        question_text = header[0].text.strip()
            
            # Clean up common prefixes/suffixes
            question_text = re.sub(r'\*$', '', question_text).strip() # Remove trailing asterisk
            question_text = question_text.split('\n')[0].strip() # Take first line if multi-line
            
        except Exception as e:
            logger.debug(f"Could not extract question from element: {element.tag_name} - {e}")
            question_text = ""
            
        return question_text


    def _fill_field(self, element, question_text: str, answer: str) -> bool:
        """
        Fills a specific form field based on its type and the generated answer.
        """
        tag_name = element.tag_name.lower()
        field_type = element.get_attribute("type")
        
        try:
            if tag_name == "input":
                if field_type == "text" or field_type == "email" or field_type == "tel":
                    self.browser.enter_text(By.ID, element.get_attribute("id") or element.get_attribute("name"), answer)
                elif field_type == "radio":
                    # For radio buttons, find the radio button with the value matching the answer
                    radio_buttons = self.browser.driver.find_elements(By.NAME, element.get_attribute("name"))
                    for radio_btn in radio_buttons:
                        if radio_btn.get_attribute("value").lower() == answer.lower():
                            self.browser.click_element(By.ID, radio_btn.get_attribute("id"))
                            break
                        elif answer.lower() in radio_btn.get_attribute("aria-label").lower(): # Try matching label
                             self.browser.click_element(By.ID, radio_btn.get_attribute("id"))
                             break
                        elif answer.lower() in radio_btn.find_element(By.XPATH, "./following-sibling::label").text.lower():
                            self.browser.click_element(By.ID, radio_btn.get_attribute("id"))
                            break
                    else:
                        logger.warning(f"Could not find matching radio button for '{question_text}' with answer '{answer}'.")
                        return False
                elif field_type == "checkbox":
                    # For checkboxes, if answer is "Yes", check it. If "No" or empty, leave unchecked.
                    if answer.lower() in ["yes", "true", "1"]:
                        if not element.is_selected():
                            self.browser.click_element(By.ID, element.get_attribute("id"))
                elif field_type == "file":
                    # File upload is handled separately in _handle_file_upload
                    logger.debug(f"Skipping file input for now, handled by _handle_file_upload: {question_text}")
                    return True # Consider it handled for now
                else:
                    logger.warning(f"Unsupported input type '{field_type}' for question: {question_text}")
                    return False
            elif tag_name == "textarea":
                self.browser.enter_text(By.ID, element.get_attribute("id") or element.get_attribute("name"), answer)
            elif tag_name == "select":
                select_element = Select(element)
                try:
                    select_element.select_by_visible_text(answer)
                except NoSuchElementException:
                    try:
                        select_element.select_by_value(answer)
                    except NoSuchElementException:
                        logger.warning(f"Could not find select option '{answer}' for '{question_text}'. Trying partial match.")
                        # Try to find a partial match
                        found_option = False
                        for option in select_element.options:
                            if answer.lower() in option.text.lower():
                                select_element.select_by_visible_text(option.text)
                                found_option = True
                                break
                        if not found_option:
                            logger.warning(f"No suitable option found for '{question_text}' with answer '{answer}'.")
                            return False
            else:
                logger.debug(f"Element type {tag_name} not directly fillable or skipped.")
                return False # Not a field to fill directly

            logger.info(f"Successfully filled '{question_text}' with '{answer}'.")
            return True
        except Exception as e:
            logger.error(f"Error filling field for '{question_text}': {e}")
            self.browser.take_screenshot(f"form_fill_error_{question_text.replace(' ', '_')}.png")
            return False

    def _handle_file_upload(self, resume_path: str) -> bool:
        """
        Handles resume/document upload if an input[type='file'] element is present.
        """
        if not resume_path or not os.path.exists(resume_path):
            logger.warning(f"Resume file not configured or not found at: {resume_path}. Skipping file upload.")
            return False

        try:
            # Look for file input fields (resume upload)
            file_input = self.browser.find_element(By.CSS_SELECTOR, "input[type='file']", timeout=3)
            logger.info(f"Found file upload element: {file_input.get_attribute('aria-label') or file_input.get_attribute('name')}")
            
            # Send the file path to the input element
            file_input.send_keys(resume_path)
            logger.info(f"Uploaded resume file: {os.path.basename(resume_path)}")
            sleep_random_interval(2, 3) # Give time for upload to process
            return True
        except TimeoutException:
            logger.info("No file upload element found on this page.")
            return True # Not an error if no file input is expected
        except Exception as e:
            logger.error(f"Error during file upload: {e}")
            self.browser.take_screenshot("file_upload_error.png")
            return False

    def click_next_or_review(self) -> bool:
        """
        Clicks the 'Next' or 'Review' button to proceed in the application.
        """
        try:
            # Try 'Next' button
            next_button = self.browser.find_element(
                By.CSS_SELECTOR, 
                "button[data-test-modal-submit-button='true'], button[aria-label='Continue to next step']", 
                clickable=True, timeout=5
            )
            self.browser.click_element(By.CSS_SELECTOR, "button[data-test-modal-submit-button='true']")
            logger.info("Clicked 'Next' or 'Review' button.")
            return True
        except (NoSuchElementException, TimeoutException):
            logger.info("No 'Next' or 'Review' button found on this page.")
            return False
        except Exception as e:
            logger.error(f"Error clicking next/review button: {e}")
            return False

    def click_submit_application(self) -> bool:
        """
        Clicks the 'Submit Application' button.
        """
        try:
            submit_button = self.browser.find_element(
                By.CSS_SELECTOR, 
                "button[data-test-modal-submit-button='true']", 
                clickable=True, timeout=5
            )
            if "submit" in submit_button.text.lower():
                self.browser.click_element(By.CSS_SELECTOR, "button[data-test-modal-submit-button='true']")
                logger.info("Clicked 'Submit Application' button.")
                return True
            else:
                logger.warning("Found a submit button, but text is not 'Submit Application'. Skipping.")
                return False
        except (NoSuchElementException, TimeoutException):
            logger.info("No 'Submit Application' button found.")
            return False
        except Exception as e:
            logger.error(f"Error clicking submit button: {e}")
            return False

    def confirm_application_success(self) -> bool:
        """
        Checks for success indicators after submission.
        """
        try:
            WebDriverWait(self.browser.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".artdeco-modal__header h2.artdeco-modal__header__title"))
            )
            success_header = self.browser.driver.find_element(By.CSS_SELECTOR, ".artdeco-modal__header h2.artdeco-modal__header__title").text
            if "application submitted" in success_header.lower() or "you're all set" in success_header.lower():
                logger.info("Application submission confirmed!")
                # Click the "Done" button to close the modal
                try:
                    done_button = self.browser.find_element(
                        By.CSS_SELECTOR, "button[data-test-modal-close-btn]", clickable=True, timeout=3
                    )
                    self.browser.click_element(By.CSS_SELECTOR, "button[data-test-modal-close-btn]")
                except (NoSuchElementException, TimeoutException):
                    logger.warning("Could not find 'Done' button after submission, modal might close automatically or have different closing method.")
                return True
            else:
                logger.warning(f"Application success not confirmed. Header: {success_header}")
                return False
        except TimeoutException:
            logger.warning("Timeout waiting for application success confirmation modal.")
            return False
        except Exception as e:
            logger.error(f"Error confirming application success: {e}")
            self.browser.take_screenshot("application_success_error.png")
            return False