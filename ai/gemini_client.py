"""
Gemini API client with error handling, rate limiting, and fallback.
"""
import os
import json
import time
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

_client = None
_model = None
_available = None


def _init_gemini():
    """Initialize Gemini client lazily."""
    global _client, _model, _available

    if _available is not None:
        return _available

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        _available = False
        logger.warning("GEMINI_API_KEY not set. AI features will be unavailable.")
        return False

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        _model = genai.GenerativeModel("gemini-1.5-flash")
        _available = True
        return True
    except Exception as e:
        logger.error(f"Failed to initialize Gemini: {e}")
        _available = False
        return False


def set_api_key(api_key: str) -> bool:
    """Dynamically set or update the Gemini API key and reinitialize."""
    global _client, _model, _available
    os.environ["GEMINI_API_KEY"] = api_key.strip()
    _available = None
    _client = None
    _model = None
    return _init_gemini()


def is_gemini_available() -> bool:
    """Check if Gemini API is available."""
    return _init_gemini()


def generate_content(prompt: str, max_retries: int = 2, temperature: float = 0.7) -> dict:
    """
    Generate content using Gemini with error handling.

    Returns:
        {"success": True, "content": "response text"}
        or
        {"success": False, "error": "error message"}
    """
    if not _init_gemini():
        return {"success": False, "error": "Gemini API is not configured. Please set GEMINI_API_KEY in your .env file."}

    for attempt in range(max_retries + 1):
        try:
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": 4096,
            }
            response = _model.generate_content(
                prompt,
                generation_config=generation_config
            )

            if response and response.text:
                return {"success": True, "content": response.text}
            else:
                return {"success": False, "error": "Empty response from Gemini."}

        except Exception as e:
            error_str = str(e).lower()
            if "rate" in error_str or "quota" in error_str or "429" in error_str:
                if attempt < max_retries:
                    wait_time = (attempt + 1) * 3
                    logger.warning(f"Rate limited. Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    continue
                return {"success": False, "error": "API rate limit reached. Please try again in a few minutes."}
            elif "api_key" in error_str or "401" in error_str or "403" in error_str:
                return {"success": False, "error": "Invalid API key. Please check your GEMINI_API_KEY."}
            else:
                logger.error(f"Gemini API error: {e}")
                if attempt < max_retries:
                    time.sleep(1)
                    continue
                return {"success": False, "error": f"AI service temporarily unavailable. Please try again later."}

    return {"success": False, "error": "Failed after multiple retries."}


def generate_json(prompt: str, max_retries: int = 2) -> dict:
    """
    Generate JSON content from Gemini, parsing the response.

    Returns:
        {"success": True, "data": parsed_json}
        or
        {"success": False, "error": "error message"}
    """
    result = generate_content(prompt, max_retries=max_retries, temperature=0.3)

    if not result["success"]:
        return result

    text = result["content"]

    # Try to extract JSON from the response
    try:
        # Look for JSON in code blocks
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()

        data = json.loads(text)
        return {"success": True, "data": data}
    except json.JSONDecodeError:
        # Try to find JSON object/array in text
        try:
            start = text.index('{')
            end = text.rindex('}') + 1
            data = json.loads(text[start:end])
            return {"success": True, "data": data}
        except (ValueError, json.JSONDecodeError):
            try:
                start = text.index('[')
                end = text.rindex(']') + 1
                data = json.loads(text[start:end])
                return {"success": True, "data": data}
            except (ValueError, json.JSONDecodeError):
                return {"success": False, "error": "Failed to parse AI response as JSON.", "raw": result["content"]}
