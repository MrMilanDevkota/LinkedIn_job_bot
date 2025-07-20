import os
import tempfile
from typing import Dict, Any, Optional, List
from io import BytesIO
from pathlib import Path
import json

import PyPDF2
from docx import Document
from langchain.prompts import PromptTemplate

from src.services.llm_service import LLMService
from src.models.user_profile_model import UserProfile
from src.utils.helpers import get_logger

logger = get_logger(__name__)

class CVParserService:
    def __init__(self):
        self.llm_service = LLMService()
        self.supported_formats = ['.pdf', '.docx', '.txt', '.doc']

    def parse_cv_file(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """
        Parse CV file content and extract structured data using LLM
        
        Args:
            file_content: Raw file content as bytes
            filename: Original filename with extension
            
        Returns:
            Parsed CV data as dictionary
        """
        try:
            logger.info(f"Parsing CV file: {filename}")
            
            # Extract text from file based on format
            text_content = self._extract_text_from_file(file_content, filename)
            
            if not text_content:
                raise ValueError("Could not extract text from CV file")
            
            logger.info(f"Extracted {len(text_content)} characters from CV")
            
            # Use LLM to parse the text into structured data
            parsed_data = self._parse_text_with_llm(text_content)
            
            logger.info("Successfully parsed CV into structured data")
            return parsed_data
            
        except Exception as e:
            logger.error(f"Error parsing CV file {filename}: {e}")
            raise

    def _extract_text_from_file(self, file_content: bytes, filename: str) -> str:
        """Extract text content from different file formats"""
        
        file_extension = Path(filename).suffix.lower()
        
        if file_extension not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {file_extension}")
        
        try:
            if file_extension == '.pdf':
                return self._extract_from_pdf(file_content)
            elif file_extension in ['.docx', '.doc']:
                return self._extract_from_docx(file_content)
            elif file_extension == '.txt':
                return self._extract_from_txt(file_content)
            else:
                raise ValueError(f"Handler not implemented for {file_extension}")
                
        except Exception as e:
            logger.error(f"Error extracting text from {filename}: {e}")
            raise

    def _extract_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF file"""
        try:
            pdf_file = BytesIO(file_content)
            reader = PyPDF2.PdfReader(pdf_file)
            
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            
            return text.strip()
        except Exception as e:
            logger.error(f"Error reading PDF: {e}")
            raise

    def _extract_from_docx(self, file_content: bytes) -> str:
        """Extract text from DOCX file"""
        try:
            docx_file = BytesIO(file_content)
            doc = Document(docx_file)
            
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            return text.strip()
        except Exception as e:
            logger.error(f"Error reading DOCX: {e}")
            raise

    def _extract_from_txt(self, file_content: bytes) -> str:
        """Extract text from TXT file"""
        try:
            # Try different encodings
            for encoding in ['utf-8', 'utf-16', 'latin-1', 'cp1252']:
                try:
                    return file_content.decode(encoding)
                except UnicodeDecodeError:
                    continue
            
            # If all encodings fail, use utf-8 with error handling
            return file_content.decode('utf-8', errors='replace')
        except Exception as e:
            logger.error(f"Error reading TXT: {e}")
            raise

    def _parse_text_with_llm(self, text_content: str) -> Dict[str, Any]:
        """Use LLM to parse CV text into structured data"""
        
        if not self.llm_service.llm:
            raise ValueError("LLM service is not initialized")

        prompt_template = PromptTemplate(
            input_variables=["cv_text"],
            template="""
You are an expert CV/Resume parser. Extract the following information from the CV text and return it in the exact JSON format specified below. If any information is not found, use empty string or empty array as appropriate.

CV Text:
{cv_text}

Please extract and return the information in this exact JSON format:

{{
    "personal_info": {{
        "name": "Full Name",
        "email": "email@example.com",
        "phone": "+1234567890",
        "location": "City, State/Country",
        "linkedin": "LinkedIn profile URL if mentioned",
        "website": "Personal website or portfolio URL if mentioned"
    }},
    "experience": [
        {{
            "company": "Company Name",
            "title": "Job Title",
            "duration": "Start Date - End Date (e.g., 2020-2023 or Jan 2020 - Present)",
            "description": "Brief description of role and key achievements"
        }}
    ],
    "education": [
        {{
            "institution": "University/School Name",
            "degree": "Degree Name (e.g., Bachelor of Science in Computer Science)",
            "graduation_year": "Year (e.g., 2020)"
        }}
    ],
    "skills": ["Skill1", "Skill2", "Skill3"],
    "preferences": {{
        "willing_to_relocate": true,
        "remote_work": true,
        "salary_range": "Expected salary range if mentioned",
        "visa_sponsorship_required": false
    }}
}}

Important:
- Extract only factual information from the CV
- For experience duration, convert to a readable format like "2020-2023" or "Jan 2020 - Present"
- For skills, extract technical skills, programming languages, frameworks, tools, etc.
- For preferences, make reasonable assumptions based on CV content (e.g., if remote work experience is mentioned, set remote_work to true)
- Return only the JSON object, no additional text
"""
        )

        try:
            chain = prompt_template | self.llm_service.llm
            response = chain.invoke({"cv_text": text_content})
            
            # Clean and parse the response
            response_text = response.strip()
            
            # Remove any markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            
            # Parse JSON response
            parsed_data = json.loads(response_text)
            
            # Validate and clean the parsed data
            return self._validate_and_clean_parsed_data(parsed_data)
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            logger.error(f"LLM response was: {response_text[:500]}...")
            raise ValueError("Failed to parse CV data - invalid JSON response from LLM")
        except Exception as e:
            logger.error(f"Error parsing CV with LLM: {e}")
            raise

    def _validate_and_clean_parsed_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean the parsed data structure"""
        
        # Ensure required fields exist
        required_fields = {
            'personal_info': dict,
            'experience': list,
            'education': list,
            'skills': list,
            'preferences': dict
        }
        
        for field, field_type in required_fields.items():
            if field not in data or not isinstance(data[field], field_type):
                data[field] = field_type()
                logger.warning(f"Missing or invalid {field} field, using default {field_type.__name__}")
        
        # Validate personal_info structure
        personal_info_defaults = {
            'name': '',
            'email': '',
            'phone': '',
            'location': '',
            'linkedin': '',
            'website': ''
        }
        
        for key, default in personal_info_defaults.items():
            if key not in data['personal_info']:
                data['personal_info'][key] = default
        
        # Validate preferences structure
        preferences_defaults = {
            'willing_to_relocate': True,
            'remote_work': True,
            'salary_range': '',
            'visa_sponsorship_required': False
        }
        
        for key, default in preferences_defaults.items():
            if key not in data['preferences']:
                data['preferences'][key] = default
        
        return data

    def convert_to_user_profile(self, parsed_data: Dict[str, Any]) -> UserProfile:
        """Convert parsed CV data to UserProfile model"""
        
        return UserProfile(
            personal_info=parsed_data['personal_info'],
            education=parsed_data['education'],
            work_experience=parsed_data['experience'],
            skills=parsed_data['skills'],
            preferences=parsed_data['preferences'],
            questions={}  # Will be filled by user preferences if needed
        )

    def is_supported_format(self, filename: str) -> bool:
        """Check if file format is supported"""
        file_extension = Path(filename).suffix.lower()
        return file_extension in self.supported_formats 