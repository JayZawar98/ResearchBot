import json
import logging
from config import settings
from processing.llm.base import LLMProvider

try:
    from anthropic import AsyncAnthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

logger = logging.getLogger(__name__)

class AnthropicProvider(LLMProvider):
    def __init__(self):
        if not HAS_ANTHROPIC:
            raise ImportError("anthropic package is missing.")
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY is not set.")
        self.client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.LLM_MODEL
        
    async def analyze(self, system_prompt: str, content: str) -> dict | None:
        try:
            response = await self.client.messages.create(
                model=self.model,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": content}
                ],
                max_tokens=2000,
                temperature=0.2
            )
            
            # Extract JSON block
            text = response.content[0].text
            start = text.find('{')
            end = text.rfind('}') + 1
            if start != -1 and end != 0:
                json_str = text[start:end]
                return json.loads(json_str)
            return None
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            return None
