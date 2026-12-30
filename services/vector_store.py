from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document

from services.embedding_service import create_embeddings


class VectorStore:
    def __init__(self, directory: Path, embedding_model: str):
        self.store = Chroma(
            collection_name="programming_documentation",
            persist_directory=str(directory),
            embedding_function=create_embeddings(embedding_model),
        )

    def add_documents(self, documents: list[Document], document_id: str) -> None:
        if documents:
            ids = [f"{document_id}-{index}" for index in range(len(documents))]
            self.store.add_documents(documents, ids=ids)

    def search(self, query: str, limit: int) -> list[Document]:
        return self.store.similarity_search(query, k=limit)

    def delete_document(self, document_id: str) -> None:
        self.store.delete(where={"doc_id": document_id})

    def delete_documents(self, document_ids: list[str]) -> None:
        for document_id in document_ids:
            self.delete_document(document_id)

    def search_with_scores(self, query: str, limit: int) -> list[tuple[Document, float]]:
        return self.store.similarity_search_with_relevance_scores(query, k=limit)

