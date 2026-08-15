"""DeepSeek via its OpenAI-compatible API (DeepSeekProvider)."""
from openai import BadRequestError, OpenAI

from .base import LLMError

DEEPSEEK_BASE_URL = "https://api.deepseek.com"


class DeepSeekProvider:
    name = "deepseek"

    def __init__(self, api_key: str, model: str):
        self.model = model
        self._client = OpenAI(api_key=api_key, base_url=DEEPSEEK_BASE_URL)

    def complete(self, *, system: str, user: str, max_tokens: int) -> str:
        kwargs = dict(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        # DeepSeek v4 models default to THINKING mode, which can leave
        # `message.content` empty and put text in `reasoning_content`. Disable
        # thinking for direct, token-cheap answers. If a deployment doesn't
        # support the toggle, retry in default mode.
        try:
            resp = self._client.chat.completions.create(
                **kwargs, extra_body={"thinking": {"type": "disabled"}}
            )
        except BadRequestError as e:
            if "thinking" in str(getattr(e, "body", "") or e.message).lower():
                resp = self._client.chat.completions.create(**kwargs)
            else:
                raise LLMError(f"DeepSeek API error: {e}") from e
        except Exception as e:
            raise LLMError(f"DeepSeek API error: {e}") from e

        choice = resp.choices[0]
        content = (choice.message.content or "").strip()
        if not content:
            # Safety net: some modes still return the answer via reasoning_content.
            content = (
                getattr(choice.message, "reasoning_content", None) or ""
            ).strip()
        if not content:
            raise LLMError(
                f"DeepSeek returned an empty response "
                f"(model={self.model}, finish_reason={choice.finish_reason})."
            )
        return content
