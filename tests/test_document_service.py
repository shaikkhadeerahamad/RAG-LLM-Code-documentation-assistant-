from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from config import Settings
from database.db_manager import DatabaseManager
from services.document_service import DocumentService


class FakeVectorStore:
    def __init__(self):
        self.added = []
        self.deleted = []

    def add_documents(self, documents, document_id):
        self.added.append((documents, document_id))

    def delete_document(self, document_id):
        self.deleted.append(document_id)


class DocumentServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.settings = Settings(
            root=Path(self.temp_dir.name),
            secret_key="test",
            groq_api_key="test",
            groq_model="test-model",
            embedding_model="test-embedding",
            max_upload_size=1024,
            chunk_size=200,
            chunk_overlap=20,
            retrieval_k=3,
        )
        self.settings.prepare_directories()
        self.database = DatabaseManager(self.settings.database_path)
        self.database.initialize()
        self.service = DocumentService(self.settings, self.database)
        self.vector_store = FakeVectorStore()
        self.service._vector_store = self.vector_store

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_upload_is_deduplicated_and_stored_with_a_safe_name(self):
        content = b"Flask routes map URLs to view functions."
        result = self.service.ingest(r"..\private\guide.txt", BytesIO(content))
        duplicate = self.service.ingest("renamed.txt", BytesIO(content))

        self.assertFalse(result["duplicate"])
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(len(self.vector_store.added), 1)
        stored = self.database.get_document(result["document"]["id"])
        self.assertEqual(stored["filename"], "guide.txt")
        self.assertNotIn("private", stored["stored_filename"])

    def test_invalid_types_and_oversized_uploads_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Only PDF, TXT, and DOCX"):
            self.service.ingest("notes.md", BytesIO(b"not supported"))
        with self.assertRaisesRegex(ValueError, "too large"):
            self.service.ingest("large.txt", BytesIO(b"x" * 1025))
        self.assertEqual(self.vector_store.added, [])


if __name__ == "__main__":
    unittest.main()
