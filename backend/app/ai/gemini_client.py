from typing import Optional
from app.config import settings

try:
    from google import genai
except ImportError:  # pragma: no cover
    genai = None


def get_gemini_client() -> Optional[object]:
    if not settings.gemini_api_key or genai is None:
        return None
    return genai.Client(api_key=settings.gemini_api_key)
