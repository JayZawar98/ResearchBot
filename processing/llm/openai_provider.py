import json
import logging
from config import settings
from processing.llm.base import LLMProvider

try:
    from openai import AsyncOpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

logger = logging.getLogger(__name__)

class OpenAIProvider(LLMProvider):
    def __init__(self):
        if not HAS_OPENAI:
            raise ImportError("openai package is missing.")
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set.")
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.LLM_MODEL
        
    async def analyze(self, system_prompt: str, content: str) -> dict | None:
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": content}
                ],
                response_format={"type": "json_object"},
                temperature=0.2
            )
            
            result = response.choices[0].message.content
            return json.loads(result)
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return None
