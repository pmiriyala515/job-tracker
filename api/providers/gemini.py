import os
import google.generativeai as genai
from .base import AIProvider

class GeminiProvider(AIProvider):
    def __init__(self, model: str):
        self._model = model
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not set")
        genai.configure(api_key=api_key)
    @property
    def name(self): return "gemini"
    @property
    def model(self): return self._model
    def generate(self, prompt: str, max_tokens: int = 4096) -> str:
        m = genai.GenerativeModel(self._model)
        resp = m.generate_content(
            prompt,
            generation_config={"max_output_tokens": max_tokens}
        )
        return resp.text
