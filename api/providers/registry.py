from .openrouter import OpenRouterProvider
from .gemini import GeminiProvider
from .base import AIProvider

AVAILABLE_PROVIDERS = {
    "openrouter": {
        "label": "OpenRouter",
        "models": [
            {"id": "anthropic/claude-sonnet-4-6",          "label": "Claude Sonnet 4.6 ⭐ ($3/$15)"},
            {"id": "deepseek/deepseek-v3.2",               "label": "DeepSeek V3.2 ($0.25/$0.40)"},
            {"id": "google/gemini-3-flash-preview",        "label": "Gemini 3 Flash Preview ($0.50/$3)"},
            {"id": "arcee-ai/arcee-trinity-large-preview", "label": "Arcee Trinity Large (Free)"},
            {"id": "meta-llama/llama-3.1-8b-instruct",    "label": "Llama 3.1 8B (Free)"},
        ],
        "default_model": "anthropic/claude-sonnet-4-6",
    },
    "gemini": {
        "label": "Google Gemini (Native)",
        "models": [
            {"id": "gemini-3.1-pro-preview",       "label": "Gemini 3.1 Pro (Preview)"},
            {"id": "gemini-3.1-flash-lite-preview", "label": "Gemini 3.1 Flash Lite (Preview)"},
            {"id": "gemini-2.5-pro",               "label": "Gemini 2.5 Pro"},
            {"id": "gemini-2.5-flash",             "label": "Gemini 2.5 Flash"},
        ],
        "default_model": "gemini-2.5-flash",
    },
}

def get_provider(provider_name: str, model: str) -> AIProvider:
    if provider_name == "openrouter":
        return OpenRouterProvider(model)
    elif provider_name == "gemini":
        return GeminiProvider(model)
    else:
        raise ValueError(f"Unknown provider: {provider_name}")
