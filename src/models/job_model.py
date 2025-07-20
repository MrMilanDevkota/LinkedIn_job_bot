from dataclasses import dataclass
from typing import Optional

@dataclass
class Job:
    title: str
    company: str
    location: Optional[str] = None
    job_id: Optional[str] = None
    url: Optional[str] = None
    easy_apply: bool = False
    applied: bool = False

    def __post_init__(self):
        # Basic validation for essential fields
        if not self.title:
            raise ValueError("Job title cannot be empty.")
        if not self.company:
            raise ValueError("Job company cannot be empty.")