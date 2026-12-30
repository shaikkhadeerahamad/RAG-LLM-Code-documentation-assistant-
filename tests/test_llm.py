from pathlib import Path
import unittest

import httpx
from groq import RateLimitError
from langchain_groq import ChatGroq

from config import Settings
from services.llm import create_chat_model, invoke_messages


class GroqConfigurationTests(unittest.TestCase):
    def test_groq_model_requires_groq_api_key(self):
        settings = Settings(
            root=Path("."),
            secret_key="test",
            groq_api_key="",
            groq_model="openai/gpt-oss-120b",
            embedding_model="test-embedding",
            max_upload_size=1024,
            chunk_size=200,
            chunk_overlap=20,
            retrieval_k=3,
        )

        with self.assertRaisesRegex(RuntimeError, "GROQ_API_KEY"):
            create_chat_model(settings)

    def test_groq_model_uses_configured_key_and_model(self):
        settings = Settings(
            root=Path("."),
            secret_key="test",
            groq_api_key="test-groq-key",
            groq_model="test-model",
            embedding_model="test-embedding",
            max_upload_size=1024,
            chunk_size=200,
            chunk_overlap=20,
            retrieval_k=3,
        )

        model = create_chat_model(settings)

        self.assertIsInstance(model, ChatGroq)
        self.assertEqual(model.model_name, "test-model")
        self.assertEqual(model.groq_api_key.get_secret_value(), "test-groq-key")

    def test_groq_rate_limit_is_reported_as_a_service_error(self):
        class RateLimitedModel:
            def invoke(self, _messages):
                request = httpx.Request(
                    "POST", "https://api.groq.com/openai/v1/chat/completions"
                )
                response = httpx.Response(429, request=request)
                raise RateLimitError(
                    "quota exceeded",
                    response=response,
                    body={"error": "quota exceeded"},
                )

        with self.assertRaisesRegex(RuntimeError, "Groq rate limit exceeded"):
            invoke_messages(RateLimitedModel(), [])


if __name__ == "__main__":
    unittest.main()
