from pydantic import BaseModel, validator
from typing import List, Optional
from datetime import datetime

class PersonalInfo(BaseModel):
    name: str
    email: str
    phone: str
    location: str
    linkedin: Optional[str] = None
    website: Optional[str] = None
    
    @validator('email')
    def validate_email(cls, v):
        if '@' not in v or len(v) < 5:
            raise ValueError('Invalid email format')
        return v
    
    @validator('name')
    def validate_name(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Name must be at least 2 characters')
        return v.strip()

class Experience(BaseModel):
    company: str
    title: str
    duration: str
    description: str
    
    @validator('company', 'title')
    def validate_required_fields(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Field must be at least 2 characters')
        return v.strip()

class Education(BaseModel):
    institution: str
    degree: str
    graduation_year: str
    
    @validator('institution', 'degree')
    def validate_required_fields(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Field must be at least 2 characters')
        return v.strip()

class JobPreferences(BaseModel):
    willing_to_relocate: bool = True
    remote_work: bool = True
    salary_range: Optional[str] = None
    visa_sponsorship_required: bool = False

class UserProfileRequest(BaseModel):
    personal_info: PersonalInfo
    experience: List[Experience]
    education: List[Education]
    skills: List[str]
    preferences: JobPreferences
    linkedin_email: str
    linkedin_password: str
    google_api_key: Optional[str] = None
    
    @validator('linkedin_email')
    def validate_linkedin_email(cls, v):
        if '@' not in v or len(v) < 5:
            raise ValueError('Invalid LinkedIn email format')
        return v
    
    @validator('linkedin_password')
    def validate_linkedin_password(cls, v):
        if len(v) < 6:
            raise ValueError('LinkedIn password must be at least 6 characters')
        return v
    
    @validator('skills')
    def validate_skills(cls, v):
        if len(v) == 0:
            raise ValueError('At least one skill must be provided')
        return [skill.strip() for skill in v if skill.strip()]

class JobSearchRequest(BaseModel):
    job_title: str
    job_location: str
    max_applications: int = 10
    user_profile: UserProfileRequest
    
    @validator('job_title', 'job_location')
    def validate_job_fields(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Job title and location must be at least 2 characters')
        return v.strip()
    
    @validator('max_applications')
    def validate_max_applications(cls, v):
        if v < 1 or v > 50:
            raise ValueError('Maximum applications must be between 1 and 50')
        return v

class JobApplicationResponse(BaseModel):
    job_id: str
    status: str
    message: str
    timestamp: datetime

class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    applications_submitted: int
    total_applications: int
    current_step: str
    errors: List[str] = []
    started_at: datetime
    completed_at: Optional[datetime] = None

# New CV Upload Models
class CVUploadRequest(BaseModel):
    job_title: str
    job_location: str
    max_applications: int = 10
    linkedin_email: str
    linkedin_password: str
    google_api_key: Optional[str] = None
    
    @validator('job_title', 'job_location')
    def validate_job_fields(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Job title and location must be at least 2 characters')
        return v.strip()
    
    @validator('linkedin_email')
    def validate_linkedin_email(cls, v):
        if '@' not in v or len(v) < 5:
            raise ValueError('Invalid LinkedIn email format')
        return v
    
    @validator('linkedin_password')
    def validate_linkedin_password(cls, v):
        if len(v) < 6:
            raise ValueError('LinkedIn password must be at least 6 characters')
        return v
    
    @validator('max_applications')
    def validate_max_applications(cls, v):
        if v < 1 or v > 50:
            raise ValueError('Maximum applications must be between 1 and 50')
        return v

class CVParseResponse(BaseModel):
    success: bool
    message: str
    parsed_data: Optional[dict] = None
    errors: List[str] = []

class CVJobApplicationRequest(BaseModel):
    job_title: str
    job_location: str
    max_applications: int = 10
    linkedin_email: str
    linkedin_password: str
    google_api_key: Optional[str] = None
    # The CV file will be uploaded separately via multipart/form-data 