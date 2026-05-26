# Book to KB

Converteste orice carte in fisiere de knowledge base structurate pentru Claude Project, GPT Custom sau Gemini Gems.

Foloseste `claude -p` ca subprocess — **nu ai nevoie de API key separat**. Functioneaza cu abonamentul Claude Code existent.

---

## Ce genereaza

Din orice carte (PDF, EPUB, TXT, MD) obtii 6 fisiere tematice:

| Fisier | Continut |
|--------|----------|
| `rezumat-executiv.md` | Overview complet, ideal ca system prompt |
| `concepte-cheie.md` | Idei centrale si definitii |
| `citate-memorabile.md` | Citate directe |
| `aplicatii-practice.md` | Tehnici si exercitii |
| `terminologie.md` | Glosar de termeni |
| `framework-uri.md` | Sisteme si modele |

Fisierele sunt adaptate automat pentru fiecare platforma aleasa.

---

## Instalare

Necesita Python 3.11+ si [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/danutmitrut/book-to-kb.git
cd book-to-kb
uv venv
uv pip install -e .
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

---

## Utilizare

```bash
# Procesare interactiva (intreaba platforma)
book-to-kb carte.pdf

# Cu platforma specificata
book-to-kb carte.pdf --platforms claude

# Platforma multipla
book-to-kb carte.epub --platforms claude,gpt

# Output intr-un director specific
book-to-kb carte.pdf --output ~/Desktop/kb-carte

# Reia procesarea intrerupta
book-to-kb carte.pdf --resume
```

### Platforme disponibile

| Flag | Platforma | Output |
|------|-----------|--------|
| `claude` | Claude Project | 6 fisiere markdown |
| `gpt` | GPT Custom Instructions | fisiere combinate, max 2MB |
| `gemini` | Gemini Gems | system.md + docs separate |

---

## Cum functioneaza

Pipeline in 4 pasi:

```
carte.pdf
    |
    v
EXTRACTOR   detecteaza format, imparte pe capitole
    |
    v
MAP PASS    claude -p per capitol → JSON structurat (salvat in raw/)
    |
    v
REDUCE PASS claude -p cu tot JSON-ul → 6 fisiere tematice
    |
    v
ADAPTER     optimizeaza per platforma (claude / gpt / gemini)
```

Timp estimat pentru o carte de 300 pagini: ~20 minute.
JSON-urile intermediare sunt pastrate in `output/<carte>/raw/` pentru resume si debug.

---

## Formate suportate

- `.pdf` — cu text digital (nu scanate)
- `.epub`
- `.txt`
- `.md`

---

## Pentru cursantii BAAI

Deschide repo-ul in Claude Code si citeste `CLAUDE.md` pentru ghidul complet de instalare si utilizare pas cu pas.
