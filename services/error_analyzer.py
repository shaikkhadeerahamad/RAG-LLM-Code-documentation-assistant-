from __future__ import annotations

from config import Settings
from services.llm import create_chat_model, invoke_text


class ErrorAnalyzer:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._model = None

    def analyze(self, error: str, code: str = "") -> str:
        if not error.strip():
            raise ValueError("Paste an error message or traceback to analyze.")
        if self._model is None:
            self._model = create_chat_model(self.settings)
        context = f"\n\nRelated code:\n```python\n{code}\n```" if code.strip() else ""
        return invoke_text(
            self._model,
            "You are a careful Python debugging assistant. Explain the likely cause "
            "of the supplied error in plain language, distinguish facts from guesses, "
            "suggest a corrected code snippet when possible, and give concrete "
            "debugging steps. Never claim to have run the code.",
            f"Analyze this error or traceback:\n```\n{error}\n```{context}",
        )
