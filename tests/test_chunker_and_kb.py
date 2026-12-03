from pathlib import Path
from app.rag.chunker import load_kb_chunks


def test_kb_has_20_markdown_docs():
    kb_dir = Path(__file__).resolve().parent.parent / "data" / "kb"
    docs = list(kb_dir.glob("*.md"))
    assert len(docs) == 20


def test_load_kb_chunks_extracts_metadata():
    kb_dir = Path(__file__).resolve().parent.parent / "data" / "kb"
    chunks = load_kb_chunks(kb_dir)
    assert len(chunks) >= 20
    assert all(chunk.text.strip() for chunk in chunks)
    assert all(chunk.source.endswith(".md") for chunk in chunks)
    assert all(chunk.category for chunk in chunks)
