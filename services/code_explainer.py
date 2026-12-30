from __future__ import annotations

from config import Settings
from services.llm import create_chat_model, invoke_text


class CodeExplainer:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._model = None

    def explain(self, code: str) -> str:
        if not code.strip():
            raise ValueError("Paste some Python code to explain.")
        if self._model is None:
            self._model = create_chat_model(self.settings)
        return invoke_text(
            self._model,
            "You are a patient Python tutor. Explain the purpose of the supplied code, "
            "identify its variables, functions, and classes, then walk through it "
            "line by line in beginner-friendly Markdown. Do not claim the code was run.",
            f"Explain this Python code:\n```python\n{code}\n```",
        )
