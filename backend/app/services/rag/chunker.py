from dataclasses import dataclass
import re


@dataclass
class TextChunk:
    chunk_index: int
    section_label: str
    content: str


_SECTION_HEADING_RE = re.compile(
    r"^(?:\[Page \d+\]|(?:Section|Sec\.?|Chapter)\s+[\d.]+[^\n]*)$",
    re.IGNORECASE | re.MULTILINE,
)


def split_into_chunks(
    text: str,
    max_chars: int = 850,
    overlap_chars: int = 140,
) -> list[TextChunk]:
    """Split cleaned text into overlapping semantic chunks with detected section labels."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        return []

    chunks: list[TextChunk] = []
    current_parts: list[str] = []
    current_len = 0
    active_section = "Section 1"

    def _flush() -> None:
        nonlocal current_parts, current_len
        if not current_parts:
            return
        body = "\n\n".join(current_parts).strip()
        if body:
            chunks.append(
                TextChunk(
                    chunk_index=len(chunks),
                    section_label=active_section[:120],
                    content=body,
                )
            )
        # Keep tail overlap for continuity across chunk boundaries
        if overlap_chars > 0 and body:
            tail = body[-overlap_chars:].strip()
            space_idx = tail.find(" ")
            tail_clean = tail[space_idx + 1 :].strip() if space_idx != -1 else tail
            current_parts = [tail_clean] if tail_clean else []
            current_len = len(tail_clean)
        else:
            current_parts = []
            current_len = 0

    for para in paragraphs:
        heading_match = _SECTION_HEADING_RE.search(para)
        if heading_match:
            active_section = heading_match.group(0).strip("[] ")

        if len(para) > max_chars:
            # Split oversized single paragraph along sentence boundaries
            sentences = re.split(r"(?<=[.!?])\s+", para)
            for sent in sentences:
                sent = sent.strip()
                if not sent:
                    continue
                if current_len + len(sent) + 2 > max_chars and current_parts:
                    _flush()
                current_parts.append(sent)
                current_len += len(sent) + 2
        else:
            if current_len + len(para) + 2 > max_chars and current_parts:
                _flush()
            current_parts.append(para)
            current_len += len(para) + 2

    if current_parts:
        body = "\n\n".join(current_parts).strip()
        if body and (not chunks or body != chunks[-1].content):
            chunks.append(
                TextChunk(
                    chunk_index=len(chunks),
                    section_label=active_section[:120],
                    content=body,
                )
            )

    return chunks
