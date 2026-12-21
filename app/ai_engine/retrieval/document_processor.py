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
    # Text that is actually embedded. It carries a short "where am I"
    # prefix (book / chapter / sloka) that improves retrieval but is NOT
    # shown to the LLM or the user. Empty -> embed `text` as-is.
    embed_text: str = ""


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


# ---------------------------------------------------------------------------
# Structured parsing for scanned classical texts (BPHS-style)
# ---------------------------------------------------------------------------
#
# The BPHS scan has a regular layout that we can exploit so that every
# chunk knows WHERE it came from (chapter, sloka range, page) and WHAT it
# is (the verse translation, or the translator's own commentary):
#
#   * running headers   "Brihat Parasara Hora Sastra"   (OCR-garbled often)
#   * chapter markers   a line that is just "Chapter 17"
#   * page numbers      a lone number next to a header / chapter marker
#   * sloka starts      "11-17. ARGALA EFFECTS : ..."
#   * commentary        paragraphs starting with "Notes :"
#
# Anything that does not match these rules is treated as a continuation of
# the previous paragraph, so the parser degrades gracefully on noisy OCR.

_HEADER_RE = re.compile(r"^\s*Brihat\s+\S+\s+\S+\s+\S+\s*$", re.IGNORECASE)
_CHAPTER_RE = re.compile(r"^\s*Chapter\s+'?(\d{1,2})\s*$", re.IGNORECASE)
_PAGE_RE = re.compile(r"^\s*(\d{1,3})\s*$")
_SLOKA_RE = re.compile(r"^\s*(\d{1,3})(?:\s*[-\u2013\u2014]\s*(\d{1,3}))?\s*\.\s+(?=\S)")
_NOTES_RE = re.compile(r"^\s*Notes?\s*[:;.]", re.IGNORECASE)
_WEIRD_CHARS_RE = re.compile(r"[\^\*~|\\<>{}]")

MIN_CHUNK_CHARS = 350


@dataclass
class _Unit:
    kind: str  # "sloka" | "commentary" | "text"
    chapter: int
    page: int | None
    sloka_start: int | None
    sloka_end: int | None
    parts: list[str]


def _is_garbage(par: str) -> bool:
    """True for OCR noise such as scanned Sanskrit lines ("fa-TTOST I")."""
    compact = re.sub(r"\s+", "", par)
    if not compact:
        return True
    ascii_letters = sum(1 for c in compact if c.isascii() and c.isalpha())
    if ascii_letters / len(compact) < 0.55:
        return True
    words = par.split()
    weird = sum(1 for w in words if _WEIRD_CHARS_RE.search(w))
    if weird >= 2:
        return True

    def wordlike(w: str) -> bool:
        return (
            not _WEIRD_CHARS_RE.search(w)
            and re.search(r"[A-Za-z]{2,}", w) is not None
            and re.search(r"[AEIOUYaeiouy]", w) is not None
        )

    if len(words) >= 3 and sum(wordlike(w) for w in words) / len(words) < 0.5:
        return True
    return False


def _accept_chapter(current: int | None, n: int) -> bool:
    """Guard against OCR misreads: chapters only move forward by 0..2."""
    if current is None:
        return n <= 3
    return current <= n <= current + 2


def _accept_page(current: int | None, n: int) -> bool:
    if n < 1:
        return False
    return current is None or current <= n <= current + 6


_TOKEN_NOISE_RE = re.compile(r"[\^\*~|\\<>{}]|[a-z][A-Z]")


def _strip_noise_tokens(par: str) -> str:
    """Drop stray scanned-Sanskrit tokens glued into English text."""
    return " ".join(w for w in par.split() if not _TOKEN_NOISE_RE.search(w))


def _classify_lines(lines: list[str]) -> list[str]:
    """Label each line: B(lank) H(eader) C(hapter) P(age) T(ext)."""
    labels = []
    for line in lines:
        if not line.strip():
            labels.append("B")
        elif _HEADER_RE.match(line):
            labels.append("H")
        elif _CHAPTER_RE.match(line):
            labels.append("C")
        elif _PAGE_RE.match(line):
            labels.append("N")  # lone number; page only if next to H/C
        else:
            labels.append("T")
    nonblank = [i for i, lab in enumerate(labels) if lab != "B"]
    for pos, i in enumerate(nonblank):
        if labels[i] != "N":
            continue
        prev_l = labels[nonblank[pos - 1]] if pos > 0 else None
        next_l = labels[nonblank[pos + 1]] if pos + 1 < len(nonblank) else None
        labels[i] = "P" if (prev_l in ("H", "C") or next_l in ("H", "C")) else "T"
    return labels


def parse_structured_units(text: str) -> list[_Unit]:
    """Split a BPHS-style text into sloka / commentary units with metadata."""
    # Re-join words hyphenated across line breaks: "bene-\n fic" -> "benefic".
    text = re.sub(r"(?<=[A-Za-z])-[ \t]*\n[ \t]*(?=[a-z])", "", text)
    lines = text.split("\n")
    labels = _classify_lines(lines)

    # Front matter = everything before the first plausible chapter marker.
    first_chapter_idx = next(
        (
            i
            for i, lab in enumerate(labels)
            if lab == "C" and _accept_chapter(None, int(_CHAPTER_RE.match(lines[i]).group(1)))
        ),
        None,
    )
    if first_chapter_idx is None:
        return []

    units: list[_Unit] = []
    current: _Unit | None = None
    chapter: int | None = None
    page: int | None = None
    pending_page: int | None = None  # candidate seen while out of sequence
    # A page number is only trusted inside the chapter where it was read.
    # If the scan lacks page markers for a stretch, we store "unknown"
    # instead of carrying a stale page into the next chapter.
    page_fresh = False
    last_sloka_end: int | None = None
    para_lines: list[str] = []
    para_page: int | None = None

    def flush_paragraph() -> None:
        nonlocal current, last_sloka_end, para_lines, para_page
        if not para_lines:
            return
        par = " ".join(s.strip() for s in para_lines)
        par = re.sub(r"\s+", " ", par).strip()
        para_lines = []
        pg, para_page = para_page, None
        if chapter is None or not par or _is_garbage(par):
            return
        par = _strip_noise_tokens(par)
        if not par:
            return

        sm = _SLOKA_RE.match(par)
        if sm:
            start = int(sm.group(1))
            end = int(sm.group(2) or sm.group(1))
            plausible = (
                last_sloka_end is None
                or start == 1
                or last_sloka_end < start <= last_sloka_end + 8
            )
            if plausible and end >= start:
                last_sloka_end = end
                current = _Unit("sloka", chapter, pg, start, end, [par])
                units.append(current)
                return
        if _NOTES_RE.match(par):
            current = _Unit(
                "commentary", chapter, pg, last_sloka_end, last_sloka_end, [par]
            )
            # Commentary belongs to the sloka it follows.
            if units and units[-1].chapter == chapter and units[-1].sloka_start:
                current.sloka_start = units[-1].sloka_start
                current.sloka_end = units[-1].sloka_end
            units.append(current)
            return
        if current is not None and current.chapter == chapter:
            current.parts.append(par)
        else:
            current = _Unit("text", chapter, pg, None, None, [par])
            units.append(current)

    for i in range(first_chapter_idx, len(lines)):
        lab, line = labels[i], lines[i]
        if lab == "B":
            flush_paragraph()
        elif lab == "H":
            continue
        elif lab == "C":
            n = int(_CHAPTER_RE.match(line).group(1))
            if _accept_chapter(chapter, n):
                if n != chapter:
                    flush_paragraph()
                    chapter = n
                    last_sloka_end = None
                    current = None
                    page_fresh = False
        elif lab == "P":
            n = int(_PAGE_RE.match(line).group(1))
            if _accept_page(page, n):
                page, pending_page, page_fresh = n, None, True
            elif pending_page is not None and pending_page <= n <= pending_page + 6:
                # Two consecutive out-of-sequence reads that agree with each
                # other: the earlier accepted page was the OCR error. Re-sync.
                page, pending_page, page_fresh = n, None, True
            else:
                pending_page = n
        else:
            if not para_lines:
                para_page = page if page_fresh else None
            para_lines.append(line)
    flush_paragraph()
    return units


def _sloka_label(start: int | None, end: int | None) -> str | None:
    if start is None:
        return None
    if end is None or end == start:
        return str(start)
    return f"{start}-{end}"


def _split_sentences(text: str, limit: int) -> list[str]:
    """Split long text on sentence ends into pieces <= limit chars."""
    if len(text) <= limit:
        return [text]
    pieces: list[str] = []
    buf = ""
    for sent in re.split(r"(?<=[.;:?!])\s+", text):
        while len(sent) > limit:  # pathological: no punctuation at all
            cut = sent.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if buf:
                pieces.append(buf)
                buf = ""
            pieces.append(sent[:cut].strip())
            sent = sent[cut:].strip()
        if buf and len(buf) + 1 + len(sent) > limit:
            pieces.append(buf)
            buf = sent
        else:
            buf = f"{buf} {sent}".strip()
    if buf:
        pieces.append(buf)
    return pieces


# Clean chapter names for R. Santhanam's BPHS Vol I, transcribed from its own
# contents page (the OCR of that page is too noisy to parse automatically).
# Chapters whose title is not legible in the scan (11) are left out on purpose:
# a missing title is better than a wrong one in a citation.
BPHS_VOL1_CHAPTER_TITLES: dict[int, str] = {
    1: "The Creation",
    2: "Great Incarnations (Of The Lord)",
    3: "Planetary Characters And Description",
    4: "Zodiacal Signs Described",
    5: "Special Ascendants",
    6: "The Sixteen Divisions Of A Sign",
    7: "Divisional Consideration",
    8: "Aspects Of The Signs",
    9: "Evils At Birth",
    10: "Antidotes For Evils",
    12: "Effects Of First House",
    13: "Effects Of Second House",
    14: "Effects Of The 3rd House",
    15: "Effects Of The 4th House",
    16: "Effects Of The 5th House",
    17: "Effects Of The 6th House",
    18: "Effects Of The 7th House",
    19: "Effects Of The 8th House",
    20: "Effects Of The 9th House",
    21: "Effects Of The 10th House",
    22: "Effects Of The 11th House",
    23: "Effects Of The 12th House",
    24: "Effects Of The Bhava Lords",
    25: "Effects Of Non-Luminous Planets",
    26: "Evaluation Of Planetary Aspects",
    27: "Evaluation Of Strengths",
    28: "Ishta And Kashta Balas",
    29: "Bhava Padas",
    30: "Upa Pada",
    31: "Argala Or Planetary Intervention",
    32: "Planetary Karakatwas",
    33: "Effects Of Karakamsa",
    34: "Yoga Karakas",
    35: "Nabhasa Yogas",
    36: "Many Other Yogas",
    37: "Lunar Yogas",
    38: "Solar Yogas",
    39: "Raja Yogas",
    40: "Yogas For Royal Association",
    41: "Yogas For Wealth",
    42: "Combinations For Penury",
    43: "Longevity",
    44: "Maraka (Killer) Planets",
    45: "Avasthas Of Planets",
}


def chunk_structured(
    text: str,
    *,
    source: str,
    title: str | None = None,
    chapter_titles: dict[int, str] | None = None,
) -> list[Chunk]:
    """Chunk a BPHS-style text so every chunk carries citation metadata.

    Metadata keys (only set when known; Chroma rejects None values):
      source, title, chapter (int), chapter_title, sloka ("11-17"),
      page (int), kind ("sloka" | "commentary" | "text").
    """
    units = parse_structured_units(text)
    chapter_titles = chapter_titles or {}
    doc_title = title or source

    # Merge consecutive tiny units of the same chapter+kind so that very
    # short slokas still embed well, but never merge across kinds.
    merged: list[_Unit] = []
    for u in units:
        prev = merged[-1] if merged else None
        prev_len = len(" ".join(prev.parts)) if prev else 0
        if (
            prev is not None
            and prev.chapter == u.chapter
            and prev.kind == u.kind
            and u.kind != "commentary"
            and prev_len < MIN_CHUNK_CHARS
            and prev_len + len(" ".join(u.parts)) <= TARGET_CHUNK_CHARS
        ):
            prev.parts.extend(u.parts)
            prev.sloka_end = u.sloka_end if u.sloka_end is not None else prev.sloka_end
            continue
        merged.append(
            _Unit(u.kind, u.chapter, u.page, u.sloka_start, u.sloka_end, list(u.parts))
        )

    chunks: list[Chunk] = []
    for ordinal, u in enumerate(merged):
        body = " ".join(u.parts).strip()
        for piece_no, piece in enumerate(_split_sentences(body, TARGET_CHUNK_CHARS + 200)):
            # Skip fragments; unlabelled short text is usually a scanned
            # heading ("The Creation fa-TTOST I ll?ll"), not content.
            if len(piece) < 25 or (u.kind == "text" and len(piece) < 80):
                continue
            sloka = _sloka_label(u.sloka_start, u.sloka_end)
            metadata: dict = {
                "source": source,
                "title": doc_title,
                "chapter": u.chapter,
                "kind": u.kind,
            }
            ch_title = chapter_titles.get(u.chapter)
            if ch_title:
                metadata["chapter_title"] = ch_title
            if sloka:
                metadata["sloka"] = sloka
            if u.page is not None:
                metadata["page"] = u.page

            where = f"{doc_title} | Chapter {u.chapter}"
            if ch_title:
                where += f" ({ch_title})"
            if sloka:
                where += f" | sloka {sloka}"
            if u.kind == "commentary":
                where += " | translator's commentary"
            chunk_id = hashlib.sha256(
                f"{source}|{u.chapter}|{sloka}|{u.kind}|{ordinal}|{piece_no}|{piece[:64]}".encode()
            ).hexdigest()[:24]
            chunks.append(
                Chunk(
                    id=chunk_id,
                    text=piece,
                    metadata=metadata,
                    embed_text=f"{where}\n{piece}",
                )
            )
    return chunks


def looks_structured(text: str) -> bool:
    """True when the text has enough BPHS-style markers to parse."""
    chapters = len(re.findall(r"(?m)^\s*Chapter\s+'?\d{1,2}\s*$", text))
    slokas = len(re.findall(r"(?m)^\s*\d{1,3}(?:\s*[-\u2013]\s*\d{1,3})?\s*\.\s+\S", text))
    return chapters >= 3 and slokas >= 10


def chunk_document(
    text: str,
    *,
    source: str,
    title: str | None = None,
    chapter: str | None = None,
    chapter_titles: dict[int, str] | None = None,
) -> list[Chunk]:
    """Pick the best chunker: structured when markers exist, else generic."""
    if looks_structured(text):
        chunks = chunk_structured(
            text, source=source, title=title, chapter_titles=chapter_titles
        )
        if chunks:
            return chunks
    return chunk_text(text, source=source, title=title, chapter=chapter)
