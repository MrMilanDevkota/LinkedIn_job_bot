# LinkedIn Job Application Bot API

A RESTful backend service that converts the hardcoded LinkedIn job application bot into a dynamic API service where users can submit their profile data and job preferences on demand.

## Features

- **RESTful API**: Accept user profiles and job preferences via HTTP requests
- **Asynchronous Processing**: Run job applications in the background with progress tracking
- **Real-time Status**: Monitor application progress and results
- **Multiple Jobs**: Support for multiple concurrent job application processes
- **Flexible Configuration**: Dynamic user profiles and job search parameters

## Quick Start

### 1. Install Dependencies

```bash
cd linkedin_job_bot
pip install -r requirements.txt
```

### 2. Start the API Server

```bash
python run_server.py
```

The server will start on `http://localhost:8000`

### 3. API Documentation

Once the server is running, visit:
- **Interactive API Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/

### 4. Test the API

```bash
# Edit the credentials in example_request.py first
python example_request.py
```

## API Endpoints

### POST /apply-jobs

Start a new job application process with user data.

**Request Body:**
```json
{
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
        "description": "Led development of microservices architecture"
      }
    ],
    "education": [
      {
        "institution": "University of Technology",
        "degree": "Bachelor of Science in Computer Science",
        "graduation_year": "2018"
      }
    ],
    "skills": ["Python", "FastAPI", "Django", "React"],
    "preferences": {
      "willing_to_relocate": true,
      "remote_work": true,
      "salary_range": "$120,000 - $150,000",
      "visa_sponsorship_required": false
    },
    "linkedin_email": "your_linkedin_email@example.com",
    "linkedin_password": "your_linkedin_password",
    "google_api_key": "your_google_api_key"
  }
}
```

**Response:**
```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "started",
  "message": "Job application process started successfully",
  "timestamp": "2024-01-15T10:30:00"
}
```

### GET /status/{job_id}

Get the current status of a job application process.

**Response:**
```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "running",
  "applications_submitted": 2,
  "total_applications": 5,
  "current_step": "applying",
  "errors": [],
  "started_at": "2024-01-15T10:30:00",
  "completed_at": null
}
```

### GET /jobs

List all job application processes.

**Response:**
```json
{
  "jobs": [
    {
      "job_id": "123e4567-e89b-12d3-a456-426614174000",
      "status": "completed",
      "started_at": "2024-01-15T10:30:00",
      "completed_at": "2024-01-15T11:15:00"
    }
  ]
}
```

### DELETE /jobs/{job_id}

Cancel a running job application process.

**Response:**
```json
{
  "message": "Job cancelled successfully"
}
```

## Job Status Values

- **`started`**: Job has been initiated
- **`running`**: Job is actively processing applications
- **`completed`**: Job finished successfully
- **`failed`**: Job encountered an error
- **`cancelled`**: Job was cancelled by user

## Job Steps

During execution, the `current_step` field shows:

- **`initializing`**: Setting up the browser and environment
- **`authenticating`**: Logging into LinkedIn
- **`searching_jobs`**: Finding job listings
- **`processing_jobs`**: Processing and applying to jobs
- **`applying`**: Currently applying to a specific job
- **`completed`**: All applications finished

## Security Considerations

⚠️ **Important Security Notes:**

1. **Credentials**: LinkedIn credentials are sent in API requests. In production:
   - Use HTTPS for all communication
   - Implement proper authentication/authorization
   - Consider encrypting sensitive fields
   - Use secure storage for credentials

2. **Rate Limiting**: Implement rate limiting to prevent abuse

3. **Environment**: This is designed for development/testing. For production:
   - Use a proper database instead of in-memory storage
   - Implement proper logging and monitoring
   - Add input validation and sanitization
   - Use environment variables for sensitive configuration

## Architecture

```
Client Request → FastAPI → JobRunnerService → MainController → Bot Logic
     ↓              ↓            ↓               ↓              ↓
 HTTP JSON     Background    Dynamic User    Modified       Original
 Request       Task Queue    Profile Data    Controllers    Services
```

## Integration Example

### Python Client

```python
import requests

# Submit job application
response = requests.post('http://localhost:8000/apply-jobs', json={
    "job_title": "Software Engineer",
    "job_location": "Remote",
    "max_applications": 3,
    "user_profile": {
        # ... user profile data
    }
})

job_id = response.json()['job_id']

# Monitor progress
while True:
    status = requests.get(f'http://localhost:8000/status/{job_id}').json()
    print(f"Status: {status['status']}, Step: {status['current_step']}")
    
    if status['status'] in ['completed', 'failed']:
        break
    
    time.sleep(30)
```

### JavaScript/Node.js Client

```javascript
const axios = require('axios');

async function startJobApplication() {
    const response = await axios.post('http://localhost:8000/apply-jobs', {
        job_title: 'Frontend Developer',
        job_location: 'New York, NY',
        max_applications: 5,
        user_profile: {
            // ... user profile data
        }
    });
    
    const jobId = response.data.job_id;
    console.log(`Job started: ${jobId}`);
    
    // Monitor progress
    const interval = setInterval(async () => {
        const status = await axios.get(`http://localhost:8000/status/${jobId}`);
        console.log(`Status: ${status.data.status}`);
        
        if (['completed', 'failed'].includes(status.data.status)) {
            clearInterval(interval);
        }
    }, 30000);
}
```

## Troubleshooting

### Common Issues

1. **Connection Refused**: Make sure the server is running on port 8000
2. **Invalid Credentials**: Check LinkedIn email/password
3. **Browser Issues**: The bot uses Safari WebDriver on macOS
4. **Rate Limiting**: LinkedIn may temporarily block if too many requests

### Logs

Check logs in the `data/logs/` directory for detailed error information.

### Error Responses

API returns appropriate HTTP status codes:
- `200`: Success
- `400`: Bad request (invalid data)
- `404`: Job not found
- `500`: Internal server error

## Development

### Project Structure

```
linkedin_job_bot/
├── src/
│   ├── app.py                     # FastAPI application
│   ├── api_models.py             # Pydantic models for API
│   ├── services/
│   │   └── job_runner_service.py # Job execution service
│   └── controllers/
│       └── main_controller.py    # Modified with dynamic params
├── run_server.py                 # Server startup script
├── example_request.py            # Example API usage
└── API_README.md                 # This file
```

### Extending the API

To add new features:

1. Add new Pydantic models in `api_models.py`
2. Add new endpoints in `app.py`
3. Extend `JobRunnerService` for new functionality
4. Update API documentation

## Production Deployment

For production deployment, consider:

1. **Use a production ASGI server**: Gunicorn with Uvicorn workers
2. **Database**: Replace in-memory storage with PostgreSQL/Redis
3. **Queue System**: Use Celery or similar for background jobs
4. **Monitoring**: Add application performance monitoring
5. **Security**: Implement authentication, rate limiting, input validation
6. **Scaling**: Consider containerization with Docker/Kubernetes

### Example Production Command

```bash
gunicorn src.app:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
``` 