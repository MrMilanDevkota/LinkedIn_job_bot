import os
import tempfile
import json
from typing import Dict, Any
from src.api_models import JobSearchRequest
from src.controllers.main_controller import MainController
from src.models.user_profile_model import UserProfile
from src.utils.helpers import get_logger

logger = get_logger(__name__)

class JobRunnerService:
    """Service to handle running job applications with dynamic user data"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def run_job_application(self, job_id: str, request: JobSearchRequest, job_tracker: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run the job application process with dynamic user data
        
        Args:
            job_id: Unique identifier for this job
            request: Job search request containing user data and preferences
            job_tracker: Dictionary to track job progress
            
        Returns:
            Dictionary with job results
        """
        try:
            self.logger.info(f"Starting job application process for job_id: {job_id}")
            
            # Update job status
            job_tracker[job_id]["current_step"] = "preparing_data"
            
            # Convert API request to internal data structures
            user_profile = self._convert_to_user_profile(request.user_profile)
            
            # Set up temporary environment variables for this job
            temp_env = self._setup_temp_environment(request, user_profile)
            
            job_tracker[job_id]["current_step"] = "initializing_bot"
            
            # Create and configure main controller
            main_controller = MainController()
            
            # Override user profile in data service
            main_controller.data_service.user_profile = user_profile
            
            # Update job tracker callback for progress reporting
            main_controller.set_progress_callback(
                lambda step, progress: self._update_job_progress(job_id, job_tracker, step, progress)
            )
            
            job_tracker[job_id]["current_step"] = "running_bot"
            
            # Run the job application process
            result = main_controller.run_with_params(
                job_title=request.job_title,
                job_location=request.job_location,
                max_applications=request.max_applications,
                linkedin_email=request.user_profile.linkedin_email,
                linkedin_password=request.user_profile.linkedin_password,
                google_api_key=request.user_profile.google_api_key
            )
            
            job_tracker[job_id]["current_step"] = "completed"
            
            self.logger.info(f"Job application process completed for job_id: {job_id}")
            
            return {
                "success": True,
                "applications_submitted": result.get("applications_submitted", 0),
                "total_jobs_processed": result.get("total_jobs_processed", 0),
                "errors": result.get("errors", [])
            }
            
        except Exception as e:
            self.logger.error(f"Error in job application process for job_id {job_id}: {e}")
            job_tracker[job_id]["errors"].append(str(e))
            raise e
        
        finally:
            # Clean up temporary environment if needed
            self._cleanup_temp_environment(temp_env)
    
    def _convert_to_user_profile(self, user_profile_request) -> UserProfile:
        """Convert API user profile request to internal UserProfile model"""
        
        # Convert personal info
        personal_info = {
            "name": user_profile_request.personal_info.name,
            "email": user_profile_request.personal_info.email,
            "phone": user_profile_request.personal_info.phone,
            "location": user_profile_request.personal_info.location,
            "linkedin": user_profile_request.personal_info.linkedin,
            "website": user_profile_request.personal_info.website
        }
        
        # Convert experience
        work_experience = []
        for exp in user_profile_request.experience:
            work_experience.append({
                "company": exp.company,
                "title": exp.title,
                "duration": exp.duration,
                "description": exp.description
            })
        
        # Convert education
        education = []
        for edu in user_profile_request.education:
            education.append({
                "institution": edu.institution,
                "degree": edu.degree,
                "graduation_year": edu.graduation_year
            })
        
        # Convert preferences
        preferences = {
            "willing_to_relocate": user_profile_request.preferences.willing_to_relocate,
            "remote_work": user_profile_request.preferences.remote_work,
            "salary_range": user_profile_request.preferences.salary_range,
            "visa_sponsorship_required": user_profile_request.preferences.visa_sponsorship_required
        }
        
        return UserProfile(
            personal_info=personal_info,
            education=education,
            work_experience=work_experience,
            skills=user_profile_request.skills,
            preferences=preferences
        )
    
    def _setup_temp_environment(self, request: JobSearchRequest, user_profile: UserProfile) -> Dict[str, str]:
        """Set up temporary environment variables for this job"""
        temp_env = {}
        
        # Store original values if they exist
        env_vars_to_set = {
            'JOB_TITLE': request.job_title,
            'JOB_LOCATION': request.job_location,
            'MAX_APPLICATIONS': str(request.max_applications),
            'LINKEDIN_EMAIL': request.user_profile.linkedin_email,
            'LINKEDIN_PASSWORD': request.user_profile.linkedin_password,
        }
        
        if request.user_profile.google_api_key:
            env_vars_to_set['GOOGLE_API_KEY'] = request.user_profile.google_api_key
        
        for key, value in env_vars_to_set.items():
            temp_env[key] = os.environ.get(key)  # Store original
            os.environ[key] = value  # Set new value
        
        return temp_env
    
    def _cleanup_temp_environment(self, temp_env: Dict[str, str]):
        """Restore original environment variables"""
        for key, original_value in temp_env.items():
            if original_value is not None:
                os.environ[key] = original_value
            elif key in os.environ:
                del os.environ[key]
    
    def _update_job_progress(self, job_id: str, job_tracker: Dict[str, Any], step: str, progress: Dict[str, Any]):
        """Update job progress in the tracker"""
        job_tracker[job_id]["current_step"] = step
        if "applications_submitted" in progress:
            job_tracker[job_id]["applications_submitted"] = progress["applications_submitted"]
        if "total_applications" in progress:
            job_tracker[job_id]["total_applications"] = progress["total_applications"] 