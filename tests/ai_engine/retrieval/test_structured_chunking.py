"""Structured BPHS chunking: chapter / sloka / page / kind metadata."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.ai_engine.retrieval.citations import (
    build_sources,
    cited_ids,
    format_label,
)
from app.ai_engine.retrieval.document_processor import (
    BPHS_VOL1_CHAPTER_TITLES,
    chunk_document,
    chunk_text,
    looks_structured,
)

SAMPLE = """
Contents

Chapter 1

The Creation

17

Brihat Parasara Hora Sastra

1-4. Offering his obeisance to all-knowing sage Parasara and with folded hands,
Maitreya said, O Venerable, Astrology is the supreme limb of the Vedas and
has three divisions, viz. Hora, Ganita and Samhita.

Notes : Maitreya was Parasara's ardent disciple and the translator adds that
Parasara was the father of Veda Vyasa according to tradition.

5-8. Parasara answered, O Brahmin, your query about the creation of the
universe is excellent and I shall now explain it in detail to you.

Chapter 2

18

Brihat Parasara Hora Sastra

1. Parasara : O Brahmin, the four incarnations, viz. Rama, Krishna, Narasimha
and Varaha, are the principal manifestations of the Lord on this earth.

Chapter 3

19

Brihat Parasara Hora Sastra

1-2. Planets are the Sun, the Moon, Mars, Mercury, Jupiter, Venus, Saturn,
Rahu and Ketu, the last two being shadowy nodal points of the Moon.

3. The Sun is a malefic and a king, while Jupiter is a great benefic and a
minister, as described by the sage in this very chapter of the text.
"""

# Enough markers to pass looks_structured()
PADDING = "\n".join(f"{i}. Verse number {i} gives some classical result here." for i in range(1, 15))


def _chunks():
    text = SAMPLE + "\n\nChapter 4\n\n20\n\nBrihat Parasara Hora Sastra\n\n" + PADDING
    return chunk_document(
        text, source="B", title="BPHS", chapter_titles=BPHS_VOL1_CHAPTER_TITLES
    )


def test_structured_text_is_detected():
    assert looks_structured(SAMPLE + PADDING)
    assert not looks_structured("Just a paragraph.\n\nAnother one.")


def test_chunks_carry_chapter_sloka_and_page():
    chunks = _chunks()
    first = chunks[0]
    assert first.metadata["chapter"] == 1
    assert first.metadata["chapter_title"] == "The Creation"
    assert first.metadata["sloka"] == "1-4"
    assert first.metadata["kind"] == "sloka"
    assert first.metadata["page"] == 17


def test_translator_notes_are_marked_as_commentary():
    chunks = _chunks()
    notes = [c for c in chunks if c.metadata["kind"] == "commentary"]
    assert notes, "Notes: paragraph must become a commentary chunk"
    assert notes[0].metadata["sloka"] == "1-4"  # belongs to the verse it follows
    assert notes[0].text.startswith("Notes")


def test_chapters_advance_and_are_not_mixed():
    chunks = _chunks()
    ch2 = [c for c in chunks if c.metadata["chapter"] == 2]
    assert ch2 and "incarnations" in ch2[0].text
    assert all("incarnations" not in c.text for c in chunks if c.metadata["chapter"] != 2)


def test_embed_text_has_location_prefix_but_text_does_not():
    c = _chunks()[0]
    assert c.embed_text.startswith("BPHS | Chapter 1 (The Creation) | sloka 1-4")
    assert "Chapter 1" not in c.text


def test_chunk_ids_unique_and_deterministic():
    a, b = _chunks(), _chunks()
    assert [c.id for c in a] == [c.id for c in b]
    assert len({c.id for c in a}) == len(a)


def test_unstructured_text_falls_back_to_paragraph_chunks():
    chunks = chunk_document("One.\n\nTwo.", source="x", title="X")
    assert chunks and "kind" not in chunks[0].metadata
    assert [c.text for c in chunks] == [c.text for c in chunk_text("One.\n\nTwo.", source="x")]


# --------------------------------------------------------------- citations
PASSAGES = [
    {"id": 1, "title": "BPHS", "content": "a" * 400, "chapter": "24",
     "chapter_title": "Effects Of The Bhava Lords", "sloka": "4", "page": 205},
    {"id": 2, "title": "BPHS", "content": "b", "chapter": "3"},
]


def test_cited_ids_first_use_order_and_validation():
    assert cited_ids("x [2] y [1] z [2] [9]", {1, 2}) == [2, 1]
    assert cited_ids("", {1}) == []


def test_label_and_snippet_truncation():
    src = build_sources(PASSAGES, "see [1]")[0]
    assert src["label"] == "BPHS, Ch. 24 (Effects Of The Bhava Lords), sloka 4, p. 205"
    assert len(src["snippet"]) <= 300
    assert format_label(PASSAGES[1]) == "BPHS, Ch. 3"


@pytest.mark.skipif(
    not (Path(__file__).resolve().parents[3] / "data" / "BPHS_Vol1.txt").exists(),
    reason="BPHS text not present",
)
def test_real_bphs_has_full_chapter_and_sloka_coverage():
    from app.ai_engine.retrieval.document_processor import load_text

    path = Path(__file__).resolve().parents[3] / "data" / "BPHS_Vol1.txt"
    chunks = chunk_document(
        load_text(path), source="BPHS_Vol1", title="BPHS",
        chapter_titles=BPHS_VOL1_CHAPTER_TITLES,
    )
    n = len(chunks)
    assert n > 900
    assert all("chapter" in c.metadata for c in chunks)
    assert sum("sloka" in c.metadata for c in chunks) / n > 0.9
    assert sum("chapter_title" in c.metadata for c in chunks) / n > 0.9
    assert max(len(c.text) for c in chunks) <= 1300
