"""The only module that contacts a model (docs/SPEC.md, section 8)."""

import os
from pathlib import Path

import httpx

from app.participants import Message
from app.workflow import ModelError, Reply

URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_NAME = "OPENROUTER_API_KEY"
ENV_FILE = Path(__file__).parent.parent / ".env"

# The same settings for every participant, in both versions.
SETTINGS = {
    "response_format": {"type": "json_object"},
    "reasoning": {"effort": "low"},
    "max_tokens": 16000,  # includes the model's reasoning, and caps the cost of 1 call
}


def read_key(env_file: Path = ENV_FILE) -> str | None:
    """Return the API key from the environment, or else from the .env file."""
    if key := os.environ.get(KEY_NAME, "").strip():
        return key
    if env_file.is_file():
        for line in env_file.read_text("utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == KEY_NAME:
                return value.strip().strip("\"'") or None
    return None


class OpenRouterClient:
    def __init__(self, key: str, transport: httpx.AsyncBaseTransport | None = None):
        self._key = key
        self._transport = transport

    def __repr__(self) -> str:
        return "OpenRouterClient()"

    async def complete(self, model: str, messages: list[Message]) -> Reply:
        """Ask 1 model. Its name is sent alone, so OpenRouter cannot choose another."""
        # The workflow sets the time limit for the whole call.
        async with httpx.AsyncClient(transport=self._transport, timeout=None) as http:
            response = await http.post(
                URL,
                headers={"Authorization": f"Bearer {self._key}"},
                json={"model": model, "messages": messages, **SETTINGS},
            )
        if response.status_code != 200:
            raise ModelError(f"HTTP {response.status_code}")
        try:
            data = response.json()
            # OpenRouter can report a model's failure inside a reply with status 200.
            if data.get("error") or data["choices"][0].get("error"):
                raise ModelError("the model reported an error")
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            return Reply(
                text=text if isinstance(text, str) else "",
                model=data.get("model"),
                input_tokens=usage.get("prompt_tokens"),
                output_tokens=usage.get("completion_tokens"),
                cost=usage.get("cost"),
            )
        except (ValueError, LookupError, TypeError, AttributeError):
            raise ModelError("unreadable reply") from None
