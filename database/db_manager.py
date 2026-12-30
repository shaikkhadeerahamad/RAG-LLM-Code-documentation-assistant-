from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DatabaseManager:
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    stored_filename TEXT NOT NULL,
                    content_hash TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    sources_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS messages_conversation_idx
                    ON messages(conversation_id, id);
                CREATE INDEX IF NOT EXISTS conversations_updated_idx
                    ON conversations(updated_at DESC);
                """
            )

    def list_documents(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, filename, created_at FROM documents ORDER BY created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_document(self, document_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
        return dict(row) if row else None

    def find_document_by_hash(self, content_hash: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, filename, created_at FROM documents WHERE content_hash = ?",
                (content_hash,),
            ).fetchone()
        return dict(row) if row else None

    def add_document(
        self, document_id: str, filename: str, stored_filename: str, content_hash: str
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO documents
                   (id, filename, stored_filename, content_hash, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (document_id, filename, stored_filename, content_hash, _now()),
            )

    def delete_document(self, document_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM documents WHERE id = ?", (document_id,)
            )
        return cursor.rowcount > 0

    def create_conversation(self) -> dict[str, str]:
        conversation_id = str(uuid.uuid4())
        now = _now()
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO conversations (id, title, created_at, updated_at)
                   VALUES (?, ?, ?, ?)""",
                (conversation_id, "New conversation", now, now),
            )
        return {"id": conversation_id, "title": "New conversation", "updated_at": now}

    def list_conversations(self) -> list[dict[str, str]]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT id, title, updated_at FROM conversations
                   ORDER BY updated_at DESC"""
            ).fetchall()
        return [dict(row) for row in rows]

    def get_conversation(self, conversation_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            conversation = connection.execute(
                "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if conversation is None:
                return None
            messages = connection.execute(
                """SELECT id, role, content, sources_json, created_at FROM messages
                   WHERE conversation_id = ? ORDER BY id""",
                (conversation_id,),
            ).fetchall()
        return {
            **dict(conversation),
            "messages": [
                {
                    "id": row["id"],
                    "role": row["role"],
                    "content": row["content"],
                    "sources": json.loads(row["sources_json"]),
                    "created_at": row["created_at"],
                }
                for row in messages
            ],
        }

    def get_recent_messages(
        self, conversation_id: str, limit: int = 8
    ) -> list[dict[str, str]]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT role, content FROM messages WHERE conversation_id = ?
                   ORDER BY id DESC LIMIT ?""",
                (conversation_id, limit),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        sources: list[dict[str, Any]] | None = None,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO messages
                   (conversation_id, role, content, sources_json, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    conversation_id,
                    role,
                    content,
                    json.dumps(sources or []),
                    _now(),
                ),
            )
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (_now(), conversation_id),
            )

    def update_conversation_title(self, conversation_id: str, question: str) -> None:
        title = " ".join(question.split())
        if len(title) > 48:
            title = title[:45].rstrip() + "..."
        with self._connect() as connection:
            connection.execute(
                """UPDATE conversations SET title = ?, updated_at = ?
                   WHERE id = ? AND title = 'New conversation'""",
                (title or "New conversation", _now(), conversation_id),
            )

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM conversations WHERE id = ?", (conversation_id,)
            )
        return cursor.rowcount > 0
