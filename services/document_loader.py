from __future__ import annotations

from pathlib import Path

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


def load_document(path: Path, original_name: str) -> list[dict[str, str | int]]:
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF, TXT, and DOCX files are supported.")

    try:
        if extension == ".pdf":
            from pypdf import PdfReader

            pages = PdfReader(str(path)).pages
            content = [
                {"text": page.extract_text() or "", "page": index}
                for index, page in enumerate(pages, start=1)
            ]
        elif extension == ".docx":
            from docx import Document as WordDocument

            document = WordDocument(str(path))
            text = "\n".join(
                paragraph.text for paragraph in document.paragraphs if paragraph.text
            )
            content = [{"text": text, "page": 1}]
        else:
            text = path.read_text(encoding="utf-8-sig")
            content = [{"text": text, "page": 1}]
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError(f"Could not read {original_name}: {exc}") from exc
    except Exception as exc:
        raise ValueError(
            f"Could not extract text from {original_name}. Check that the file is valid and readable."
        ) from exc

    if not any(str(page["text"]).strip() for page in content):
        raise ValueError(
            f"No readable text was found in {original_name}. Scanned PDFs need OCR before upload."
        )
    return content
