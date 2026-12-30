from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    root: Path
    secret_key: str
    groq_api_key: str
    groq_model: str
    embedding_model: str
    max_upload_size: int
    chunk_size: int
    chunk_overlap: int
    retrieval_k: int

    @property
    def upload_dir(self) -> Path:
        return self.root / "uploads"

    @property
    def vectorstore_dir(self) -> Path:
        return self.root / "vectorstore"

    @property
    def database_path(self) -> Path:
        return self.root / "database" / "app.db"

    def prepare_directories(self) -> None:
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.vectorstore_dir.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls, root: Path | None = None) -> "Settings":
        project_root = (root or Path(__file__).resolve().parent).resolve()
        secret_key = os.getenv("SECRET_KEY")
        return cls(
            root=project_root,
            secret_key=secret_key or secrets.token_hex(32),
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            embedding_model=os.getenv(
                "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
            ),
            max_upload_size=int(os.getenv("MAX_UPLOAD_SIZE", str(16 * 1024 * 1024))),
            chunk_size=int(os.getenv("CHUNK_SIZE", "1000")),
            chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "150")),
            retrieval_k=int(os.getenv("RETRIEVAL_K", "5")),
        )
