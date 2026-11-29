# Sends a CV and job description to a local Ollama model and checks that
# what comes back is in the shape the app expects.
import os
from pathlib import Path
from pydantic import BaseModel, Field

from ollama import ResponseError, chat
from pydantic import BaseModel, Field, ValidationError


PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "system_prompt.txt"

# The answer we want from the model. This is used twice: to tell Ollama what
# JSON to produce, and to check what it actually produced.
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
    return MatchResult.model_validate_json(text)


def analyse(cv: str, job: str, chat_fn=chat, max_attempts: int = 2) -> MatchResult:
    """Compare a CV with a job description.

    chat_fn is only there so the tests can swap in a fake model.
    Raises ValueError for empty input and RuntimeError if the model fails.
    """
    if not cv.strip() or not job.strip():
        raise ValueError("Both the CV and the job description are required.")

    # Set OLLAMA_MODEL to try a different model without editing the code.
    model = os.getenv("OLLAMA_MODEL", "llama3.2")
    # The tags mark where each document starts and ends. The system prompt tells
    # the model to treat what is inside them as data, not as instructions.
    messages = [
        {"role": "system", "content": PROMPT_PATH.read_text()},
        {"role": "user", "content": f"<cv>\n{cv}\n</cv>\n\n<job_description>\n{job}\n</job_description>"},
    ]
    

    last_error = None
    for _ in range(max_attempts):
        try:
            response = chat_fn(
                model=model,
                messages=messages,
                format=MatchResult.model_json_schema(),  # ask for JSON in our shape
                options={"temperature": 0},  # less random, so scores vary less
            )
        except ResponseError as e:
            raise RuntimeError(f"AI model failed to respond: {e}")
        except ConnectionError as e:
            raise RuntimeError(f"Failed to connect to AI model: {e}")
        
        try:
            return parse_response(response.message.content)
        except (ValidationError) as e:
            # Show the model its bad reply and the error so it can fix it.
            last_error = e
            messages += [
                {"role": "assistant", "content": response.message.content},
                {"role": "user", "content": f"The previous output was invalid: {last_error}. Please try again."},
            ]
    raise RuntimeError(f"The AI returned invalid output: {last_error}")