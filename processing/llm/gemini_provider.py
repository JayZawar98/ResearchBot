import json
import logging
import os
from config import settings
from processing.llm.base import LLMProvider

try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

logger = logging.getLogger(__name__)

class GeminiProvider(LLMProvider):
    def __init__(self):
        if not HAS_GEMINI:
            raise ImportError("google-generativeai package is missing.")
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is not set.")
        genai.configure(api_key=settings.GEMINI_API_KEY)
        # Using Gemini 1.5 Pro as default if not specified
        self.model = genai.GenerativeModel(settings.LLM_MODEL or "gemini-1.5-pro-latest")
        
    async def analyze(self, system_prompt: str, content: str) -> dict | None:
        try:
            prompt = f"{system_prompt}\n\nContent to analyze:\n{content}"
            response = await self.model.generate_content_async(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.2,
                    response_mime_type="application/json"
                )
            )
            return json.loads(response.text)
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return None
