"""
Application Constants

Defines constants used throughout the application
"""

# LinkedIn URLs
LINKEDIN_BASE_URL = "https://www.linkedin.com"
LINKEDIN_LOGIN_URL = "https://www.linkedin.com/login"
LINKEDIN_JOBS_URL = "https://www.linkedin.com/jobs/"
LINKEDIN_JOBS_SEARCH_URL = "https://www.linkedin.com/jobs/search/"

# Selectors
LOGIN_EMAIL_SELECTOR = "#username"
LOGIN_PASSWORD_SELECTOR = "#password"
LOGIN_SUBMIT_SELECTOR = ".login__form_action_container button"

# Job Search Selectors
JOBS_SEARCH_BOX_SELECTOR = ".jobs-search-box__text-input"
LOCATION_SEARCH_BOX_SELECTOR = ".jobs-search-box__text-input--location"
EASY_APPLY_FILTER_SELECTOR = "[data-test-filter='easyApply']"
JOBS_LIST_SELECTOR = ".jobs-search__results-list"
JOB_CARD_SELECTOR = ".job-card-container"

# Application Selectors
EASY_APPLY_BUTTON_SELECTOR = ".jobs-s-apply button"
APPLICATION_FORM_SELECTOR = ".jobs-easy-apply-content"
NEXT_BUTTON_SELECTOR = "button[aria-label='Continue to next step']"
SUBMIT_BUTTON_SELECTOR = "button[aria-label='Submit application']"

# Form Field Types
FORM_FIELD_TYPES = {
    'TEXT': 'text',
    'EMAIL': 'email',
    'PHONE': 'tel',
    'TEXTAREA': 'textarea',
    'SELECT': 'select',
    'RADIO': 'radio',
    'CHECKBOX': 'checkbox',
    'FILE': 'file'
}

# Application Status
APPLICATION_STATUS = {
    'PENDING': 'pending',
    'SUBMITTED': 'submitted',
    'ERROR': 'error',
    'SKIPPED': 'skipped',
    'DUPLICATE': 'duplicate'
}

# Timeouts and Delays
DEFAULT_TIMEOUT = 10
MAX_WAIT_TIME = 30
MIN_DELAY = 1
MAX_DELAY = 5
LONG_DELAY = 10

# File Extensions
ALLOWED_RESUME_EXTENSIONS = ['.pdf', '.doc', '.docx']
LOG_FILE_EXTENSION = '.log'
CONFIG_FILE_EXTENSION = '.json'

# Error Messages
ERROR_MESSAGES = {
    'LOGIN_FAILED': 'Failed to login to LinkedIn',
    'CAPTCHA_DETECTED': 'CAPTCHA detected, manual intervention required',
    'ELEMENT_NOT_FOUND': 'Required element not found on page',
    'FORM_SUBMISSION_FAILED': 'Failed to submit application form',
    'MAX_RETRIES_EXCEEDED': 'Maximum retry attempts exceeded'
} 