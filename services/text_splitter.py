from __future__ import annotations

from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_pages(
    pages: list[dict[str, Any]],
    document_id: str,
    filename: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )
    texts = [str(page["text"]) for page in pages]
    metadatas = [
        {
            "doc_id": document_id,
            "source": filename,
            "page": int(page["page"]),
        }
        for page in pages
    ]
    chunks = splitter.create_documents(texts, metadatas=metadatas)
    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = index
    return chunks
