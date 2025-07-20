from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional
from src.models.job_model import Job

@dataclass
class Application:
    job: Job
    status: str  # e.g., "Pending", "Submitted", "Failed", "Skipped"
    timestamp: datetime
    questions_answered: List[str]
    errors: List[str]
    application_url: Optional[str] = None

    def to_dict(self):
        return {
            "job": self.job.__dict__,
            "status": self.status,
            "timestamp": self.timestamp.isoformat(),
            "questions_answered": self.questions_answered,
            "errors": self.errors,
            "application_url": self.application_url
        }

    @classmethod
    def from_dict(cls, data: Dict):
        job_data = data.get("job", {})
        job = Job(
            title=job_data.get("title"),
            company=job_data.get("company"),
            location=job_data.get("location"),
            job_id=job_data.get("job_id"),
            url=job_data.get("url"),
            easy_apply=job_data.get("easy_apply", False),
            applied=job_data.get("applied", False)
        )
        return cls(
            job=job,
            status=data.get("status"),
            timestamp=datetime.fromisoformat(data.get("timestamp")),
            questions_answered=data.get("questions_answered", []),
            errors=data.get("errors", []),
            application_url=data.get("application_url")
        )