import logging
from config import settings
from processing.llm.base import LLMProvider

logger = logging.getLogger(__name__)

def get_llm_provider() -> LLMProvider:
    provider = settings.LLM_PROVIDER.lower()
    
    if provider == "groq":
        from processing.llm.groq_provider import GroqProvider
        return GroqProvider()
    elif provider == "anthropic":
        from processing.llm.anthropic_provider import AnthropicProvider
        return AnthropicProvider()
    elif provider == "openai":
        from processing.llm.openai_provider import OpenAIProvider
        return OpenAIProvider()
    elif provider == "gemini":
        from processing.llm.gemini_provider import GeminiProvider
        return GeminiProvider()
    else:
        logger.warning(f"Unknown provider '{provider}', falling back to Groq")
        from processing.llm.groq_provider import GroqProvider
        return GroqProvider()
