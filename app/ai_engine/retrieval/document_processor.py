"""Text document processor: load, chunk, attach metadata.

Chunking strategy: split on blank lines (paragraphs), then merge
consecutive paragraphs until ~800 characters. This preserves the
sentence-level meaning of Vedic verses and commentary, which is
important because a chunk that breaks mid-verse loses its meaning.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path


TARGET_CHUNK_CHARS = 800
MAX_CHUNK_CHARS = 1200


@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict


def load_text(path: Path) -> str:
    """Load a .txt file, stripping OCR artifacts common in Archive.org texts."""
    text = path.read_text(encoding="utf-8", errors="replace")
    # Archive.org OCR often inserts form feeds and repeated blank lines.
    text = text.replace("\r\n", "\n").replace("\x0c", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(
    text: str,
    *,
    source: str,
    title: str | None = None,
    chapter: str | None = None,
) -> list[Chunk]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[Chunk] = []
    buffer: list[str] = []
    buffer_len = 0

    def flush() -> None:
        nonlocal buffer, buffer_len
        if not buffer:
            return
        body = "\n\n".join(buffer)
        chunk_id = hashlib.sha256(
            f"{source}|{len(chunks)}|{body[:64]}".encode()
        ).hexdigest()[:24]
        metadata = {
            "source": source,
            "title": title or source,
        }
        if chapter:
            metadata["chapter"] = chapter
        chunks.append(Chunk(id=chunk_id, text=body, metadata=metadata))
        buffer = []
        buffer_len = 0

    for para in paragraphs:
        if len(para) > MAX_CHUNK_CHARS:
            flush()
            for i in range(0, len(para), TARGET_CHUNK_CHARS):
                chunk = para[i : i + TARGET_CHUNK_CHARS]
                if chunk.strip():
                    chunks.append(
                        Chunk(
                            id=hashlib.sha256(
                                f"{source}|{len(chunks)}|{chunk[:64]}".encode()
                            ).hexdigest()[:24],
                            text=chunk.strip(),
                            metadata={
                                "source": source,
                                "title": title or source,
                            },
                        )
                    )
            continue
        if buffer_len + len(para) > TARGET_CHUNK_CHARS and buffer:
            flush()
        buffer.append(para)
        buffer_len += len(para)

    flush()
    return chunks