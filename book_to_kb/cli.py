from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(
    name="book-to-kb",
    help="Converteste o carte (PDF/EPUB/TXT) in fisiere Knowledge Base pentru Claude, GPT si Gemini.",
    add_completion=False,
)
console = Console()

SUPPORTED = {".pdf", ".epub", ".txt", ".md"}
ALL_PLATFORMS = ["claude", "gpt", "gemini"]

PLATFORM_LABELS = {
    "claude": "Claude Project  (200k context, markdown nativ)",
    "gpt":    "GPT Custom      (fisiere combinate, max 2MB)",
    "gemini": "Gemini Gems     (system.md + docs separate)",
}


def _ask_platforms() -> list[str]:
    console.print("\n[bold]Pentru ce platforma generezi KB-ul?[/bold]")
    for i, key in enumerate(ALL_PLATFORMS, 1):
        console.print(f"  [cyan]{i}[/cyan]  {PLATFORM_LABELS[key]}")
    console.print(f"  [cyan]a[/cyan]  Toate trei\n")

    while True:
        raw = typer.prompt("Alegere (ex: 1 / 2 / 1 3 / a)").strip().lower()
        if raw in ("a", "all", "toate"):
            return list(ALL_PLATFORMS)
        selected = []
        for token in raw.replace(",", " ").split():
            if token.isdigit() and 1 <= int(token) <= len(ALL_PLATFORMS):
                p = ALL_PLATFORMS[int(token) - 1]
                if p not in selected:
                    selected.append(p)
        if selected:
            return selected
        console.print("[red]Alegere invalida. Introdu 1, 2, 3 sau combinatii (ex: 1 3), sau 'a' pentru toate.[/red]")


@app.command()
def main(
    book: Annotated[Path, typer.Argument(help="Calea catre carte (.pdf, .epub, .txt, .md)")],
    output: Annotated[
        Optional[Path],
        typer.Option("--output", "-o", help="Director output (default: ./output)"),
    ] = None,
    platforms: Annotated[
        Optional[str],
        typer.Option(
            "--platforms",
            "-p",
            help="Platforme tinta, separate prin virgula: claude,gpt,gemini (omite pentru selectie interactiva)",
        ),
    ] = None,
    resume: Annotated[
        bool,
        typer.Option("--resume", "-r", help="Continua procesare intrerupta (skip capitole deja procesate)"),
    ] = False,
) -> None:
    # Validate input
    if not book.exists():
        console.print(f"[red]Fisierul nu exista: {book}[/red]")
        raise typer.Exit(1)

    if book.suffix.lower() not in SUPPORTED:
        console.print(f"[red]Format nesuportat: {book.suffix}. Acceptat: {', '.join(SUPPORTED)}[/red]")
        raise typer.Exit(1)

    # Platform selection
    if platforms:
        platform_list = [p.strip().lower() for p in platforms.split(",") if p.strip()]
        invalid = [p for p in platform_list if p not in ALL_PLATFORMS]
        if invalid:
            console.print(f"[red]Platforme invalide: {invalid}. Valide: {ALL_PLATFORMS}[/red]")
            raise typer.Exit(1)
    else:
        platform_list = _ask_platforms()

    out_dir = output or Path("output")
    raw_dir = out_dir / "raw"
    themes_dir = out_dir / "themes"

    console.print(
        Panel(
            f"[bold]Book → KB[/bold]\n"
            f"Input:     {book.name}\n"
            f"Platforme: {', '.join(platform_list)}\n"
            f"Output:    {out_dir}/\n"
            f"Resume:    {'da' if resume else 'nu'}",
            expand=False,
        )
    )

    # 1. Extract
    console.print("\n[bold cyan]1/4 Extragere text...[/bold cyan]")
    from book_to_kb.extractor import extract
    chapters = extract(book)
    console.print(f"  {len(chapters)} capitole identificate")

    if not chapters:
        console.print("[red]Nu am putut extrage niciun capitol din fisier.[/red]")
        raise typer.Exit(1)

    # 2. Map
    console.print(f"\n[bold cyan]2/4 Map pass ({len(chapters)} capitole)...[/bold cyan]")
    from book_to_kb.mapper import map_chapters
    chapter_data = map_chapters(chapters, raw_dir, resume=resume)
    console.print(f"  {len(chapter_data)}/{len(chapters)} capitole procesate cu succes")

    if not chapter_data:
        console.print("[red]Map pass a esuat complet. Verifica ca `claude -p` functioneaza.[/red]")
        raise typer.Exit(1)

    # 3. Reduce
    console.print("\n[bold cyan]3/4 Reduce pass (generare fisiere tematice)...[/bold cyan]")
    from book_to_kb.reducer import reduce_to_themes
    theme_files = reduce_to_themes(raw_dir, themes_dir)
    console.print(f"  {len(theme_files)} fisiere tematice generate")

    # 4. Adapt
    console.print(f"\n[bold cyan]4/4 Adapter ({', '.join(platform_list)})...[/bold cyan]")
    from book_to_kb.adapter import adapt
    adapt(themes_dir, out_dir, platform_list)

    # Summary
    console.print(f"\n[bold green]Gata![/bold green] Output in: [bold]{out_dir}/[/bold]")
    for p in platform_list:
        p_dir = out_dir / p
        if p_dir.exists():
            files = list(p_dir.glob("*.md")) + list(p_dir.glob("docs/*.md"))
            console.print(f"  {p_dir}/  ({len(files)} fisiere)")
