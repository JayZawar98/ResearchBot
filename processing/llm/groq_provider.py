import json
import logging
from config import settings
from processing.llm.base import LLMProvider

try:
    from groq import AsyncGroq
    HAS_GROQ = True
except ImportError:
    HAS_GROQ = False

logger = logging.getLogger(__name__)

class GroqProvider(LLMProvider):
    def __init__(self):
        if not HAS_GROQ:
            raise ImportError("groq package is missing.")
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set.")
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.model = settings.LLM_MODEL
        
    async def analyze(self, system_prompt: str, content: str) -> dict | None:
        try:
            response = await self.client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": content}
                ],
                model=self.model,
                response_format={"type": "json_object"},
                temperature=0.2
            )
            
            result = response.choices[0].message.content
            return json.loads(result)
        except Exception as e:
            logger.error(f"Groq API error: {e}")
            return None
