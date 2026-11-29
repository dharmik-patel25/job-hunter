import json
import os
from pathlib import Path
import matcher.schema 


from pydantic import BaseModel, Field



from ollama import ResponseError, chat
from pydantic import BaseModel, Field, ValidationError

from matcher.schema import MatchResult

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "system_prompt.txt"

class MatchResult(BaseModel):
    match_score: int = Field(ge=0, le=100)
    matching_skills: list[str]
    missing_skills: list[str]
    suggested_cv_bullets: list[str]
    summary: str

def parse_response(text: str) -> MatchResult:
    """Turn the model's text reply into a validated MatchResult."""
    text = text.strip()
    # Models sometimes wrap JSON in ```json ... ``` fences - strip them.
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    return MatchResult.model_validate_json(text)  # validate and convert to our schema


def analyse(cv: str, job: str, chat_fn=chat, max_attempts: int = 2) -> MatchResult:
    if not cv.strip() or not job.strip(): #needs both cv and job description to work
        raise ValueError("Both the CV and the job description are required.")

    model = os.getenv("OLLAMA_MODEL", "llama3.2") #gets the free ai model from ollama
    system_prompt = PROMPT_PATH.read_text()
    user_message = f"<cv>\n{cv}\n</cv>\n\n<job_description>\n{job}\n</job_description>"

    last_error = None
    for _ in range(max_attempts):
        try:
            response = chat_fn(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                format=MatchResult.model_json_schema(),  # force JSON in our exact shape
                options={"temperature": 0},  # more consistent answers
            )
        except ResponseError as e:
            raise RuntimeError(f"AI model failed to respond: {e}")
        except ConnectionError as e:
            raise RuntimeError(f"Failed to connect to AI model: {e}")
        
        try:
            return parse_response(response.message.content)
        except (ValidationError) as e:
            last_error = e  # bad output - try again
            messages += [
                {"role": "system", "content": response.message.content},
                {"role": "user", "content": "The previous output was invalid: {last_error}. Please try again."},
            ]
    raise RuntimeError(f"The AI returned invalid output: {last_error}")