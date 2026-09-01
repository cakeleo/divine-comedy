# Divina Commedia — Parallel Reader

Three-pane reader for Dante's *Divine Comedy* with translations, editorial notes, and Doré illustrations — all in one self-contained HTML file.

## Contents

| Book | Type | Coverage |
|------|------|----------|
| **Лозинский** (Михаил Лозинский) | Text + Notes | All 100 cantos |
| **Мин** (Михаил Мин) | Text + Notes | Inferno (34 cantos) |
| **Cary** (Henry Francis Cary) | English Text | All 100 cantos |
| **Originale** | Italian Text | All 100 cantos |
| **Doré** (Gustave Doré) | Illustrations | All 100 cantos |

Three fixed panes:
1. **Текст** — select any translation
2. **Примечания** — all notes combined, color-coded, sorted by line
3. **Иллюстрации** — Doré engravings

Click a `*` marker → notes scroll to that line. Click a note → text scrolls to that line.

## Quick start

```bash
git clone https://github.com/YOUR_USER/divine-comedy.git
cd divine-comedy
python3 -m venv venv && venv/bin/pip install flask
venv/bin/python3 server.py
# Open http://localhost:5000
```

## Single-file standalone

```bash
python3 build_standalone.py
# Open deploy/index.html in any browser — no server needed
```

Deploy the `deploy/` folder anywhere static files are served (Netlify, GitHub Pages, nginx, etc.).

## Netlify

Connect the repo to Netlify. Build settings are in `netlify.toml` — no configuration needed. The `deploy/` folder is built and published automatically.

## Public domain

All texts and illustrations are in the public domain:
- **Dante Alighieri** — *Divina Commedia* (1321)
- **Михаил Лозинский** — translation (d. 1955, public domain in Russia since 2026)
- **Михаил Мин** — translation of *Inferno* (public domain)
- **Henry Francis Cary** — English translation (d. 1844)
- **Gustave Doré** — illustrations (d. 1883)

## Structure

```
parser.py            — EPUB → data/books.json
server.py            — Flask API + static server
build_standalone.py  — produce deploy/index.html (all data inlined)
static/index.html    — frontend SPA
static/en_images/    — 136 Doré illustrations (JPEG, ~29MB)
data/books.json      — parsed book data (pre-built, no EPUBs needed)
```
