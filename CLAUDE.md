# Book to KB — Ghid de instalare si utilizare

Acest repository contine un script Python care converteste orice carte (PDF, EPUB, TXT, Markdown) in fisiere de knowledge base structurate, gata de upload in Claude Project, GPT Custom sau Gemini Gems.

---

## Instructiuni pentru Claude Code

Cand un cursant deschide acest repo, parcurge cu el fazele de onboarding de mai jos. Nu presupune ca stie sa ruleze comenzi in terminal. Ghideaza-l conversational, pas cu pas. Asteapta confirmarea lui inainte sa treci la urmatoarea faza.

---

## Faza 1 — Verificare prerequisite

Inainte de orice, verifica daca cursantul are instalate:

- **Python 3.11+** — verifica cu `python3 --version`
- **uv** — verifica cu `uv --version`. Daca nu il are: `brew install uv` (Mac) sau `pip install uv` (Windows)
- **Claude Code** — deja il are daca citeste asta

Dupa confirmare, intreaba: "Esti gata sa instalez dependentele?"

---

## Faza 2 — Instalare dependente

Ruleaza din directorul repo-ului:

```bash
uv venv
uv pip install -e .
```

Activeaza mediul virtual:

```bash
# Mac / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

Verifica instalarea:

```bash
book-to-kb --help
```

Daca apare help-ul cu optiunile, instalarea e completa.

---

## Faza 3 — Alegere carte si platforma

Intreaba cursantul:

1. **Ce carte vrei sa procesezi?** Ai nevoie de calea completa catre fisier (.pdf, .epub, .txt sau .md).
2. **Pentru ce platforma AI?** Scriptul intreaba interactiv, dar e bine sa stii dinainte:
   - `1` — Claude Project (cel mai bun rezultat, markdown nativ)
   - `2` — GPT Custom (fisiere combinate, max 2MB)
   - `3` — Gemini Gems (system.md separat + docs)
   - `a` — Toate trei (dureaza mai mult)

---

## Faza 4 — Procesare

Ruleaza scriptul cu cartea aleasa:

```bash
book-to-kb /cale/catre/carte.pdf
```

Scriptul va intreba interactiv pentru ce platforma vrei. Sau, daca stii deja:

```bash
book-to-kb /cale/catre/carte.pdf --platforms claude
```

Ce face scriptul in 4 pasi:

1. **Extragere** — scoate textul din carte si il imparte pe capitole
2. **Map pass** — analizeaza fiecare capitol cu Claude si extrage date structurate (JSON)
3. **Reduce pass** — sintetizeaza toate datele in 6 fisiere tematice
4. **Adapter** — optimizeaza fisierele pentru platforma aleasa

O carte de ~300 pagini dureaza circa 20 minute. Poti lasa sa ruleze in background.

Daca procesarea s-a intrerupt, reia de unde a ramas:

```bash
book-to-kb /cale/catre/carte.pdf --resume
```

---

## Faza 5 — Gasire fisiere si upload

Dupa procesare, fisierele se gasesc in:

```
output/
  <nume-carte>/
    claude/    -- upload direct in Claude Project
    gpt/       -- upload in GPT Custom
    gemini/    -- upload in Gemini Gems
```

Fiecare folder contine un fisier `UPLOAD-INSTRUCTIONS.md` cu pasii exacti pentru platforma respectiva.

### Fisierele generate

| Fisier | Ce contine |
|--------|-----------|
| `rezumat-executiv.md` | Overview complet al cartii, ideal ca system prompt sau project instructions |
| `concepte-cheie.md` | Idei centrale, definitii, modele mentale |
| `citate-memorabile.md` | Citate directe din carte |
| `aplicatii-practice.md` | Tehnici si exercitii concrete |
| `terminologie.md` | Glosar de termeni specifici |
| `framework-uri.md` | Sisteme si modele prezentate |

### Cum faci upload in Claude Project

1. Mergi la claude.ai, sectiunea Projects
2. Creaza un proiect nou sau deschide unul existent
3. La "Project instructions", lipeste continutul din `rezumat-executiv.md`
4. Incarca celelalte fisiere .md ca Knowledge Base
5. Salveaza

---

## Note tehnice

- Scriptul foloseste `claude -p` ca subprocess si abonamentul tau Claude Code existent. Nu ai nevoie de API key separat si nu platesti nimic extra.
- JSON-urile intermediare din `output/<carte>/raw/` raman salvate ca backup. Reduce pass-ul poate fi re-rulat fara sa reproceseze toata cartea.
- Scriptul nu functioneaza pe PDF-uri scanate (imagini). Are nevoie de PDF cu text digital.
- Optiunea `--output` permite salvarea intr-un director specific: `book-to-kb carte.pdf --output ~/Desktop/kb-carte`

---

## Spune-i lui Claude Code

In loc sa rulezi comenzile manual, poti spune direct:

- "Instaleaza dependentele pentru book-to-kb"
- "Proceseaza cartea de la /cale/catre/carte.pdf pentru Claude Project"
- "Unde sunt fisierele generate pentru cartea X?"
- "Reia procesarea cartii X care s-a intrerupt"
