"""Claude via the official Anthropic SDK (AnthropicProvider)."""
import anthropic

from .base import LLMError


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str, model: str):
        self.model = model
        self._client = anthropic.Anthropic(api_key=api_key)

    def complete(self, *, system: str, user: str, max_tokens: int) -> str:
        try:
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except anthropic.APIError as e:  # includes 401/429/5xx
            raise LLMError(f"Anthropic API error: {e}") from e

        text = "".join(b.text for b in resp.content if b.type == "text")
        if not text.strip():
            raise LLMError(
                "Anthropic returned no text "
                + (f"(stop_reason={resp.stop_reason})." if resp.stop_reason else ".")
            )
        return text
