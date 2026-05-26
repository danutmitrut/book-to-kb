from __future__ import annotations

import re
import shutil
from pathlib import Path

from rich.console import Console

console = Console()

GPT_COMBINE_THRESHOLD = 15_000  # chars — fisierele sub limita se combina intr-unul


def adapt(themes_dir: Path, output_dir: Path, platforms: list[str]) -> None:
    theme_files = sorted(themes_dir.glob("*.md"))
    if not theme_files:
        raise ValueError(f"Nu am găsit fișiere tematice în {themes_dir}")

    if "claude" in platforms:
        _adapt_claude(theme_files, output_dir / "claude")

    if "gpt" in platforms:
        _adapt_gpt(theme_files, output_dir / "gpt")

    if "gemini" in platforms:
        _adapt_gemini(theme_files, output_dir / "gemini")


# --- Claude Project ---

def _adapt_claude(files: list[Path], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    for f in files:
        shutil.copy2(f, out_dir / f.name)

    _write_instructions(out_dir, "claude")
    console.print(f"  [green]Claude:[/green] {len(files)} fișiere → {out_dir.name}/")


# --- GPT Custom ---

def _adapt_gpt(files: list[Path], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    small, large = [], []
    for f in files:
        content = f.read_text(encoding="utf-8")
        (small if len(content) < GPT_COMBINE_THRESHOLD else large).append((f.name, content))

    out_count = 0

    if small:
        combined = ""
        for name, content in small:
            label = name.replace(".md", "").replace("-", " ").title()
            combined += f"\n\n---\n## {label}\n\n{_strip_for_gpt(content)}"
        (out_dir / "combined.md").write_text(combined.strip(), encoding="utf-8")
        out_count += 1

    for name, content in large:
        (out_dir / name).write_text(_strip_for_gpt(content), encoding="utf-8")
        out_count += 1

    _write_instructions(out_dir, "gpt")
    console.print(f"  [green]GPT:[/green] {len(files)} fișiere → {out_count} fișiere → {out_dir.name}/")


# --- Gemini Gems ---

def _adapt_gemini(files: list[Path], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    docs_dir = out_dir / "docs"
    docs_dir.mkdir(exist_ok=True)

    doc_count = 0
    for f in files:
        content = f.read_text(encoding="utf-8")
        if f.name == "rezumat-executiv.md":
            (out_dir / "system.md").write_text(content, encoding="utf-8")
        else:
            shutil.copy2(f, docs_dir / f.name)
            doc_count += 1

    _write_instructions(out_dir, "gemini")
    console.print(f"  [green]Gemini:[/green] system.md + {doc_count} docs → {out_dir.name}/")


# --- helpers ---

def _strip_for_gpt(content: str) -> str:
    content = re.sub(r"[^\x00-\x7F-ɏḀ-ỿĀ-ž]", "", content)
    content = re.sub(r"\n{3,}", "\n\n", content)
    return content.strip()


def _write_instructions(out_dir: Path, platform: str) -> None:
    instructions = {
        "claude": """\
# Upload → Claude Project

1. Claude.ai → Projects → New Project
2. "Project instructions": copiaza continutul din `rezumat-executiv.md`
3. "Add content": upload toate fisierele .md din acest folder
4. Salveaza proiectul
""",
        "gpt": """\
# Upload → GPT Custom

1. platform.openai.com → GPTs → Create
2. "Instructions": copiaza continutul din `rezumat-executiv.md` (daca exista separat)
3. "Knowledge": upload toate fisierele .md din acest folder
4. Limita: 20 fisiere, 2MB total — verifica inainte de upload
""",
        "gemini": """\
# Upload → Gemini Gems

1. gemini.google.com → Gems → New Gem
2. "Instructions": copiaza continutul din `system.md`
3. Upload fisierele din `docs/` ca documente de referinta
4. Gemini accepta fisiere mari — nu e nevoie de compresie
""",
    }
    if platform in instructions:
        (out_dir / "UPLOAD-INSTRUCTIONS.md").write_text(
            instructions[platform], encoding="utf-8"
        )
