from langchain_google_genai import GoogleGenerativeAI
from langchain.prompts import PromptTemplate
from src.utils.config import Config
from src.utils.helpers import get_logger, retry

logger = get_logger(__name__)

class LLMService:
    def __init__(self):
        self.llm = self._setup_llm()

    def _setup_llm(self):
        """Set up Google Gemini via LangChain."""
        if not Config.GOOGLE_API_KEY:
            logger.error("GOOGLE_API_KEY is not set in .env. Cannot initialize LLM.")
            return None
        logger.info("Setting up Google Gemini LLM...")
        try:
            llm = GoogleGenerativeAI(
                model="gemini-1.5-flash",
                google_api_key=Config.GOOGLE_API_KEY,
                temperature=0.7
            )
            logger.info("Google Gemini LLM initialized.")
            return llm
        except Exception as e:
            logger.error(f"Failed to initialize Google Gemini LLM: {e}")
            return None

    @retry(attempts=2, delay=5)
    def generate_answer(self, question: str, context: str, resume_data: dict) -> str:
        """
        Generates an answer to a given question using the LLM,
        leveraging resume data and job context.
        """
        if not self.llm:
            logger.error("LLM is not initialized. Cannot generate answer.")
            return ""

        prompt_template = PromptTemplate(
            input_variables=["question", "context", "resume_data"],
            template="""
            You are an AI assistant helping to answer job application questions.
            Based on the following resume data and job context, provide a concise and direct answer to the question.
            If the question asks for a specific value (e.g., years of experience, salary expectation, phone number), provide only that value.
            If the answer is not explicitly in the resume data, use common sense or indicate if you cannot answer.

            Resume Data:
            {resume_data}

            Job Context (relevant details from the job description if available):
            {context}

            Question: {question}

            Answer:
            """
        )

        chain = prompt_template | self.llm
        
        try:
            response = chain.invoke({
                "question": question,
                "context": context,
                "resume_data": str(resume_data) # Convert dict to string for prompt
            })
            # Clean up the response to get just the answer
            answer = response.strip()
            # Remove any leading "Answer:" if the LLM includes it
            if answer.lower().startswith("answer:"):
                answer = answer[len("answer:"):].strip()
            logger.info(f"Generated answer for '{question[:50]}...': {answer[:50]}...")
            return answer
        except Exception as e:
            logger.error(f"Error generating answer for question '{question}': {e}")
            return ""

    def analyze_question_type(self, question: str) -> str:
        """
        Analyzes the question type (e.g., 'text_input', 'yes_no', 'dropdown', 'numerical')
        This could be expanded with LLM analysis if questions are complex.
        For now, rule-based.
        """
        question_lower = question.lower()
        if "years of experience" in question_lower or "how many years" in question_lower:
            return "numerical"
        if "willing to relocate" in question_lower or "relocate" in question_lower:
            return "yes_no"
        if "willing to travel" in question_lower or "travel required" in question_lower:
            return "yes_no"
        if "salary expectation" in question_lower or "expected salary" in question_lower:
            return "text_input" # Often a range or single value
        if "phone number" in question_lower:
            return "text_input"
        if "email address" in question_lower:
            return "text_input"
        if "full name" in question_lower:
            return "text_input"
        if "security clearance" in question_lower or "cleared" in question_lower:
            return "yes_no"
        if "gender" in question_lower or "ethnicity" in question_lower or "veteran" in question_lower or "disability" in question_lower:
            return "dropdown_or_radio" # Often pre-defined options
        
        # Default to text input if no specific type is detected
        return "text_input"

    def map_question_to_resume_data(self, question: str, resume_data: dict) -> str:
        """
        Maps a question to a specific field in the resume_data.
        This is a rule-based mapping. For more complex scenarios, LLM could be used.
        """
        question_lower = question.lower()

        personal_info = resume_data.get("personal_info", {})
        questions_answers = resume_data.get("questions", {})

        if "full name" in question_lower:
            return personal_info.get("name", "")
        if "email" in question_lower:
            return personal_info.get("email", "")
        if "phone number" in question_lower or "phone" in question_lower:
            return personal_info.get("phone", "")
        if "website" in question_lower or "portfolio" in question_lower:
            return personal_info.get("website", "")
        if "linkedin" in question_lower:
            return personal_info.get("linkedin", "")
        if "years of experience" in question_lower:
            return questions_answers.get("years_of_experience", "")
        if "willing to relocate" in question_lower:
            return questions_answers.get("willing_to_relocate", "")
        if "willing to travel" in question_lower:
            return questions_answers.get("willing_to_travel", "")
        if "salary expectation" in question_lower or "expected salary" in question_lower:
            return questions_answers.get("salary_expectation", "")
        if "preferred work setting" in question_lower:
            return questions_answers.get("preferred_work_setting", "")
        if "preferred start date" in question_lower:
            return questions_answers.get("preferred_start_date", "")
        if "visa sponsorship" in question_lower:
            return questions_answers.get("visa_sponsorship_required", "")
        if "security clearance" in question_lower:
            return questions_answers.get("cleared_security_clearance", "")
        if "current company" in question_lower:
            if resume_data.get("work_experience"):
                return resume_data["work_experience"][0].get("company", "")
        if "current title" in question_lower:
            if resume_data.get("work_experience"):
                return resume_data["work_experience"][0].get("title", "")
        if "highest degree" in question_lower:
            if resume_data.get("education"):
                return resume_data["education"][0].get("degree", "")
        if "skill" in question_lower and ("python" in question_lower or "javascript" in question_lower):
            # This is a very basic example; more complex skill matching needed
            return "Yes" 

        logger.info(f"No direct mapping found for question: {question}")
        return "" # If no direct match, LLM can try to answer based on context