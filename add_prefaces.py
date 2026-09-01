"""Extract front matter from EPUBs and inject into books.json."""
import json, os, re
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup

EPUB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'epubs')
DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'books.json')

with open(DATA_PATH, 'r') as f:
    data = json.load(f)


def extract_lozinsky_preface():
    """Extract K. Derzhavin preface from the Lozinsky EPUB (ch1-2.xhtml)."""
    path = os.path.join(EPUB_DIR, "Алигьери_Данте_Божественная_комедия_royallib_com.epub")
    book = epub.read_epub(path)
    
    for item_id, _ in book.spine:
        item = book.get_item_with_id(item_id)
        if not item or item.get_type() != 9:
            continue
        name = item.get_name()
        if name == 'ch1-2.xhtml':
            content = item.get_body_content().decode('utf-8', errors='replace')
            soup = BeautifulSoup(content, 'lxml')
            
            lines = []
            body = soup.body
            if body:
                for p in body.find_all(['p', 'div'], recursive=True):
                    text = p.get_text().strip()
                    if text and len(text) > 10:
                        lines.append(text)
            return lines
    return []


def extract_mina_preface():
    """Extract Dmitry Min preface + translator note from the Mina EPUB (ch1-2, ch1-3)."""
    path = os.path.join(EPUB_DIR, "Алигьери_Данте_Божественная_комедия_Ад_royallib_com.epub")
    book = epub.read_epub(path)
    
    lines = []
    for item_id, _ in book.spine:
        item = book.get_item_with_id(item_id)
        if not item or item.get_type() != 9:
            continue
        name = item.get_name()
        if name in ('ch1-2.xhtml', 'ch1-3.xhtml'):
            content = item.get_body_content().decode('utf-8', errors='replace')
            soup = BeautifulSoup(content, 'lxml')
            body = soup.body
            if body:
                for p in body.find_all(['p', 'div'], recursive=True):
                    text = p.get_text().strip()
                    if text and len(text) > 5:
                        lines.append(text)
    return lines


def extract_en_toc():
    """Extract List of Cantos (TOC) from the English Cary EPUB."""
    path = os.path.join(EPUB_DIR, "pg8800-images-3.epub")
    book = epub.read_epub(path)
    
    # Spine index 3 is the TOC page (confirmed by parser analysis)
    idx = 0
    for item_id, _ in book.spine:
        item = book.get_item_with_id(item_id)
        if not item or item.get_type() != 9:
            idx += 1
            continue
        if idx == 3:
            content = item.get_body_content().decode('utf-8', errors='replace')
            soup = BeautifulSoup(content, 'lxml')
            lines = []
            body = soup.body
            if body:
                for p in body.find_all(['p', 'td', 'div'], recursive=True):
                    text = p.get_text().strip()
                    if text and len(text) > 3:
                        lines.append(text)
            return lines
        idx += 1
    return []


# --- Inject front matter into data ---

# Lozinsky preface
loz_preface = extract_lozinsky_preface()
if loz_preface:
    data['ru_lozinsky']['cantos'].insert(0, {
        "section": "preface",
        "number": 1,
        "title": "Предисловие К. Державина",
        "global_number": 0,
        "lines": [{"n": i+1, "text": t} for i, t in enumerate(loz_preface)],
        "notes": [],
    })
    print(f"Lozinsky preface: {len(loz_preface)} paragraphs")

# Mina preface
mina_preface = extract_mina_preface()
if mina_preface:
    data['ru_mina']['cantos'].insert(0, {
        "section": "preface",
        "number": 1,
        "title": "Предисловие Д. Мина",
        "global_number": 0,
        "lines": [{"n": i+1, "text": t} for i, t in enumerate(mina_preface)],
        "notes": [],
    })
    print(f"Mina preface: {len(mina_preface)} paragraphs")

# EN Cary TOC
en_toc = extract_en_toc()
if en_toc:
    data['en_cary']['cantos'].insert(0, {
        "section": "preface",
        "number": 1,
        "title": "List of Cantos",
        "global_number": 0,
        "lines": [{"n": i+1, "text": t} for i, t in enumerate(en_toc)],
        "notes": [],
    })
    print(f"EN Cary TOC: {len(en_toc)} paragraphs")

with open(DATA_PATH, 'w') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("Done — prefaces injected into books.json")
