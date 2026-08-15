"""Provider auto-detection + construction."""
from .. import config
from .anthropic_provider import AnthropicProvider
from .base import LLMError, LLMProvider
from .deepseek_provider import DeepSeekProvider

ANTHROPIC_KEY_PREFIX = "sk-ant"


def detect_provider(api_key: str) -> str:
    """Anthropic keys start with sk-ant; everything else is treated as DeepSeek."""
    if api_key.startswith(ANTHROPIC_KEY_PREFIX):
        return "anthropic"
    return "deepseek"


def build_provider(api_key: str, provider: str | None, stage: str) -> LLMProvider:
    name = (provider or detect_provider(api_key)).strip().lower()
    if name not in config.MODELS:
        raise LLMError(f"Unknown provider: {provider!r}")
    model = config.MODELS[name][stage]
    if name == "anthropic":
        return AnthropicProvider(api_key, model)
    return DeepSeekProvider(api_key, model)
