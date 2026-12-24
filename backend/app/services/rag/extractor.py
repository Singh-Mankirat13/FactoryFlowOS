from dataclasses import dataclass
from pathlib import Path
import re

from docx import Document as DocxDocument
from fastapi import HTTPException, status
from pypdf import PdfReader

from app.core.config import settings

SUPPORTED_FORMATS = {".pdf": "PDF", ".docx": "DOCX", ".txt": "TXT"}


@dataclass
class ExtractedDocument:
    text: str
    file_format: str
    page_count: int


def clean_extracted_text(raw: str) -> str:
    """Normalize whitespace and strip control artifacts while keeping paragraph breaks."""
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def validate_upload(filename: str, content_bytes: bytes) -> str:
    """Validate supported extension and upload size limit; return normalized format string."""
    ext = Path(filename or "").suffix.lower()
    if ext not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported document format. Allowed formats: PDF, DOCX, TXT.",
        )
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(content_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )
    return SUPPORTED_FORMATS[ext]


def extract_text_from_file(file_path: Path, file_format: str) -> ExtractedDocument:
    """Extract and clean text from PDF, DOCX, or TXT files."""
    if file_format == "TXT":
        try:
            raw = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raw = file_path.read_text(encoding="latin-1")
        cleaned = clean_extracted_text(raw)
        if not cleaned:
            raise ValueError("TXT document contains no extractable text.")
        return ExtractedDocument(text=cleaned, file_format="TXT", page_count=1)

    if file_format == "PDF":
        reader = PdfReader(str(file_path))
        pages: list[str] = []
        for idx, page in enumerate(reader.pages, start=1):
            page_txt = clean_extracted_text(page.extract_text() or "")
            if page_txt:
                pages.append(f"[Page {idx}]\n{page_txt}")
        combined = "\n\n".join(pages).strip()
        if not combined:
            raise ValueError("PDF contains no extractable text layer.")
        return ExtractedDocument(text=combined, file_format="PDF", page_count=len(reader.pages))

    if file_format == "DOCX":
        doc = DocxDocument(str(file_path))
        paras = [clean_extracted_text(p.text) for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(clean_extracted_text(c.text) for c in row.cells if c.text.strip())
                if row_txt:
                    paras.append(row_txt)
        combined = "\n\n".join(paras).strip()
        if not combined:
            raise ValueError("DOCX document contains no readable paragraphs or tables.")
        return ExtractedDocument(text=combined, file_format="DOCX", page_count=1)

    raise ValueError(f"Unsupported format: {file_format}")
