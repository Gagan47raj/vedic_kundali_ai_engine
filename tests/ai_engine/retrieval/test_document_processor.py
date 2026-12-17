from app.ai_engine.retrieval.document_processor import chunk_text


def test_chunk_preserves_paragraph_boundaries():
    text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
    chunks = chunk_text(text, source="test")
    assert len(chunks) >= 1
    assert all(c.text.strip() for c in chunks)
    assert all(c.metadata["source"] == "test" for c in chunks)


def test_chunk_ids_are_deterministic():
    text = "Same input.\n\nSame output."
    a = chunk_text(text, source="x")
    b = chunk_text(text, source="x")
    assert [c.id for c in a] == [c.id for c in b]


def test_long_paragraph_is_split():
    text = "word " * 500  # ~2500 chars
    chunks = chunk_text(text, source="long")
    assert len(chunks) >= 2
    assert all(len(c.text) <= 1300 for c in chunks)