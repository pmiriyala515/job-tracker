from abc import ABC, abstractmethod

class AIProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 4096) -> str:
        """Generate text. Returns raw string."""
        ...
    @property
    @abstractmethod
    def name(self) -> str: ...
    @property
    @abstractmethod
    def model(self) -> str: ...
