#!/usr/bin/env python3
"""
Example script showing how to use the LinkedIn Job Application Bot API
"""

import requests
import json
import time

# API base URL
API_BASE_URL = "http://localhost:8000"

def example_job_application():
    """Example of how to submit a job application request"""
    
    # Example user data - replace with real data
    job_request = {
        "job_title": "Python Developer",
        "job_location": "San Francisco, CA",
        "max_applications": 5,
        "user_profile": {
            "personal_info": {
                "name": "John Doe",
                "email": "john.doe@example.com",
                "phone": "+1234567890",
                "location": "San Francisco, CA",
                "linkedin": "https://linkedin.com/in/johndoe",
                "website": "https://johndoe.com"
            },
            "experience": [
                {
                    "company": "Tech Corp",
                    "title": "Senior Python Developer",
                    "duration": "2020-Present",
                    "description": "Led development of microservices architecture using Python and FastAPI"
                },
                {
                    "company": "StartupXYZ",
                    "title": "Software Engineer",
                    "duration": "2018-2020",
                    "description": "Developed web applications using Django and React"
                }
            ],
            "education": [
                {
                    "institution": "University of Technology",
                    "degree": "Bachelor of Science in Computer Science",
                    "graduation_year": "2018"
                }
            ],
            "skills": ["Python", "FastAPI", "Django", "React", "PostgreSQL", "AWS"],
            "preferences": {
                "willing_to_relocate": True,
                "remote_work": True,
                "salary_range": "$120,000 - $150,000",
                "visa_sponsorship_required": False
            },
            "linkedin_email": "pukar.chessdream@gmail.com",  # Replace with real email
            "linkedin_password": "Ai~/#*C3c'h2_V!",         # Replace with real password
            "google_api_key": "AIzaSyD-9tS6d-Xf7qy1Nq6J8jdXc_6R_HjI60"               # Optional, replace with real key
        }
    }   
    
    print("Starting job application process...")
    print(f"Job Title: {job_request['job_title']}")
    print(f"Location: {job_request['job_location']}")
    print(f"Max Applications: {job_request['max_applications']}")
    
    try:
        # Start job application
        response = requests.post(f"{API_BASE_URL}/apply-jobs", json=job_request)
        
        if response.status_code == 200:
            result = response.json()
            job_id = result["job_id"]
            print(f"✅ Job application started successfully!")
            print(f"Job ID: {job_id}")
            print(f"Status: {result['status']}")
            
            # Monitor progress
            print("\nMonitoring progress...")
            monitor_job_progress(job_id)
            
        else:
            print(f"❌ Error starting job application: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API server. Make sure it's running at http://localhost:8000")
    except Exception as e:
        print(f"❌ Error: {e}")

def monitor_job_progress(job_id):
    """Monitor the progress of a job application"""
    
    while True:
        try:
            response = requests.get(f"{API_BASE_URL}/status/{job_id}")
            
            if response.status_code == 200:
                status = response.json()
                print(f"\nStatus: {status['status']}")
                print(f"Current Step: {status['current_step']}")
                print(f"Applications Submitted: {status['applications_submitted']}/{status['total_applications']}")
                
                if status['errors']:
                    print(f"Errors: {status['errors']}")
                
                if status['status'] in ['completed', 'failed', 'cancelled']:
                    print(f"\n✅ Job finished with status: {status['status']}")
                    if status['completed_at']:
                        print(f"Completed at: {status['completed_at']}")
                    break
                    
                # Wait before checking again
                print("Waiting 30 seconds before next check...")
                time.sleep(30)
                
            else:
                print(f"Error checking status: {response.status_code}")
                break
                
        except KeyboardInterrupt:
            print("\n⏹️ Monitoring stopped by user")
            break
        except Exception as e:
            print(f"Error monitoring progress: {e}")
            break

def check_api_health():
    """Check if the API server is running"""
    try:
        response = requests.get(f"{API_BASE_URL}/")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ API Server is running: {result['message']}")
            return True
        else:
            print(f"❌ API Server returned error: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API server. Make sure it's running at http://localhost:8000")
        return False

def list_jobs():
    """List all jobs in the system"""
    try:
        response = requests.get(f"{API_BASE_URL}/jobs")
        if response.status_code == 200:
            result = response.json()
            jobs = result.get('jobs', [])
            if jobs:
                print(f"\n📋 Found {len(jobs)} jobs:")
                for job in jobs:
                    print(f"  Job ID: {job['job_id']}")
                    print(f"  Status: {job['status']}")
                    print(f"  Started: {job['started_at']}")
                    if job['completed_at']:
                        print(f"  Completed: {job['completed_at']}")
                    print("  ---")
            else:
                print("📋 No jobs found")
        else:
            print(f"Error listing jobs: {response.status_code}")
    except Exception as e:
        print(f"Error listing jobs: {e}")

if __name__ == "__main__":
    print("LinkedIn Job Application Bot - API Example")
    print("=" * 50)
    
    # Check if API is running
    if not check_api_health():
        print("\nPlease start the API server first by running:")
        print("python run_server.py")
        exit(1)
    
    print("\nChoose an option:")
    print("1. Start new job application")
    print("2. List all jobs")
    print("3. Monitor specific job (enter job ID)")
    
    choice = input("\nEnter your choice (1-3): ").strip()
    
    if choice == "1":
        print("\n⚠️  IMPORTANT: Please update the credentials in this script before running!")
        print("Edit example_request.py and replace:")
        print("- linkedin_email")
        print("- linkedin_password") 
        print("- google_api_key (optional)")
        
        confirm = input("\nHave you updated the credentials? (y/N): ").strip().lower()
        if confirm == 'y':
            example_job_application()
        else:
            print("Please update the credentials first.")
            
    elif choice == "2":
        list_jobs()
        
    elif choice == "3":
        job_id = input("Enter job ID: ").strip()
        if job_id:
            monitor_job_progress(job_id)
        else:
            print("Invalid job ID")
            
    else:
        print("Invalid choice") 