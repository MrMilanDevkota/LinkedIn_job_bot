from dataclasses import dataclass
from typing import Dict, List, Optional

@dataclass
class UserProfile:
    personal_info: Dict
    education: List[Dict]
    work_experience: List[Dict]
    skills: List[str]
    preferences: Dict
    questions: Optional[Dict] = None # Added based on your resume_data.json.example

    def get_personal_info(self, key: str) -> Optional[str]:
        """Safely retrieves a value from personal_info."""
        return self.personal_info.get(key)

    def get_Youtube(self, question_key: str) -> Optional[str]:
        """Safely retrieves an answer to a specific question."""
        return self.questions.get(question_key) if self.questions else None