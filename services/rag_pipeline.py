from __future__ import annotations

import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from config import Settings
from services.llm import create_chat_model, invoke_messages
from services.vector_store import VectorStore

SYSTEM_PROMPT = """You are a beginner-friendly programming documentation assistant.
Answer the user's programming question primarily from the supplied uploaded-document
excerpts. Use only citations such as [D1] that appear in those excerpts. Never invent
document facts or citations. If the excerpts do not contain enough information, say so
clearly, then distinguish any general programming guidance from what the documents say.
When useful, give correct, concise examples for Python, Flask, or Django."""


class RAGPipeline:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._vector_store: VectorStore | None = None
        self._model = None

    @property
    def vector_store(self) -> VectorStore:
        if self._vector_store is None:
            self._vector_store = VectorStore(
                self.settings.vectorstore_dir, self.settings.embedding_model
            )
        return self._vector_store

    @property
    def model(self):
        if self._model is None:
            self._model = create_chat_model(self.settings)
        return self._model

    def answer(
        self, question: str, history: list[dict[str, str]] | None = None
    ) -> dict[str, Any]:
        if not self.settings.groq_api_key:
            raise RuntimeError(
                "Add your Groq API key to the GROQ_API_KEY setting in .env to use AI features."
            )

        matches = self.vector_store.search_with_scores(
            question, self.settings.retrieval_k
        )
        excerpts: list[str] = []
        sources: list[dict[str, Any]] = []
        for index, (document, _score) in enumerate(matches, start=1):
            label = f"D{index}"
            metadata = document.metadata
            source = {
                "label": label,
                "filename": metadata.get("source", "Unknown document"),
                "page": metadata.get("page"),
                "chunk": metadata.get("chunk_index"),
                "excerpt": document.page_content[:500],
            }
            excerpts.append(
                f"[{label}] File: {source['filename']}; page: {source['page']}\n"
                f"{document.page_content}"
            )
            sources.append(source)

        if not excerpts:
            context = "No uploaded-document excerpts are available."
        else:
            context = "\n\n---\n\n".join(excerpts)

        prompt = (
            f"Conversation context:\n{self._format_history(history or [])}\n\n"
            f"Uploaded-document excerpts:\n{context}\n\n"
            f"Question:\n{question}"
        )
        answer = invoke_messages(
            self.model,
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ],
        )
        valid_labels = {source["label"] for source in sources}
        answer = re.sub(
            r"\[D\d+\]",
            lambda match: match.group(0)
            if match.group(0)[1:-1] in valid_labels
            else "",
            answer,
        )
        return {"answer": answer, "sources": sources}

    @staticmethod
    def _format_history(history: list[dict[str, str]]) -> str:
        if not history:
            return "This is the start of the conversation."
        return "\n".join(
            f"{item['role'].capitalize()}: {item['content']}" for item in history
        )

