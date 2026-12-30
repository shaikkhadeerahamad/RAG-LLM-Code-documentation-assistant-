from pathlib import Path
import tempfile
import unittest

from app import create_app
from config import Settings


class FakeRAGPipeline:
    def answer(self, question, history):
        return {
            "answer": f"Grounded answer for: {question}",
            "sources": [
                {
                    "label": "D1",
                    "filename": "guide.txt",
                    "page": 1,
                    "chunk": 0,
                    "excerpt": "A route maps a URL.",
                }
            ],
        }


class ApplicationRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        settings = Settings(
            root=Path(self.temp_dir.name),
            secret_key="test-key",
            groq_api_key="test-key",
            groq_model="test-model",
            embedding_model="test-embedding",
            max_upload_size=1024,
            chunk_size=200,
            chunk_overlap=20,
            retrieval_k=3,
        )
        self.app = create_app(settings, rag_pipeline=FakeRAGPipeline())
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_dashboard_and_chat_history_round_trip(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        response = self.client.post(
            "/api/chat", json={"question": "What is a Flask route?"}
        )
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertIn("Grounded answer", result["answer"])
        self.assertEqual(result["sources"][0]["filename"], "guide.txt")

        history = self.client.get(
            f"/api/conversations/{result['conversation_id']}"
        ).get_json()
        self.assertEqual(len(history["messages"]), 2)
        self.assertEqual(
            history["messages"][1]["sources"][0]["label"], "D1"
        )

    def test_chat_rejects_an_empty_question(self):
        response = self.client.post("/api/chat", json={"question": "  "})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Enter a question", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
