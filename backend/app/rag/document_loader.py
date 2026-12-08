from pathlib import Path
from fastapi import HTTPException, status
from docx import Document
from pypdf import PdfReader

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


def validate_file_extension(filename: str) -> str:
    """Ensure the uploaded file has a supported extension (.pdf, .txt, .docx)."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported file type '{ext or 'unknown'}'. "
                "Allowed types: .pdf, .txt, .docx."
            ),
        )
    return ext


def extract_text_from_file(file_path: Path) -> str:
    """Extract plain text from PDF, TXT, or DOCX documents."""
    ext = validate_file_extension(file_path.name)

    try:
        if ext == ".txt":
            try:
                text = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = file_path.read_text(encoding="latin-1")
        elif ext == ".pdf":
            reader = PdfReader(str(file_path))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages)
        elif ext == ".docx":
            doc = Document(str(file_path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            text = "\n".join(paragraphs)
        else:
            text = ""
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not extract text from '{file_path.name}': {exc}",
        ) from exc

    cleaned = text.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No readable text was found in '{file_path.name}'.",
        )
    return cleaned


def split_text_into_chunks(text: str, chunk_size: int = 700, overlap: int = 120) -> list[str]:
    """Split document text into overlapping chunks for semantic embedding."""
    normalized = " ".join(text.split())
    if not normalized:
        return []
    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(normalized):
        chunk = normalized[start : start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(normalized):
            break
        start += step
    return chunks
