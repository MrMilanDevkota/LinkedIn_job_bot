import os
import json
import pickle
from datetime import datetime
from src.utils.config import Config
from src.utils.helpers import get_logger
from src.models.user_profile_model import UserProfile
from src.models.application_model import Application

logger = get_logger(__name__)

class DataService:
    def __init__(self):
        self.application_history_file = os.path.join(Config.DATA_DIR, 'application_history.json')
        self.application_history = self._load_application_history()
        self.user_profile = None  # Can be set dynamically for API usage

    def _load_application_history(self) -> list:
        """Loads application history from a JSON file."""
        if os.path.exists(self.application_history_file):
            try:
                with open(self.application_history_file, 'r') as f:
                    data = json.load(f)
                    return [Application.from_dict(app_data) for app_data in data]
            except json.JSONDecodeError as e:
                logger.error(f"Error decoding application history JSON: {e}")
                return []
        return []

    def save_application_history(self):
        """Saves current application history to a JSON file."""
        try:
            with open(self.application_history_file, 'w') as f:
                json.dump([app.to_dict() for app in self.application_history], f, indent=4)
            logger.info("Application history saved successfully.")
        except Exception as e:
            logger.error(f"Error saving application history: {e}")

    def add_application_to_history(self, application: Application):
        """Adds a new application to the history and saves it."""
        self.application_history.append(application)
        self.save_application_history()

    def load_user_profile(self) -> UserProfile:
        """
        Loads user profile data. If a user profile is set dynamically (for API usage),
        return that. Otherwise, load from the resume_data.json.example template.
        If the file doesn't exist, it creates a template and prompts the user to fill it.
        """
        # Return dynamically set user profile if available
        if self.user_profile is not None:
            logger.info("Using dynamically set user profile.")
            return self.user_profile
            
        try:
            if not os.path.exists(Config.RESUME_DATA_FILE):
                logger.warning(f"Resume data file not found at {Config.RESUME_DATA_FILE}. Creating a template.")
                self._create_resume_data_template()

            with open(Config.RESUME_DATA_FILE, 'r') as file:
                data = json.load(file)
                user_profile = UserProfile(
                    personal_info=data.get("personal_info", {}),
                    education=data.get("education", []),
                    work_experience=data.get("work_experience", []),
                    skills=data.get("skills", []),
                    preferences=data.get("preferences", {}),
                    questions=data.get("questions", {})
                )
                logger.info("User profile loaded successfully from file.")
                return user_profile
        except Exception as e:
            logger.error(f"Error loading user profile data: {e}")
            raise

    def _create_resume_data_template(self):
        """Creates a basic resume data template."""
        resume_data = {
            "personal_info": {
                "name": "Your Name",
                "email": Config.LINKEDIN_EMAIL or "your_email@example.com",
                "phone": Config.PHONE_NUMBER or "+1234567890",
                "location": "Your Address, City, State",
                "linkedin": f"https://www.linkedin.com/in/your-profile",
                "website": Config.USER_WEBSITE or "https://yourwebsite.com"
            },
            "experience": [
                {
                    "company": "Your Last Company",
                    "title": "Your Title",
                    "location": "City, State",
                    "start_date": "MM/YYYY",
                    "end_date": "MM/YYYY",
                    "description": "Brief description of your role"
                }
            ],
            "education": [
                {
                    "institution": "Your University",
                    "degree": "Your Degree",
                    "field_of_study": "Your Field",
                    "start_date": "MM/YYYY",
                    "end_date": "MM/YYYY",
                    "gpa": "4.0"
                }
            ],
            "skills": ["Skill 1", "Skill 2", "Skill 3"],
            "certifications": ["Certification 1", "Certification 2"],
            "languages": ["English"],
            "questions": {
                "years_of_experience": "3",
                "willing_to_relocate": "Yes",
                "willing_to_travel": "Yes",
                "preferred_work_setting": "Hybrid",
                "salary_expectation": "$80,000 - $100,000",
                "preferred_start_date": "As soon as possible",
                "visa_sponsorship_required": "No",
                "cleared_security_clearance": "No"
            }
        }

        os.makedirs(os.path.dirname(Config.RESUME_DATA_FILE), exist_ok=True)
        with open(Config.RESUME_DATA_FILE, 'w') as file:
            json.dump(resume_data, file, indent=4)
        logger.info(f"Created template resume data file at {Config.RESUME_DATA_FILE}. Please update with your information.")

    def get_application_count(self) -> int:
        """Returns the number of applications in history."""
        return len(self.application_history)

    def has_applied_to_job(self, job_id: str) -> bool:
        """Checks if a job with the given ID has already been applied to."""
        return any(app.job.job_id == job_id and app.status == "Submitted" for app in self.application_history)