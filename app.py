from __future__ import annotations

import logging
import webbrowser
from typing import Any

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from config import Settings
from database.db_manager import DatabaseManager

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    document_service: Any | None = None,
    rag_pipeline: Any | None = None,
    code_explainer: Any | None = None,
    error_analyzer: Any | None = None,
) -> Flask:
    settings = settings or Settings.from_env()
    settings.prepare_directories()

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.secret_key,
        MAX_CONTENT_LENGTH=settings.max_upload_size + 64 * 1024,
        JSON_SORT_KEYS=False,
    )

    database = DatabaseManager(settings.database_path)
    database.initialize()
    app.extensions["database"] = database

    services: dict[str, Any] = {
        "documents": document_service,
        "rag": rag_pipeline,
        "code": code_explainer,
        "errors": error_analyzer,
    }

    def get_service(key: str) -> Any:
        if services[key] is None:
            if key == "documents":
                from services.document_service import DocumentService

                services[key] = DocumentService(settings, database)
            elif key == "rag":
                from services.rag_pipeline import RAGPipeline

                services[key] = RAGPipeline(settings)
            elif key == "code":
                from services.code_explainer import CodeExplainer

                services[key] = CodeExplainer(settings)
            else:
                from services.error_analyzer import ErrorAnalyzer

                services[key] = ErrorAnalyzer(settings)
        return services[key]

    def bad_request(message: str, status: int = 400):
        return jsonify({"error": message}), status

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/documents")
    def list_documents():
        return jsonify({"documents": database.list_documents()})

    @app.post("/api/documents")
    def upload_document():
        uploaded = request.files.get("file")
        if uploaded is None or not uploaded.filename:
            return bad_request("Choose a PDF, TXT, or DOCX file to upload.")
        try:
            result = get_service("documents").ingest(
                uploaded.filename, uploaded.stream
            )
        except ValueError as exc:
            return bad_request(str(exc))
        return jsonify(result), 201 if not result.get("duplicate") else 200

    @app.delete("/api/documents/<document_id>")
    def delete_document(document_id: str):
        try:
            deleted = get_service("documents").delete(document_id)
        except KeyError:
            return bad_request("That document was not found.", 404)
        return jsonify({"deleted": deleted})

    @app.get("/api/conversations")
    def list_conversations():
        return jsonify({"conversations": database.list_conversations()})

    @app.post("/api/conversations")
    def create_conversation():
        conversation = database.create_conversation()
        return jsonify(conversation), 201

    @app.get("/api/conversations/<conversation_id>")
    def get_conversation(conversation_id: str):
        conversation = database.get_conversation(conversation_id)
        if conversation is None:
            return bad_request("That conversation was not found.", 404)
        return jsonify(conversation)

    @app.delete("/api/conversations/<conversation_id>")
    def delete_conversation(conversation_id: str):
        if not database.delete_conversation(conversation_id):
            return bad_request("That conversation was not found.", 404)
        return jsonify({"deleted": True})

    @app.post("/api/chat")
    def chat():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return bad_request("Send a JSON object with your question.")
        question = payload.get("question", "")
        if not isinstance(question, str) or not question.strip():
            return bad_request("Enter a question before sending.")

        conversation_id = payload.get("conversation_id")
        if conversation_id is not None and not isinstance(conversation_id, str):
            return bad_request("The conversation identifier is invalid.")
        if conversation_id and database.get_conversation(conversation_id) is None:
            return bad_request("That conversation was not found.", 404)

        if not conversation_id:
            conversation_id = database.create_conversation()["id"]

        history = database.get_recent_messages(conversation_id, limit=8)
        try:
            result = get_service("rag").answer(question.strip(), history)
        except (ValueError, RuntimeError) as exc:
            return bad_request(str(exc), 503)

        database.add_message(conversation_id, "user", question.strip())
        database.add_message(
            conversation_id,
            "assistant",
            result["answer"],
            sources=result.get("sources", []),
        )
        database.update_conversation_title(conversation_id, question.strip())
        return jsonify({"conversation_id": conversation_id, **result})

    @app.post("/api/explain")
    def explain_code():
        payload = request.get_json(silent=True)
        code = payload.get("code") if isinstance(payload, dict) else None
        if not isinstance(code, str) or not code.strip():
            return bad_request("Paste some Python code to explain.")
        try:
            answer = get_service("code").explain(code)
        except (ValueError, RuntimeError) as exc:
            return bad_request(str(exc), 503)
        return jsonify({"answer": answer})

    @app.post("/api/debug")
    def debug_error():
        payload = request.get_json(silent=True)
        error = payload.get("error") if isinstance(payload, dict) else None
        if not isinstance(error, str) or not error.strip():
            return bad_request("Paste an error message or traceback to analyze.")
        code = payload.get("code", "")
        if not isinstance(code, str):
            return bad_request("The optional code value must be text.")
        try:
            answer = get_service("errors").analyze(error, code)
        except (ValueError, RuntimeError) as exc:
            return bad_request(str(exc), 503)
        return jsonify({"answer": answer})

    @app.errorhandler(RequestEntityTooLarge)
    def upload_too_large(_error):
        return bad_request(
            f"That file is too large. The limit is {settings.max_upload_size // (1024 * 1024)} MB.",
            413,
        )

    @app.errorhandler(500)
    def internal_error(error):
        logger.exception("Unhandled application error: %s", error)
        return jsonify({"error": "The server could not complete that request."}), 500

    return app


app = create_app()


if __name__ == "__main__":
    url = "http://127.0.0.1:5000"
    webbrowser.open(url)
    app.run(host="127.0.0.1", port=5000, debug=False)
