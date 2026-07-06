from abc import ABC, abstractmethod
from typing import Optional, Dict

class LLMProvider(ABC):
    @abstractmethod
    async def analyze(self, system_prompt: str, content: str) -> Optional[Dict]:
        """
        Sends the content to the LLM with the system prompt.
        Must return a parsed JSON dict matching the expected schema.
        Returns None if parsing fails or an error occurs.
        """
        pass
