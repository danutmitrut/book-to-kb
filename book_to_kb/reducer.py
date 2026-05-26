from __future__ import annotations

import json
import subprocess
from pathlib import Path

from rich.console import Console

console = Console()

TIMEOUT = 300

THEMES = [
    (
        "concepte-cheie",
        "conceptele cheie, definițiile și modelele mentale principale din carte",
    ),
    (
        "citate-memorabile",
        "citatele memorabile și relevante, atribuite corect autorului sau personajului",
    ),
    (
        "aplicatii-practice",
        "aplicațiile practice, exercițiile și tehnicile concrete pe care cititorul le poate folosi",
    ),
    (
        "terminologie",
        "glosarul de termeni specifici cărții, cu definiții clare și concise",
    ),
    (
        "framework-uri",
        "framework-urile, modelele mentale și sistemele prezentate în carte",
    ),
    (
        "rezumat-executiv",
        "un rezumat executiv complet al cărții: teza centrală, structura argumentației, "
        "concluziile principale și de ce contează. Ideal ca system prompt pentru un AI custom.",
    ),
]

REDUCE_PROMPT_TEMPLATE = """\
Esti un specialist in knowledge management. Ai primit date structurate extrase din toate capitolele unei carti.

Scrie continut markdown despre: {description}.

REGULI STRICTE:
- Raspunde DOAR cu textul markdown. Fara explicatii, fara introduceri, fara comentarii despre proces.
- NU folosi niciun tool. NU scrie niciun fisier. Raspunsul tau este direct textul cerut.
- Deduplica intrarile similare sau redundante
- Grupeaza tematic, nu pe capitole
- Foloseste markdown curat (headings H2/H3, bullets, **bold** pentru termeni cheie)
- Fii complet dar concis
- Scrie in limba in care e scrisa cartea (detecteaza automat din date)

DATE DIN CARTE (JSON structurat, toate capitolele):
{json_data}

Incepe direct cu continutul markdown:"""


def reduce_to_themes(raw_dir: Path, themes_dir: Path) -> list[Path]:
    themes_dir.mkdir(parents=True, exist_ok=True)

    json_files = sorted(raw_dir.glob("cap_*.json"))
    if not json_files:
        raise ValueError(f"Nu am găsit JSON-uri în {raw_dir}")

    all_data = []
    for f in json_files:
        try:
            all_data.append(json.loads(f.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            console.print(f"  [yellow]Skip JSON invalid: {f.name}[/yellow]")

    if not all_data:
        raise ValueError("Toate JSON-urile sunt invalide")

    json_summary = json.dumps(all_data, ensure_ascii=False, indent=2)
    console.print(f"  Date: {len(all_data)} capitole, {len(json_summary):,} caractere")

    generated = []
    for filename, description in THEMES:
        output_path = themes_dir / f"{filename}.md"

        if output_path.exists():
            console.print(f"  [dim]Existent (skip): {filename}.md[/dim]")
            generated.append(output_path)
            continue

        console.print(f"  Generez: [bold]{filename}.md[/bold]...")
        content = _call_claude_reduce(filename, description, json_summary)

        if content:
            output_path.write_text(content, encoding="utf-8")
            generated.append(output_path)
            console.print(f"    [green]OK[/green] ({len(content):,} caractere)")
        else:
            console.print(f"    [red]Eroare la generarea {filename}.md[/red]")

    return generated


def _call_claude_reduce(filename: str, description: str, json_data: str) -> str | None:
    prompt = REDUCE_PROMPT_TEMPLATE.format(
        filename=filename,
        description=description,
        json_data=json_data,
    )

    no_tools = "Bash,Read,Write,Edit,Glob,Grep,WebFetch,WebSearch,Task,NotebookEdit,TodoWrite"
    try:
        result = subprocess.run(
            ["claude", "-p", f"--disallowedTools={no_tools}"],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
        )
        output = result.stdout.strip()
        if not output:
            console.print(f"    stderr: {result.stderr[:200]}")
        return output if output else None

    except subprocess.TimeoutExpired:
        console.print(f"  [red]Timeout ({TIMEOUT}s) la reduce pentru {filename}[/red]")
        return None
