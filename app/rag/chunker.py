import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List


@dataclass
class KBChunk:
    """A self-contained chunk extracted from a knowledge-base markdown document."""

    chunk_id: str
    source: str
    title: str
    category: str
    text: str

    def to_dict(self) -> dict:
        return asdict(self)


def _extract_header_metadata(content: str, fallback_name: str) -> tuple[str, str, str]:
    """Extract document title, category, and common codes from markdown header."""
    title_match = re.search(r"^#\s+(.+)$", content, flags=re.MULTILINE)
    title = title_match.group(1).strip() if title_match else fallback_name

    cat_match = re.search(r"\*\*Category:\*\*\s*(.+)", content)
    category = cat_match.group(1).strip() if cat_match else "General"

    codes_match = re.search(r"\*\*Common Denial Codes:\*\*\s*(.+)", content)
    codes = codes_match.group(1).strip() if codes_match else ""
    return title, category, codes


def chunk_markdown_file(file_path: Path) -> List[KBChunk]:
    """Split a markdown KB file by H2 sections while preserving header context."""
    content = file_path.read_text(encoding="utf-8").strip()
    if not content:
        return []

    title, category, codes = _extract_header_metadata(content, file_path.stem)
    header_prefix = f"Document: {title}\nCategory: {category}"
    if codes:
        header_prefix += f"\nCommon Denial Codes: {codes}"

    sections = re.split(r"(?=^##\s+)", content, flags=re.MULTILINE)
    chunks: List[KBChunk] = []

    body_sections = [s.strip() for s in sections if s.strip().startswith("## ")]
    if not body_sections:
        chunks.append(
            KBChunk(
                chunk_id=f"{file_path.name}#0",
                source=file_path.name,
                title=title,
                category=category,
                text=content,
            )
        )
        return chunks

    for idx, section in enumerate(body_sections):
        chunk_text = f"{header_prefix}\n\n{section}"
        chunks.append(
            KBChunk(
                chunk_id=f"{file_path.name}#{idx}",
                source=file_path.name,
                title=title,
                category=category,
                text=chunk_text,
            )
        )
    return chunks


def load_kb_chunks(kb_dir: str | Path) -> List[KBChunk]:
    """Load and chunk all markdown files from the knowledge base directory."""
    kb_path = Path(kb_dir)
    if not kb_path.exists():
        raise FileNotFoundError(f"Knowledge base directory not found: {kb_path}")

    all_chunks: List[KBChunk] = []
    for md_file in sorted(kb_path.glob("*.md")):
        all_chunks.extend(chunk_markdown_file(md_file))
    return all_chunks
