from __future__ import annotations

import hashlib
import logging
import uuid
from pathlib import Path
from typing import BinaryIO

from config import Settings
from database.db_manager import DatabaseManager
from services.document_loader import ALLOWED_EXTENSIONS, load_document
from services.text_splitter import split_pages
from services.vector_store import VectorStore

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(self, settings: Settings, database: DatabaseManager):
        self.settings = settings
        self.database = database
        self._vector_store: VectorStore | None = None

    @property
    def vector_store(self) -> VectorStore:
        if self._vector_store is None:
            self._vector_store = VectorStore(
                self.settings.vectorstore_dir, self.settings.embedding_model
            )
        return self._vector_store

    def ingest(self, original_name: str, stream: BinaryIO) -> dict:
        filename = Path(original_name).name
        extension = Path(filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError("Only PDF, TXT, and DOCX files are supported.")

        data = stream.read(self.settings.max_upload_size + 1)
        if not data:
            raise ValueError("The selected file is empty.")
        if len(data) > self.settings.max_upload_size:
            raise ValueError(
                f"That file is too large. The limit is {self.settings.max_upload_size // (1024 * 1024)} MB."
            )

        content_hash = hashlib.sha256(data).hexdigest()
        existing = self.database.find_document_by_hash(content_hash)
        if existing:
            return {"duplicate": True, "document": existing}

        document_id = str(uuid.uuid4())
        stored_filename = f"{document_id}{extension}"
        stored_path = self.settings.upload_dir / stored_filename
        stored_path.write_bytes(data)
        vector_attempted = False
        try:
            pages = load_document(stored_path, filename)
            chunks = split_pages(
                pages,
                document_id,
                filename,
                self.settings.chunk_size,
                self.settings.chunk_overlap,
            )
            if not chunks:
                raise ValueError(f"No text chunks could be created from {filename}.")
            vector_attempted = True
            self.vector_store.add_documents(chunks, document_id)
            self.database.add_document(
                document_id, filename, stored_filename, content_hash
            )
        except Exception:
            if vector_attempted:
                try:
                    self.vector_store.delete_document(document_id)
                except Exception:
                    logger.exception(
                        "Could not roll back vector records for document %s",
                        document_id,
                    )
            stored_path.unlink(missing_ok=True)
            raise

        return {
            "duplicate": False,
            "document": {
                "id": document_id,
                "filename": filename,
            },
        }

    def delete(self, document_id: str) -> bool:
        document = self.database.get_document(document_id)
        if document is None:
            raise KeyError(document_id)
        self.vector_store.delete_document(document_id)
        self.database.delete_document(document_id)
        stored_path = self.settings.upload_dir / document["stored_filename"]
        stored_path.unlink(missing_ok=True)
        return True

