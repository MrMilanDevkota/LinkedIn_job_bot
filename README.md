# LinkedIn Job Application Bot

A modular and intelligent LinkedIn job application bot that automates the job search and application process using AI-powered responses.

## Features

- **Automated LinkedIn Authentication**: Secure login with cookie management
- **Intelligent Job Search**: Advanced filtering and search capabilities
- **AI-Powered Applications**: Uses LLM for answering application questions
- **Form Handling**: Automatic detection and completion of application forms
- **Application Tracking**: Comprehensive logging and status tracking
- **Modular Architecture**: Clean, maintainable, and extensible codebase

## Project Structure

```
linkedin_job_bot/
├── src/
│   ├── controllers/          # Main logic controllers
│   ├── services/            # Business logic services  
│   ├── models/              # Data models
│   ├── utils/               # Utility functions
│   └── main.py             # Entry point
├── data/
│   ├── cookies/            # Browser cookies
│   ├── resumes/           # Resume files
│   └── logs/              # Application logs
├── config/
│   ├── .env.example       # Environment variables template
│   └── resume_data.json.example  # Resume data template
├── requirements.txt       # Python dependencies
├── setup.py              # Package setup
└── README.md            # This file
```

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/linkedin-job-bot.git
   cd linkedin-job-bot
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up configuration:
   ```bash
   cp config/.env.example .env
   cp config/resume_data.json.example config/resume_data.json
   ```

5. Fill in your credentials and configuration in `.env` and `resume_data.json`

## Configuration

### Environment Variables (.env)

- `LINKEDIN_EMAIL`: Your LinkedIn email
- `LINKEDIN_PASSWORD`: Your LinkedIn password  
- `GOOGLE_API_KEY`: Google Gemini API key for AI responses
- `JOB_TITLE`: Target job title
- `JOB_LOCATION`: Target location
- `MAX_APPLICATIONS`: Maximum applications per run
- `RESUME_PATH`: Path to your resume file
- `PHONE_NUMBER`: Your phone number
- `USER_WEBSITE`: Your website/portfolio URL

### Resume Data (config/resume_data.json)

Contains your personal information, experience, education, and skills for auto-filling applications.

## Usage

Run the bot:
```bash
python src/main.py
```

Or install and use as a package:
```bash
pip install -e .
linkedin-job-bot
```

## Architecture

### Controllers
- **AuthController**: Handles LinkedIn authentication
- **JobSearchController**: Manages job search and filtering
- **ApplicationController**: Processes job applications
- **MainController**: Orchestrates the entire workflow

### Services  
- **BrowserService**: Browser automation and WebDriver management
- **LLMService**: AI-powered question answering
- **DataService**: Data persistence and configuration management
- **FormHandlerService**: Form detection and completion

### Models
- **Job**: Job listing data structure
- **Application**: Application tracking data
- **UserProfile**: User information and preferences

## Security & Ethics

- Respects LinkedIn's rate limits and terms of service
- Implements random delays to avoid detection
- Secure credential storage
- Comprehensive error handling and logging

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This tool is for educational and personal use only. Users are responsible for complying with LinkedIn's Terms of Service and applicable laws. Use responsibly and ethically. 