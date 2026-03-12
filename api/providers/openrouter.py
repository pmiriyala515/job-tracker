import os
from openai import OpenAI
from .base import AIProvider

class OpenRouterProvider(AIProvider):
    def __init__(self, model: str):
        self._model = model
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY not set")
        self._client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        )
    @property
    def name(self): return "openrouter"
    @property
    def model(self): return self._model
    def generate(self, prompt: str, max_tokens: int = 4096) -> str:
        resp = self._client.chat.completions.create(
            model=self._model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content
