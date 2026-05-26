from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from rich.console import Console

from book_to_kb.extractor import Chapter

console = Console()

MAX_CHAPTER_CHARS = 40000
RETRIES = 2
TIMEOUT = 600

MAP_PROMPT_TEMPLATE = """\
Ești un extractor de knowledge base. Analizează capitolul de mai jos și returnează DOAR un JSON valid cu structura exactă indicată. Fără explicații, fără markdown, fără ```json, doar JSON pur.

STRUCTURA JSON OBLIGATORIE:
{{
  "capitol": "titlul capitolului",
  "concepte": [{{"termen": "string", "definitie": "string", "pagina_aprox": 0}}],
  "citate": [{{"text": "string", "context": "string"}}],
  "aplicatii": [{{"titlu": "string", "descriere": "string", "dificultate": "mica|medie|mare"}}],
  "framework_uri": [{{"nume": "string", "descriere": "string"}}],
  "terminologie": [{{"termen": "string", "definitie": "string"}}]
}}

Dacă un câmp nu are conținut relevant, lasă lista goală [].

CAPITOL: {title}

TEXT:
{text}"""


def map_chapters(chapters: list[Chapter], raw_dir: Path, resume: bool = False) -> list[dict]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    results = []

    for chapter in chapters:
        cache_file = raw_dir / f"cap_{chapter.index:02d}.json"

        if resume and cache_file.exists():
            console.print(f"  [dim]Cached: {cache_file.name}[/dim]")
            results.append(json.loads(cache_file.read_text(encoding="utf-8")))
            continue

        console.print(f"  Capitol {chapter.index}: [bold]{chapter.title[:60]}[/bold]")

        if len(chapter.text) > MAX_CHAPTER_CHARS:
            data = _map_long_chapter(chapter)
        else:
            data = _call_claude(chapter.title, chapter.text)

        if data:
            cache_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            results.append(data)
        else:
            console.print(f"  [yellow]Skip capitol {chapter.index} — eroare persistenta[/yellow]")

    return results


def _map_long_chapter(chapter: Chapter) -> dict | None:
    text = chapter.text
    sub_results = []

    for i in range(0, len(text), MAX_CHAPTER_CHARS):
        chunk = text[i : i + MAX_CHAPTER_CHARS]
        part_title = f"{chapter.title} (part {i // MAX_CHAPTER_CHARS + 1})"
        result = _call_claude(part_title, chunk)
        if result:
            sub_results.append(result)

    if not sub_results:
        return None

    merged: dict = {
        "capitol": chapter.title,
        "concepte": [],
        "citate": [],
        "aplicatii": [],
        "framework_uri": [],
        "terminologie": [],
    }
    for r in sub_results:
        for key in merged:
            if key != "capitol":
                merged[key].extend(r.get(key, []))

    return merged


def _call_claude(title: str, text: str) -> dict | None:
    prompt = MAP_PROMPT_TEMPLATE.format(title=title, text=text)

    for attempt in range(RETRIES + 1):
        try:
            no_tools = "Bash,Read,Write,Edit,Glob,Grep,WebFetch,WebSearch,Task,NotebookEdit,TodoWrite"
            result = subprocess.run(
                ["claude", "-p", f"--disallowedTools={no_tools}", prompt],
                capture_output=True,
                text=True,
                timeout=TIMEOUT,
                stdin=subprocess.DEVNULL,
            )
            output = result.stdout.strip()
            if not output:
                raise ValueError("Output gol de la claude -p")

            start = output.find("{")
            end = output.rfind("}") + 1
            if start < 0 or end <= start:
                raise ValueError("Nu am gasit JSON in output")

            return json.loads(output[start:end])

        except (json.JSONDecodeError, ValueError, subprocess.TimeoutExpired) as e:
            if attempt < RETRIES:
                console.print(f"    [yellow]Retry {attempt + 1}/{RETRIES}: {e}[/yellow]")
                time.sleep(3)
            else:
                console.print(f"    [red]Eroare finala: {e}[/red]")

    return None
