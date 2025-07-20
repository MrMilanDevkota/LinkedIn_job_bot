import sys
import time
from src.services.browser_service import BrowserService
from src.services.llm_service import LLMService
from src.services.data_service import DataService
from src.services.form_handler_service import FormHandlerService
from src.controllers.auth_controller import AuthController
from src.controllers.job_search_controller import JobSearchController
from src.controllers.application_controller import ApplicationController
from src.utils.config import Config
from src.utils.helpers import get_logger, sleep_random_interval

logger = get_logger(__name__)

class MainController:
    def __init__(self):
        self.browser_service = BrowserService()
        self.llm_service = LLMService()
        self.data_service = DataService()
        self.form_handler_service = FormHandlerService(self.browser_service, self.llm_service)
        
        self.auth_controller = AuthController(self.browser_service)
        self.job_search_controller = JobSearchController(self.browser_service)
        self.application_controller = ApplicationController(
            self.browser_service, self.llm_service, self.data_service, self.form_handler_service
        )
        
        # Progress callback for API integration
        self.progress_callback = None

    def set_progress_callback(self, callback):
        """Set a callback function to report progress"""
        self.progress_callback = callback

    def run(self):
        """Orchestrates the entire LinkedIn job application process."""
        logger.info("Starting LinkedIn Job Application Bot...")
        
        try:
            self.browser_service.setup_driver()
            
            # Phase 1: Authentication
            logger.info("Phase 1: Authentication")
            if not self.auth_controller.login():
                logger.critical("Failed to log in to LinkedIn. Exiting.")
                self.browser_service.take_screenshot("final_login_fail.png")
                return

            # Phase 2: Job Search and Filtering
            logger.info("Phase 2: Job Search and Filtering")
            if not self.job_search_controller.navigate_and_search(Config.JOB_TITLE, Config.JOB_LOCATION):
                logger.critical("Failed to perform job search. Exiting.")
                return

            if not self.job_search_controller.apply_easy_apply_filter():
                logger.warning("Could not apply Easy Apply filter. Proceeding with all job types (may require manual applications).")
                # Decide whether to exit or continue based on strategy. For now, continue.

            # Phase 3: Process Job Listings and Apply
            logger.info("Phase 3: Processing Job Listings and Applying")
            
            jobs_to_process = self.job_search_controller.get_job_listings()
            if not jobs_to_process:
                logger.info("No job listings found after search and filter. Exiting.")
                return

            applied_count = 0
            for job in jobs_to_process:
                if applied_count >= Config.MAX_APPLICATIONS:
                    logger.info(f"Reached maximum application limit of {Config.MAX_APPLICATIONS}. Stopping.")
                    break

                # The process_job_listing internally checks if already applied and handles status
                if self.application_controller.process_job_listing(job):
                    applied_count += 1
                    logger.info(f"Total applications submitted: {applied_count}/{Config.MAX_APPLICATIONS}")
                
                # Add a delay between processing each job listing, whether applied or skipped
                sleep_random_interval(Config.DELAY_BETWEEN_APPLICATIONS / 2, Config.DELAY_BETWEEN_APPLICATIONS * 1.5)

            logger.info(f"Bot finished. Applied to {applied_count} jobs.")
            logger.info("Review application history in data/application_history.json")

        except Exception as e:
            logger.critical(f"An unrecoverable error occurred: {e}", exc_info=True)
            self.browser_service.take_screenshot("fatal_error.png")
        finally:
            self.browser_service.quit_driver()
            self.data_service.save_application_history() # Ensure history is saved on exit
            logger.info("Bot execution finished.")

    def run_with_params(self, job_title: str, job_location: str, max_applications: int, 
                       linkedin_email: str, linkedin_password: str, google_api_key: str = None):
        """
        Orchestrates the LinkedIn job application process with dynamic parameters.
        
        Args:
            job_title: Target job title
            job_location: Target job location
            max_applications: Maximum number of applications to submit
            linkedin_email: LinkedIn login email
            linkedin_password: LinkedIn login password
            google_api_key: Optional Google API key for LLM
        
        Returns:
            Dictionary with results
        """
        logger.info("Starting LinkedIn Job Application Bot with dynamic parameters...")
        
        applied_count = 0
        total_jobs_processed = 0
        errors = []
        
        # Store original environment variables for cleanup
        import os
        original_email = os.environ.get('LINKEDIN_EMAIL')
        original_password = os.environ.get('LINKEDIN_PASSWORD')
        original_api_key = os.environ.get('GOOGLE_API_KEY')
        
        try:
            if self.progress_callback:
                self.progress_callback("initializing", {"applications_submitted": 0, "total_applications": 0})
            
            # Update credentials temporarily
            os.environ['LINKEDIN_EMAIL'] = linkedin_email
            os.environ['LINKEDIN_PASSWORD'] = linkedin_password
            if google_api_key:
                os.environ['GOOGLE_API_KEY'] = google_api_key
            
            self.browser_service.setup_driver()
            
            # Phase 1: Authentication
            logger.info("Phase 1: Authentication")
            if self.progress_callback:
                self.progress_callback("authenticating", {"applications_submitted": 0, "total_applications": 0})
                
            if not self.auth_controller.login():
                logger.critical("Failed to log in to LinkedIn. Exiting.")
                self.browser_service.take_screenshot("final_login_fail.png")
                errors.append("Failed to log in to LinkedIn")
                return {"applications_submitted": 0, "total_jobs_processed": 0, "errors": errors}

            # Phase 2: Job Search and Filtering
            logger.info("Phase 2: Job Search and Filtering")
            if self.progress_callback:
                self.progress_callback("searching_jobs", {"applications_submitted": 0, "total_applications": 0})
                
            if not self.job_search_controller.navigate_and_search(job_title, job_location):
                logger.critical("Failed to perform job search. Exiting.")
                errors.append("Failed to perform job search")
                return {"applications_submitted": 0, "total_jobs_processed": 0, "errors": errors}

            if not self.job_search_controller.apply_easy_apply_filter():
                logger.warning("Could not apply Easy Apply filter. Proceeding with all job types.")

            # Phase 3: Process Job Listings and Apply
            logger.info("Phase 3: Processing Job Listings and Applying")
            if self.progress_callback:
                self.progress_callback("processing_jobs", {"applications_submitted": 0, "total_applications": 0})
            
            jobs_to_process = self.job_search_controller.get_job_listings()
            if not jobs_to_process:
                logger.info("No job listings found after search and filter. Exiting.")
                return {"applications_submitted": 0, "total_jobs_processed": 0, "errors": errors}

            total_jobs_available = min(len(jobs_to_process), max_applications)
            
            for job in jobs_to_process:
                if applied_count >= max_applications:
                    logger.info(f"Reached maximum application limit of {max_applications}. Stopping.")
                    break

                total_jobs_processed += 1
                
                # Update progress
                if self.progress_callback:
                    self.progress_callback("applying", {
                        "applications_submitted": applied_count, 
                        "total_applications": total_jobs_available,
                        "current_job": job.title if hasattr(job, 'title') else "Unknown"
                    })

                try:
                    if self.application_controller.process_job_listing(job):
                        applied_count += 1
                        logger.info(f"Total applications submitted: {applied_count}/{max_applications}")
                except Exception as e:
                    logger.error(f"Error processing job listing: {e}")
                    errors.append(f"Error processing job: {str(e)}")
                
                # Add a delay between processing each job listing
                sleep_random_interval(15, 30)  # Reduced delay for API usage

            logger.info(f"Bot finished. Applied to {applied_count} jobs.")
            
            return {
                "applications_submitted": applied_count,
                "total_jobs_processed": total_jobs_processed,
                "errors": errors
            }

        except Exception as e:
            logger.critical(f"An unrecoverable error occurred: {e}", exc_info=True)
            errors.append(f"Unrecoverable error: {str(e)}")
            if hasattr(self, 'browser_service'):
                self.browser_service.take_screenshot("fatal_error.png")
            return {"applications_submitted": applied_count, "total_jobs_processed": total_jobs_processed, "errors": errors}
        finally:
            # Restore original environment variables
            try:
                if original_email:
                    os.environ['LINKEDIN_EMAIL'] = original_email
                elif 'LINKEDIN_EMAIL' in os.environ:
                    del os.environ['LINKEDIN_EMAIL']
                    
                if original_password:
                    os.environ['LINKEDIN_PASSWORD'] = original_password
                elif 'LINKEDIN_PASSWORD' in os.environ:
                    del os.environ['LINKEDIN_PASSWORD']
                    
                if original_api_key:
                    os.environ['GOOGLE_API_KEY'] = original_api_key
                elif 'GOOGLE_API_KEY' in os.environ:
                    del os.environ['GOOGLE_API_KEY']
            except Exception as e:
                logger.error(f"Error restoring environment variables: {e}")
            
            # Clean up browser
            try:
                if hasattr(self, 'browser_service') and self.browser_service:
                    self.browser_service.quit_driver()
            except Exception as e:
                logger.error(f"Error quitting browser: {e}")
            
            # Save application history
            try:
                if hasattr(self, 'data_service') and self.data_service:
                    self.data_service.save_application_history()
            except Exception as e:
                logger.error(f"Error saving application history: {e}")
                
            logger.info("Bot execution finished.")