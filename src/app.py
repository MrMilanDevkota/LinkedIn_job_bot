
import uuid
from datetime import datetime
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware

from src.api_models import (
    CVParseResponse,
    CVUploadRequest,
    CVJobApplicationRequest,
    JobSearchRequest,
    JobApplicationResponse,
    JobStatusResponse,
    UserProfileRequest,
    PersonalInfo,
)
from src.services.job_runner_service import JobRunnerService
from src.services.cv_parser_service import CVParserService
from src.utils.helpers import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="LinkedIn Job Application Bot API",
    description="Backend service for automated LinkedIn job applications",
    version="1.0.0"
)

# Add CORS middleware (configure properly in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080"],  # Add your frontend URLs
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

# In-memory job tracking (use Redis/DB in production)
job_tracker: Dict[str, Dict] = {}
job_runner_service = JobRunnerService()
cv_parser_service = CVParserService()

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "LinkedIn Job Application Bot API", 
        "status": "running",
        "version": "1.0.0"
    }

@app.post("/apply-jobs", response_model=JobApplicationResponse)
async def start_job_application(request: JobSearchRequest, background_tasks: BackgroundTasks):
    """
    Start a new job application process with user-provided data
    """
    try:
        job_id = str(uuid.uuid4())
        
        # Initialize job tracking
        job_tracker[job_id] = {
            "status": "started",
            "applications_submitted": 0,
            "total_applications": 0,
            "current_step": "initializing",
            "errors": [],
            "started_at": datetime.now(),
            "completed_at": None,
            "request_data": request.dict()
        }
        
        # Start job in background
        background_tasks.add_task(run_job_application, job_id, request)
        
        logger.info(f"Started job application process with ID: {job_id}")
        
        return JobApplicationResponse(
            job_id=job_id,
            status="started",
            message="Job application process started successfully",
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error starting job application: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """
    Get the current status of a job application process
    """
    if job_id not in job_tracker:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job_info = job_tracker[job_id]
    
    return JobStatusResponse(
        job_id=job_id,
        status=job_info["status"],
        applications_submitted=job_info["applications_submitted"],
        total_applications=job_info["total_applications"],
        current_step=job_info["current_step"],
        errors=job_info["errors"],
        started_at=job_info["started_at"],
        completed_at=job_info["completed_at"]
    )

@app.get("/jobs")
async def list_jobs():
    """
    List all job application processes
    """
    return {
        "jobs": [
            {
                "job_id": job_id,
                "status": info["status"],
                "started_at": info["started_at"],
                "completed_at": info["completed_at"]
            }
            for job_id, info in job_tracker.items()
        ]
    }

@app.delete("/jobs/{job_id}")
async def cancel_job(job_id: str):
    """
    Cancel a running job (if possible)
    """
    if job_id not in job_tracker:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job_info = job_tracker[job_id]
    if job_info["status"] in ["completed", "failed", "cancelled"]:
        raise HTTPException(status_code=400, detail="Job is already finished")
    
    job_info["status"] = "cancelled"
    job_info["completed_at"] = datetime.now()
    
    return {"message": "Job cancelled successfully"}

@app.post("/parse-cv", response_model=CVParseResponse)
async def parse_cv(cv_file: UploadFile = File(...)):
    """
    Parse a CV file and extract structured information
    """
    try:
        # File validation
        if not cv_file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        # Validate file format
        if not cv_parser_service.is_supported_format(cv_file.filename):
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format. Supported formats: {cv_parser_service.supported_formats}"
            )
        
        # Read file content
        file_content = await cv_file.read()
        
        # Validate file size (max 10MB)
        MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="File too large. Maximum size: 10MB")
        
        if not file_content:
            raise HTTPException(status_code=400, detail="Empty file uploaded")
        
        # Basic file content validation
        if len(file_content) < 100:  # Too small to be a meaningful CV
            raise HTTPException(status_code=400, detail="File appears to be too small to contain meaningful CV data")
        
        # Parse CV
        parsed_data = cv_parser_service.parse_cv_file(file_content, cv_file.filename)
        
        logger.info(f"Successfully parsed CV: {cv_file.filename}")
        
        return CVParseResponse(
            success=True,
            message=f"CV parsed successfully: {cv_file.filename}",
            parsed_data=parsed_data,
            errors=[]
        )
        
    except ValueError as e:
        logger.error(f"Validation error parsing CV: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error parsing CV: {e}")
        raise HTTPException(status_code=500, detail="Internal error parsing CV")

@app.post("/apply-jobs-with-cv", response_model=JobApplicationResponse)
async def start_job_application_with_cv(
    background_tasks: BackgroundTasks,
    cv_file: UploadFile = File(...),
    job_title: str = Form(...),
    job_location: str = Form(...),
    max_applications: int = Form(10),
    linkedin_email: str = Form(...),
    linkedin_password: str = Form(...),
    google_api_key: Optional[str] = Form(None)
):
    """
    Upload CV and start job application process
    """
    try:
        job_id = str(uuid.uuid4())
        
        # File validation
        if not cv_file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        # Validate file format
        if not cv_parser_service.is_supported_format(cv_file.filename):
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format. Supported formats: {cv_parser_service.supported_formats}"
            )
        
        # Input validation for form data
        if len(job_title.strip()) < 2:
            raise HTTPException(status_code=400, detail="Job title must be at least 2 characters")
        if len(job_location.strip()) < 2:
            raise HTTPException(status_code=400, detail="Job location must be at least 2 characters")
        if max_applications < 1 or max_applications > 50:
            raise HTTPException(status_code=400, detail="Maximum applications must be between 1 and 50")
        if '@' not in linkedin_email or len(linkedin_email) < 5:
            raise HTTPException(status_code=400, detail="Invalid LinkedIn email format")
        if len(linkedin_password) < 6:
            raise HTTPException(status_code=400, detail="LinkedIn password must be at least 6 characters")
        
        # Read and validate CV file
        file_content = await cv_file.read()
        
        # Validate file size (max 10MB)
        MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="File too large. Maximum size: 10MB")
        
        if not file_content:
            raise HTTPException(status_code=400, detail="Empty file uploaded")
        
        # Basic file content validation
        if len(file_content) < 100:
            raise HTTPException(status_code=400, detail="File appears to be too small to contain meaningful CV data")
        
        logger.info(f"Starting job application with CV: {cv_file.filename} for job_id: {job_id}")
        
        # Initialize job tracking
        job_tracker[job_id] = {
            "status": "started",
            "applications_submitted": 0,
            "total_applications": 0,
            "current_step": "parsing_cv",
            "errors": [],
            "started_at": datetime.now(),
            "completed_at": None,
            "cv_filename": cv_file.filename
        }
        
        # Start job in background with CV parsing
        background_tasks.add_task(
            run_job_application_with_cv, 
            job_id, 
            file_content, 
            cv_file.filename,
            job_title,
            job_location,
            max_applications,
            linkedin_email,
            linkedin_password,
            google_api_key
        )
        
        logger.info(f"Started job application process with CV for job_id: {job_id}")
        
        return JobApplicationResponse(
            job_id=job_id,
            status="started",
            message=f"Job application process started with CV: {cv_file.filename}",
            timestamp=datetime.now()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting job application with CV: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def run_job_application(job_id: str, request: JobSearchRequest):
    """
    Background task to run the job application process
    """
    try:
        logger.info(f"Starting job application for job_id: {job_id}")
        job_tracker[job_id]["current_step"] = "running"
        
        # Run the job application process
        result = job_runner_service.run_job_application(job_id, request, job_tracker)
        
        # Update final status
        job_tracker[job_id]["status"] = "completed"
        job_tracker[job_id]["current_step"] = "finished"
        job_tracker[job_id]["completed_at"] = datetime.now()
        
        logger.info(f"Job application completed for job_id: {job_id}")
        
    except Exception as e:
        logger.error(f"Job application failed for job_id {job_id}: {e}")
        job_tracker[job_id]["status"] = "failed"
        job_tracker[job_id]["errors"].append(str(e))
        job_tracker[job_id]["completed_at"] = datetime.now()

def run_job_application_with_cv(
    job_id: str, 
    file_content: bytes, 
    filename: str,
    job_title: str,
    job_location: str,
    max_applications: int,
    linkedin_email: str,
    linkedin_password: str,
    google_api_key: Optional[str] = None
):
    """
    Background task to run job application process with CV parsing
    """
    try:
        logger.info(f"Starting job application with CV for job_id: {job_id}")
        
        # Step 1: Parse CV
        job_tracker[job_id]["current_step"] = "parsing_cv"
        
        parsed_cv_data = cv_parser_service.parse_cv_file(file_content, filename)
        user_profile = cv_parser_service.convert_to_user_profile(parsed_cv_data)
        
        logger.info(f"CV parsed successfully for job_id: {job_id}")
        
        # Step 2: Create job search request from parsed data
        job_tracker[job_id]["current_step"] = "preparing_application"
        
        # Create the API request structure
        from src.api_models import UserProfileRequest, PersonalInfo, Experience, Education, JobPreferences
        
        # Convert parsed data to API models
        personal_info = PersonalInfo(
            name=user_profile.personal_info.get('name', ''),
            email=user_profile.personal_info.get('email', ''),
            phone=user_profile.personal_info.get('phone', ''),
            location=user_profile.personal_info.get('location', ''),
            linkedin=user_profile.personal_info.get('linkedin'),
            website=user_profile.personal_info.get('website')
        )
        
        experience_list = []
        for exp in user_profile.work_experience:
            experience_list.append(Experience(
                company=exp.get('company', ''),
                title=exp.get('title', ''),
                duration=exp.get('duration', ''),
                description=exp.get('description', '')
            ))
        
        education_list = []
        for edu in user_profile.education:
            education_list.append(Education(
                institution=edu.get('institution', ''),
                degree=edu.get('degree', ''),
                graduation_year=str(edu.get('graduation_year', ''))
            ))
        
        preferences = JobPreferences(
            willing_to_relocate=user_profile.preferences.get('willing_to_relocate', True),
            remote_work=user_profile.preferences.get('remote_work', True),
            salary_range=user_profile.preferences.get('salary_range'),
            visa_sponsorship_required=user_profile.preferences.get('visa_sponsorship_required', False)
        )
        
        user_profile_request = UserProfileRequest(
            personal_info=personal_info,
            experience=experience_list,
            education=education_list,
            skills=user_profile.skills,
            preferences=preferences,
            linkedin_email=linkedin_email,
            linkedin_password=linkedin_password,
            google_api_key=google_api_key
        )
        
        job_search_request = JobSearchRequest(
            job_title=job_title,
            job_location=job_location,
            max_applications=max_applications,
            user_profile=user_profile_request
        )
        
        # Step 3: Run the job application process
        job_tracker[job_id]["current_step"] = "running_applications"
        
        result = job_runner_service.run_job_application(job_id, job_search_request, job_tracker)
        
        # Update final status
        job_tracker[job_id]["status"] = "completed"
        job_tracker[job_id]["current_step"] = "completed"
        job_tracker[job_id]["completed_at"] = datetime.now()
        
        logger.info(f"Job application with CV completed for job_id: {job_id}")
        
    except Exception as e:
        logger.error(f"Job application with CV failed for job_id {job_id}: {e}")
        job_tracker[job_id]["status"] = "failed"
        job_tracker[job_id]["errors"].append(str(e))
        job_tracker[job_id]["completed_at"] = datetime.now()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 