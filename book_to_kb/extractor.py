from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple


class Chapter(NamedTuple):
    index: int
    title: str
    text: str


MAX_CHUNK_CHARS = 12000


def extract(book_path: Path) -> list[Chapter]:
    suffix = book_path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(book_path)
    elif suffix == ".epub":
        return _extract_epub(book_path)
    elif suffix in (".txt", ".md"):
        return _extract_text(book_path)
    else:
        raise ValueError(f"Format nesuportat: {suffix}. Acceptat: .pdf .epub .txt .md")


# --- PDF ---

def _extract_pdf(path: Path) -> list[Chapter]:
    import fitz  # PyMuPDF

    doc = fitz.open(str(path))
    toc = doc.get_toc()

    chapters = _split_by_toc(doc, toc) if toc else _split_pdf_by_size(doc)
    doc.close()
    return chapters


def _split_by_toc(doc, toc: list) -> list[Chapter]:
    # Auto-detect best level: first level with 4+ entries (real chapters, not just title)
    best_level = 1
    for lvl in range(1, 4):
        entries_at_level = [t for t in toc if t[0] == lvl]
        if len(entries_at_level) >= 4:
            best_level = lvl
            break

    top_entries = [(title, page) for level, title, page in toc if level == best_level]
    if not top_entries:
        return _split_pdf_by_size(doc)

    chapters = []
    for i, (title, start_page) in enumerate(top_entries):
        end_page = top_entries[i + 1][1] if i + 1 < len(top_entries) else len(doc) + 1
        parts = []
        for page_num in range(start_page - 1, min(end_page - 1, len(doc))):
            parts.append(doc[page_num].get_text())
        text = "\n".join(parts).strip()
        if text:
            chapters.append(Chapter(index=len(chapters) + 1, title=title, text=text))

    return chapters


def _split_pdf_by_size(doc) -> list[Chapter]:
    full_text = "".join(page.get_text() for page in doc)
    return _chunk_text(full_text, prefix="Secțiunea")


# --- EPUB ---

def _extract_epub(path: Path) -> list[Chapter]:
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup

    book = epub.read_epub(str(path))
    chapters = []

    for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
        soup = BeautifulSoup(item.get_content(), "html.parser")
        heading = soup.find(["h1", "h2"])
        title = heading.get_text().strip() if heading else f"Secțiunea {len(chapters) + 1}"

        for tag in soup.find_all(["h1", "h2", "h3"]):
            tag.decompose()

        text = soup.get_text(separator="\n").strip()
        if len(text) > 500:
            chapters.append(Chapter(index=len(chapters) + 1, title=title, text=text))

    return chapters


# --- TXT / MD ---

def _extract_text(path: Path) -> list[Chapter]:
    content = path.read_text(encoding="utf-8")

    if path.suffix == ".md":
        parts = re.split(r"\n(?=#{1,2} )", content)
    else:
        parts = re.split(r"\n{3,}", content)

    chapters = []
    for part in parts:
        part = part.strip()
        if len(part) < 300:
            continue
        lines = part.split("\n")
        if lines[0].startswith("#"):
            title = lines[0].lstrip("# ").strip()
            text = "\n".join(lines[1:]).strip()
        else:
            title = f"Secțiunea {len(chapters) + 1}"
            text = part
        chapters.append(Chapter(index=len(chapters) + 1, title=title, text=text))

    if not chapters:
        chapters = _chunk_text(content, prefix="Secțiunea")

    return chapters


# --- helpers ---

def _chunk_text(text: str, prefix: str = "Secțiunea") -> list[Chapter]:
    chunks = []
    for i in range(0, len(text), MAX_CHUNK_CHARS):
        chunk = text[i : i + MAX_CHUNK_CHARS].strip()
        if chunk:
            chunks.append(Chapter(index=len(chunks) + 1, title=f"{prefix} {len(chunks) + 1}", text=chunk))
    return chunks
