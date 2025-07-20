#!/usr/bin/env python3
"""
Example script showing how to use the LinkedIn Job Application Bot CV Upload API
"""

import requests
import json
import time
import os
from pathlib import Path

# API base URL
API_BASE_URL = "http://localhost:8000"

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

def example_cv_parsing_only():
    """Example of parsing a CV without applying for jobs"""
    print("\n📄 Example: CV Parsing Only")
    print("=" * 50)
    
    # You need to have a CV file in your system
    cv_file_path = input("Enter path to your CV file (PDF, DOCX, or TXT): ").strip()
    
    if not os.path.exists(cv_file_path):
        print(f"❌ File not found: {cv_file_path}")
        return
    
    try:
        with open(cv_file_path, 'rb') as cv_file:
            files = {'cv_file': cv_file}
            
            print(f"🔄 Parsing CV: {os.path.basename(cv_file_path)}")
            response = requests.post(f"{API_BASE_URL}/parse-cv", files=files)
        
        if response.status_code == 200:
            result = response.json()
            print("✅ CV parsed successfully!")
            print("\n📊 Parsed Data:")
            print(json.dumps(result['parsed_data'], indent=2))
            return result['parsed_data']
        else:
            print(f"❌ Error parsing CV: {response.status_code}")
            print(response.json())
            return None
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def example_job_application_with_cv():
    """Example of applying for jobs with CV upload"""
    print("\n🚀 Example: Job Application with CV Upload")
    print("=" * 50)
    
    # Get CV file path
    cv_file_path = input("Enter path to your CV file (PDF, DOCX, or TXT): ").strip()
    
    if not os.path.exists(cv_file_path):
        print(f"❌ File not found: {cv_file_path}")
        return
    
    # Get job application parameters
    print("\nPlease provide job application details:")
    job_title = input("Job title (e.g., 'Python Developer'): ").strip() or "Python Developer"
    job_location = input("Job location (e.g., 'San Francisco, CA' or 'Remote'): ").strip() or "Remote"
    max_applications = input("Maximum applications (default 5): ").strip()
    max_applications = int(max_applications) if max_applications else 5
    
    print("\nPlease provide LinkedIn credentials:")
    linkedin_email = input("LinkedIn email: ").strip()
    linkedin_password = input("LinkedIn password: ").strip()
    google_api_key = input("Google API key (optional, press Enter to skip): ").strip()
    
    if not linkedin_email or not linkedin_password:
        print("❌ LinkedIn credentials are required")
        return
    
    try:
        with open(cv_file_path, 'rb') as cv_file:
            files = {'cv_file': cv_file}
            data = {
                'job_title': job_title,
                'job_location': job_location,
                'max_applications': max_applications,
                'linkedin_email': linkedin_email,
                'linkedin_password': linkedin_password
            }
            
            if google_api_key:
                data['google_api_key'] = google_api_key
            
            print(f"🔄 Starting job application with CV: {os.path.basename(cv_file_path)}")
            response = requests.post(
                f"{API_BASE_URL}/apply-jobs-with-cv", 
                files=files,
                data=data
            )
        
        if response.status_code == 200:
            result = response.json()
            job_id = result['job_id']
            print(f"✅ Job application started successfully!")
            print(f"Job ID: {job_id}")
            
            # Monitor progress
            monitor_job_progress(job_id)
            
        else:
            print(f"❌ Error starting job application: {response.status_code}")
            print(response.json())
            
    except Exception as e:
        print(f"❌ Error: {e}")

def monitor_job_progress(job_id: str):
    """Monitor the progress of a job application"""
    print(f"\n📊 Monitoring job progress: {job_id}")
    print("=" * 50)
    
    while True:
        try:
            response = requests.get(f"{API_BASE_URL}/status/{job_id}")
            
            if response.status_code == 200:
                status = response.json()
                
                print(f"Status: {status['status']} | Step: {status['current_step']}")
                print(f"Applications: {status['applications_submitted']}/{status['total_applications']}")
                
                if status['errors']:
                    print(f"Errors: {status['errors']}")
                
                # Check if completed
                if status['status'] in ['completed', 'failed', 'cancelled']:
                    print("\n🎉 Job completed!")
                    
                    if status['status'] == 'completed':
                        print(f"✅ Successfully submitted {status['applications_submitted']} applications")
                    elif status['status'] == 'failed':
                        print("❌ Job failed")
                        if status['errors']:
                            print(f"Errors: {', '.join(status['errors'])}")
                    else:
                        print("⏹️ Job was cancelled")
                    
                    break
                
                print("Waiting 30 seconds before next check...")
                time.sleep(30)
                
            else:
                print(f"❌ Error checking status: {response.status_code}")
                break
                
        except KeyboardInterrupt:
            print("\n⏹️ Monitoring stopped by user")
            break
        except Exception as e:
            print(f"❌ Error monitoring progress: {e}")
            break

def list_all_jobs():
    """List all job application processes"""
    print("\n📋 All Job Applications")
    print("=" * 50)
    
    try:
        response = requests.get(f"{API_BASE_URL}/jobs")
        
        if response.status_code == 200:
            result = response.json()
            jobs = result['jobs']
            
            if not jobs:
                print("No job applications found.")
                return
            
            for job in jobs:
                print(f"Job ID: {job['job_id']}")
                print(f"Status: {job['status']}")
                print(f"Started: {job['started_at']}")
                if job['completed_at']:
                    print(f"Completed: {job['completed_at']}")
                print("-" * 30)
                
        else:
            print(f"❌ Error fetching jobs: {response.status_code}")
            print(response.json())
            
    except Exception as e:
        print(f"❌ Error: {e}")

def create_sample_cv():
    """Create a sample CV file for testing"""
    print("\n📝 Creating Sample CV")
    print("=" * 50)
    
    sample_cv_content = """
John Doe
Email: john.doe@example.com
Phone: +1-555-0123
Location: San Francisco, CA
LinkedIn: https://linkedin.com/in/johndoe
Website: https://johndoe.dev

EXPERIENCE

Senior Software Engineer | Tech Corp | Jan 2021 - Present
• Led development of microservices architecture using Python and FastAPI
• Implemented automated testing strategies, improving code coverage by 40%
• Mentored junior developers and conducted technical interviews
• Collaborated with cross-functional teams to deliver high-quality software

Software Engineer | StartupXYZ | Jun 2019 - Dec 2020
• Developed web applications using Django and React
• Optimized database queries, improving performance by 25%
• Implemented CI/CD pipelines using Jenkins and Docker
• Participated in agile development processes and sprint planning

Junior Developer | WebSolutions | Aug 2018 - May 2019
• Built responsive websites using HTML, CSS, and JavaScript
• Worked with senior developers to implement new features
• Fixed bugs and improved existing codebase
• Learned modern web development frameworks and tools

EDUCATION

Bachelor of Science in Computer Science | University of Technology | 2018
• GPA: 3.8/4.0
• Relevant Coursework: Data Structures, Algorithms, Software Engineering
• Senior Project: Built a real-time chat application using WebSocket technology

SKILLS

Programming Languages: Python, JavaScript, TypeScript, Java, Go
Frameworks: FastAPI, Django, React, Node.js, Express.js
Databases: PostgreSQL, MySQL, MongoDB, Redis
Cloud Platforms: AWS, Google Cloud Platform, Azure
Tools: Docker, Kubernetes, Jenkins, Git, Linux

CERTIFICATIONS

• AWS Certified Solutions Architect (2022)
• Google Cloud Professional Developer (2021)
• Certified Kubernetes Application Developer (2021)
    """.strip()
    
    filename = "sample_cv.txt"
    
    try:
        with open(filename, 'w') as f:
            f.write(sample_cv_content)
        
        print(f"✅ Sample CV created: {filename}")
        print(f"You can use this file for testing the CV parsing functionality.")
        return filename
        
    except Exception as e:
        print(f"❌ Error creating sample CV: {e}")
        return None

def main():
    print("LinkedIn Job Application Bot - CV Upload API Example")
    print("=" * 60)
    
    # Check if API is running
    if not check_api_health():
        print("\nPlease start the API server first by running:")
        print("python run_server.py")
        return
    
    while True:
        print("\nChoose an option:")
        print("1. Parse CV only (test CV extraction)")
        print("2. Apply for jobs with CV upload")
        print("3. List all job applications")
        print("4. Monitor specific job (enter job ID)")
        print("5. Create sample CV for testing")
        print("6. Exit")
        
        choice = input("\nEnter your choice (1-6): ").strip()
        
        if choice == "1":
            example_cv_parsing_only()
            
        elif choice == "2":
            print("\n⚠️  IMPORTANT: This will use real LinkedIn credentials and apply for real jobs!")
            confirm = input("Are you sure you want to continue? (y/N): ").strip().lower()
            if confirm == 'y':
                example_job_application_with_cv()
            else:
                print("Operation cancelled.")
                
        elif choice == "3":
            list_all_jobs()
            
        elif choice == "4":
            job_id = input("Enter job ID: ").strip()
            if job_id:
                monitor_job_progress(job_id)
            else:
                print("Invalid job ID")
                
        elif choice == "5":
            create_sample_cv()
            
        elif choice == "6":
            print("Goodbye!")
            break
            
        else:
            print("Invalid choice")

if __name__ == "__main__":
    main() 