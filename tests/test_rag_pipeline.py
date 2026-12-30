from pathlib import Path
from types import SimpleNamespace
import unittest

from config import Settings
from services.rag_pipeline import RAGPipeline


class FakeVectorStore:
    def search_with_scores(self, _query, _limit):
        document = SimpleNamespace(
            metadata={"source": "guide.txt", "page": 2, "chunk_index": 4},
            page_content="Flask routes map URLs to view functions.",
        )
        return [(document, 0.87)]


class FakeModel:
    def invoke(self, _messages):
        return SimpleNamespace(
            content="Routes connect URLs to view functions [D1]. Unsupported [D9]."
        )


class RAGPipelineTests(unittest.TestCase):
    def test_sources_are_returned_and_unknown_citations_are_removed(self):
        settings = Settings(
            root=Path("."),
            secret_key="test",
            groq_api_key="test",
            groq_model="test-model",
            embedding_model="test-embedding",
            max_upload_size=1024,
            chunk_size=200,
            chunk_overlap=20,
            retrieval_k=3,
        )
        pipeline = RAGPipeline(settings)
        pipeline._vector_store = FakeVectorStore()
        pipeline._model = FakeModel()

        result = pipeline.answer("How do routes work?")

        self.assertIn("[D1]", result["answer"])
        self.assertNotIn("[D9]", result["answer"])
        self.assertEqual(result["sources"][0]["filename"], "guide.txt")
        self.assertEqual(result["sources"][0]["page"], 2)


if __name__ == "__main__":
    unittest.main()
