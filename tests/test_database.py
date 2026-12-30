from pathlib import Path
import sqlite3
import tempfile
import unittest

from database.db_manager import DatabaseManager


class DatabaseManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = DatabaseManager(Path(self.temp_dir.name) / "app.db")
        self.database.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_document_hash_is_unique_and_document_can_be_removed(self):
        self.database.add_document("doc-1", "guide.txt", "doc-1.txt", "same-hash")
        self.assertEqual(
            self.database.find_document_by_hash("same-hash")["id"], "doc-1"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.add_document("doc-2", "copy.txt", "doc-2.txt", "same-hash")
        self.assertTrue(self.database.delete_document("doc-1"))
        self.assertIsNone(self.database.get_document("doc-1"))

    def test_conversation_messages_reopen_and_delete(self):
        conversation = self.database.create_conversation()
        conversation_id = conversation["id"]
        self.database.add_message(conversation_id, "user", "How does Flask route?")
        self.database.add_message(
            conversation_id,
            "assistant",
            "A route maps a URL.",
            sources=[{"label": "D1", "filename": "guide.txt", "page": 1}],
        )
        self.database.update_conversation_title(conversation_id, "How does Flask route?")

        reopened = self.database.get_conversation(conversation_id)
        self.assertEqual(reopened["title"], "How does Flask route?")
        self.assertEqual(len(reopened["messages"]), 2)
        self.assertEqual(reopened["messages"][1]["sources"][0]["label"], "D1")
        self.assertEqual(
            self.database.get_recent_messages(conversation_id, limit=1)[0]["role"],
            "assistant",
        )
        self.assertTrue(self.database.delete_conversation(conversation_id))
        self.assertIsNone(self.database.get_conversation(conversation_id))


if __name__ == "__main__":
    unittest.main()
