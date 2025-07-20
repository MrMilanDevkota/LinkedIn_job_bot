import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # LinkedIn Credentials
    LINKEDIN_EMAIL = os.getenv('LINKEDIN_EMAIL')
    LINKEDIN_PASSWORD = os.getenv('LINKEDIN_PASSWORD')

    # LLM Configuration
    GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')

    # Job Search Parameters
    JOB_TITLE = os.getenv('JOB_TITLE')
    JOB_LOCATION = os.getenv('JOB_LOCATION')
    MAX_APPLICATIONS = int(os.getenv('MAX_APPLICATIONS', '10'))

    # User Specific Data
    RESUME_PATH = os.getenv('RESUME_PATH', '')  # Path to your resume file
    PHONE_NUMBER = os.getenv('PHONE_NUMBER', '')  # Your phone number
    USER_WEBSITE = os.getenv('USER_WEBSITE', '')  # Your personal website

    # Application Settings
    DELAY_BETWEEN_APPLICATIONS = int(os.getenv('DELAY_BETWEEN_APPLICATIONS', '30'))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    HEADLESS_MODE = os.getenv('HEADLESS_MODE', 'false').lower() == 'true'

    # File Paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    COOKIES_DIR = os.path.join(DATA_DIR, 'cookies')
    RESUMES_DIR = os.path.join(DATA_DIR, 'resumes')
    LOGS_DIR = os.path.join(DATA_DIR, 'logs')
    
    COOKIES_FILE = os.path.join(COOKIES_DIR, 'linkedin_cookies.pkl')
    RESUME_DATA_FILE = os.path.join(BASE_DIR, 'config', 'resume_data.json.example') # Use example as template

    LINKEDIN_BASE_URL = os.getenv('LINKEDIN_BASE_URL', "https://www.linkedin.com")
    LINKEDIN_LOGIN_URL = os.getenv('LINKEDIN_LOGIN_URL', "https://www.linkedin.com/login")
    LINKEDIN_FEED_URL = os.getenv('LINKEDIN_FEED_URL', "https://www.linkedin.com/feed")
    LINKEDIN_JOBS_URL = os.getenv('LINKEDIN_JOBS_URL', "https://www.linkedin.com/jobs")
    # Ensure directories exist
    os.makedirs(COOKIES_DIR, exist_ok=True)
    os.makedirs(RESUMES_DIR, exist_ok=True)
    os.makedirs(LOGS_DIR, exist_ok=True)

    # Logging Configuration (basic, can be expanded)
    LOG_FILE = os.path.join(LOGS_DIR, 'bot_activity.log')