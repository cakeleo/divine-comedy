"""
Parse all Divine Comedy EPUBs into a unified JSON structure.
"""
import json
import os
import re
from bs4 import BeautifulSoup
from ebooklib import epub

EPUB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "epubs")
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

SECTION_ORDER = ["Inferno", "Purgatorio", "Paradiso"]
CANTO_RANGE = {"Inferno": 34, "Purgatorio": 33, "Paradiso": 33}

ROMAN_TO_INT = {
    'I':1,'II':2,'III':3,'IV':4,'V':5,'VI':6,'VII':7,'VIII':8,'IX':9,
    'X':10,'XI':11,'XII':12,'XIII':13,'XIV':14,'XV':15,'XVI':16,
    'XVII':17,'XVIII':18,'XIX':19,'XX':20,'XXI':21,'XXII':22,
    'XXIII':23,'XXIV':24,'XXV':25,'XXVI':26,'XXVII':27,'XXVIII':28,
    'XXIX':29,'XXX':30,'XXXI':31,'XXXII':32,'XXXIII':33,'XXXIV':34,
}
INT_TO_ROMAN = {v:k for k,v in ROMAN_TO_INT.items()}

RU_NUMBERS = {
    "ПЕРВАЯ":1,"ПЕРВОЙ":1,"ВТОРАЯ":2,"ВТОРОЙ":2,"ТРЕТЬЯ":3,"ТРЕТЬЕЙ":3,
    "ЧЕТВЕРТАЯ":4,"ЧЕТВЕРТОЙ":4,"ПЯТАЯ":5,"ПЯТОЙ":5,
    "ШЕСТАЯ":6,"ШЕСТОЙ":6,"СЕДЬМАЯ":7,"СЕДЬМОЙ":7,
    "ВОСЬМАЯ":8,"ВОСЬМОЙ":8,"ДЕВЯТАЯ":9,"ДЕВЯТОЙ":9,"ДЕСЯТАЯ":10,"ДЕСЯТОЙ":10,
    "ОДИННАДЦАТАЯ":11,"ОДИННАДЦАТОЙ":11,"ДВЕНАДЦАТАЯ":12,"ДВЕНАДЦАТОЙ":12,
    "ТРИНАДЦАТАЯ":13,"ТРИНАДЦАТОЙ":13,"ЧЕТЫРНАДЦАТАЯ":14,"ЧЕТЫРНАДЦАТОЙ":14,
    "ПЯТНАДЦАТАЯ":15,"ПЯТНАДЦАТОЙ":15,"ШЕСТНАДЦАТАЯ":16,"ШЕСТНАДЦАТОЙ":16,
    "СЕМНАДЦАТАЯ":17,"СЕМНАДЦАТОЙ":17,"ВОСЕМНАДЦАТАЯ":18,"ВОСЕМНАДЦАТОЙ":18,
    "ДЕВЯТНАДЦАТАЯ":19,"ДЕВЯТНАДЦАТОЙ":19,"ДВАДЦАТАЯ":20,"ДВАДЦАТОЙ":20,
    "ТРИДЦАТАЯ":30,"ТРИДЦАТОЙ":30,
}

RU_TENS = {"ДВАДЦАТЬ":20, "ТРИДЦАТЬ":30}
RU_ONES = {
    "ПЕРВАЯ":1,"ПЕРВОЙ":1,"ВТОРАЯ":2,"ВТОРОЙ":2,"ТРЕТЬЯ":3,"ТРЕТЬЕЙ":3,
    "ЧЕТВЕРТАЯ":4,"ЧЕТВЕРТОЙ":4,"ПЯТАЯ":5,"ПЯТОЙ":5,
    "ШЕСТАЯ":6,"ШЕСТОЙ":6,"СЕДЬМАЯ":7,"СЕДЬМОЙ":7,
    "ВОСЬМАЯ":8,"ВОСЬМОЙ":8,"ДЕВЯТАЯ":9,"ДЕВЯТОЙ":9,
}


def parse_line_refs(ref_str):
    """Parse note ref like '13' or '13-15' into list of line numbers."""
    refs = []
    parts = re.split(r'[–\-]', ref_str)
    if len(parts) == 2:
        try:
            a, b = int(parts[0]), int(parts[1])
            refs = list(range(a, b + 1))
        except ValueError:
            pass
    else:
        try:
            refs = [int(ref_str)]
        except ValueError:
            pass
    return refs


def parse_ru_canto_number(text):
    """Parse Russian canto number like 'ПЕРВАЯ', 'ДВАДЦАТЬ ПЕРВАЯ', etc."""
    text = text.upper().strip()
    text = re.sub(r'\s*КОММЕНТАРИИ\s*', '', text)
    text = text.strip()
    
    if text in RU_NUMBERS:
        return RU_NUMBERS[text]
    
    parts = text.split()
    if len(parts) >= 2:
        tens = RU_TENS.get(parts[0], 0)
        ones = RU_ONES.get(parts[1], 0)
        if tens and ones:
            return tens + ones
    
    return 0


def ru_number_to_words(n):
    mapping = {
        1: "первая", 2: "вторая", 3: "третья", 4: "четвертая",
        5: "пятая", 6: "шестая", 7: "седьмая", 8: "восьмая",
        9: "девятая", 10: "десятая", 11: "одиннадцатая", 12: "двенадцатая",
        13: "тринадцатая", 14: "четырнадцатая", 15: "пятнадцатая",
        16: "шестнадцатая", 17: "семнадцатая", 18: "восемнадцатая",
        19: "девятнадцатая", 20: "двадцатая",
        21: "двадцать первая", 22: "двадцать вторая", 23: "двадцать третья",
        24: "двадцать четвертая", 25: "двадцать пятая", 26: "двадцать шестая",
        27: "двадцать седьмая", 28: "двадцать восьмая", 29: "двадцать девятая",
        30: "тридцатая", 31: "тридцать первая", 32: "тридцать вторая",
        33: "тридцать третья", 34: "тридцать четвертая",
    }
    return mapping.get(n, str(n))


def parse_ru_lozinsky():
    """
    Parse the full Russian Lozinsky translation.
    
    Text documents (ch1-3 through ch1-14, 12 files):
      ch1-3,4,5,6  -> Inferno (34 cantos)
      ch1-7,8,9,10 -> Purgatorio (33 cantos)
      ch1-11,12,13,14 -> Paradiso (33 cantos)
    
    Notes documents (ch2-2 through ch2-101, 100 files):
      Index 0-33  -> Inferno notes (34 files)
      Index 34-66 -> Purgatorio notes (33 files)
      Index 67-99 -> Paradiso notes (33 files)
    """
    path = os.path.join(EPUB_DIR, "Алигьери_Данте_Божественная_комедия_royallib_com.epub")
    book = epub.read_epub(path)
    
    # --- Collect text docs by spine order ---
    text_docs = []
    notes_docs = []
    
    for item_id, _linear in book.spine:
        item = book.get_item_with_id(item_id)
        if not item or item.get_type() != 9:
            continue
        content = item.get_body_content().decode('utf-8', errors='replace')
        soup = BeautifulSoup(content, 'lxml')
        name = item.get_name()
        
        if name.startswith('ch1-') and name not in ('ch1.xhtml', 'ch1-1.xhtml', 'ch1-2.xhtml', 'ch1-15.xhtml'):
            text_docs.append((name, soup))
        elif name.startswith('ch2-') and name not in ('ch2.xhtml', 'ch2-1.xhtml'):
            notes_docs.append((name, soup))
    
    # --- Parse text ---
    # Use a state machine approach: iterate all divs, pattern-match on text
    cantos_data = {}
    current_section_name = "Inferno"  # default for first files
    current_canto = 0
    section_start_file = 0  # track which file index started the section
    
    # Map file indices to sections
    # text_docs are ordered by spine: [ch1-3, ch1-4, ch1-5, ch1-6 | ch1-7, ch1-8, ch1-9, ch1-10 | ch1-11, ch1-12, ch1-13, ch1-14]
    file_sections = {}
    for i, (name, _) in enumerate(text_docs):
        if i < 4:
            file_sections[i] = "Inferno"
        elif i < 8:
            file_sections[i] = "Purgatorio"
        else:
            file_sections[i] = "Paradiso"
    
    for file_idx, (name, soup) in enumerate(text_docs):
        current_section_name = file_sections[file_idx]
        last_was_poem = False  # track consecutive poem divs (ignoring inner stanza divs)
        
        body = soup.body
        if body is None:
            continue
        
        for div in body.find_all('div', recursive=True):
            div_text = div.get_text().strip()
            cls = div.get('class', [])
            
            # Skip inner stanza divs - we process them inside poem processing
            if 'stanza' in cls:
                continue
            
            # Check if this is a poem
            if 'poem' in cls:
                if last_was_poem and current_canto > 0:
                    # Consecutive poem without title = missing canto header in EPUB
                    current_canto += 1
                
                if current_canto > 0 and current_canto <= CANTO_RANGE.get(current_section_name, 34):
                    key = (current_section_name, current_canto)
                    if key not in cantos_data:
                        cantos_data[key] = []
                    lines = cantos_data[key]
                    
                    for stanza in div.find_all('div', class_='stanza'):
                        for v in stanza.find_all('p', class_='v'):
                            line_num_el = v.find('em')
                            if line_num_el:
                                line_num_el.extract()
                            line_text = v.get_text().strip()
                            if line_text:
                                line_no = len(lines) + 1
                                lines.append({"n": line_no, "text": line_text})
                
                last_was_poem = True
                continue
            
            last_was_poem = False
            
            # Check if this is a section header
            if '* АД *' in div_text or (div_text.strip() == 'АД' and len(div_text) < 10):
                current_section_name = "Inferno"
                continue
            if '* ЧИСТИЛИЩЕ *' in div_text or (div_text.strip() == 'ЧИСТИЛИЩЕ' and len(div_text) < 20):
                current_section_name = "Purgatorio"
                continue
            if '* РАЙ *' in div_text or (div_text.strip() == 'РАЙ' and len(div_text) < 10):
                current_section_name = "Paradiso"
                continue
            
            # Check if this is a canto header
            match = re.search(r'ПЕСНЬ\s+(.+?)(?:\s+Комментарии)?$', div_text)
            if match:
                canto_name = match.group(1).strip()
                canto_num = parse_ru_canto_number(canto_name)
                if canto_num > 0:
                    current_canto = canto_num
    
    # --- Parse notes ---
    notes_data = {}
    
    for file_idx, (name, soup) in enumerate(notes_docs):
        # Determine section by file index
        if file_idx < 34:
            section = "Inferno"
        elif file_idx < 67:
            section = "Purgatorio"
        else:
            section = "Paradiso"
        
        text = soup.get_text()
        
        # Extract canto number
        match = re.search(r'ПЕСНЬ\s+(.+?)(?:\n|$)', text[:200])
        if match:
            canto_name = match.group(1).strip()
            canto_num = parse_ru_canto_number(canto_name)
            
            if canto_num > 0:
                key = (section, canto_num)
                notes_data[key] = []
                
                body = soup.body
                if body:
                    for p in body.find_all('p', class_='p', recursive=True):
                        p_text = p.get_text().strip()
                        if not p_text:
                            continue
                        ref_match = re.match(r'^(\d+(?:[–\-]\d+)?)\.?\s*(.*)', p_text)
                        if ref_match:
                            ref = ref_match.group(1)
                            note_text = ref_match.group(2).strip()
                            line_refs = parse_line_refs(ref)
                            if note_text:
                                notes_data[key].append({"ref": ref, "text": note_text, "line_refs": line_refs})
                        elif notes_data[key]:
                            notes_data[key][-1]["text"] += " " + p_text
                        else:
                            notes_data[key].append({"ref": "", "text": p_text, "line_refs": []})
    
    # --- Build final canto list ---
    canto_list = []
    global_num = 0
    
    for section in SECTION_ORDER:
        for n in range(1, CANTO_RANGE[section] + 1):
            global_num += 1
            key = (section, n)
            lines = cantos_data.get(key, [])
            canto_notes = notes_data.get(key, [])
            canto_list.append({
                "section": section,
                "number": n,
                "title": f"Песнь {ru_number_to_words(n).replace('  ', ' ')}",
                "global_number": global_num,
                "lines": lines,
                "notes": canto_notes,
            })
    
    return {
        "id": "ru_lozinsky",
        "title": "Божественная комедия",
        "author": "Данте Алигьери",
        "translator": "Михаил Лозинский",
        "language": "ru",
        "description": "Перевод Михаила Лозинского (1982, издательство «Правда»)",
        "has_notes": True,
        "cantos": canto_list,
    }


def parse_ru_mina():
    """Parse the Russian Mina translation (Inferno only). Uses Roman numerals for cantos."""
    path = os.path.join(EPUB_DIR, "Алигьери_Данте_Божественная_комедия_Ад_royallib_com.epub")
    book = epub.read_epub(path)
    
    # --- Parse text (ch1 files) ---
    cantos_data = {}
    mina_note_line_map = {}  # (canto_num, note_num) -> line_number
    
    for item_id, _linear in book.spine:
        item = book.get_item_with_id(item_id)
        if not item or item.get_type() != 9:
            continue
        content = item.get_body_content().decode('utf-8', errors='replace')
        soup = BeautifulSoup(content, 'lxml')
        name = item.get_name()
        
        if not name.startswith('ch1-'):
            continue
        
        text = soup.get_text()
        match = re.search(r'Песнь\s+(\w+)', text[:200])
        if not match:
            continue
        
        roman = match.group(1).upper()
        canto_num = ROMAN_TO_INT.get(roman, 0)
        if canto_num == 0:
            continue
        
        key = ("Inferno", canto_num)
        cantos_data[key] = []
        
        line_num = 0
        for stanza in soup.find_all('div', class_='stanza', recursive=True):
            for v in stanza.find_all('p', class_='v', recursive=True):
                line_num_el = v.find('em')
                if line_num_el:
                    line_num_el.extract()
                line_text = v.get_text().strip()
                if not line_text:
                    continue
                
                line_num += 1
                
                # Capture note refs before cleaning: find all [x] in original text
                refs = re.findall(r'\[(\d+)\]', line_text)
                for r in refs:
                    mina_note_line_map[(canto_num, int(r))] = line_num
                
                # Remove inline footnote markers like [1], [2], etc.
                line_text = re.sub(r'\[\d+\]', '', line_text)
                # Remove inline line numbers at start like "1.", "4.", "7."
                line_text = re.sub(r'^\d+\.\s*', '', line_text)
                line_text = line_text.strip()
                if line_text:
                    cantos_data[key].append({"n": line_num, "text": line_text})
    
    # --- Parse notes (ch2 files) ---
    # Notes are sequentially numbered 1-792 across all cantos
    # Build a map: note_number -> note_text
    all_notes = {}  # note_number -> text (concatenated paragraphs)
    
    for item_id, _linear in book.spine:
        item = book.get_item_with_id(item_id)
        if not item or item.get_type() != 9:
            continue
        content = item.get_body_content().decode('utf-8', errors='replace')
        soup = BeautifulSoup(content, 'lxml')
        name = item.get_name()
        
        if not name.startswith('ch2-'):
            continue
        
        # Each ch2 file has a title1 div with the note number
        title1 = soup.find('div', class_='title1')
        if not title1:
            continue
        
        try:
            note_num = int(title1.get_text().strip())
        except ValueError:
            continue
        
        # Concatenate all p.p paragraphs
        note_parts = []
        for p in soup.find_all('p', class_='p', recursive=True):
            p_text = p.get_text().strip()
            if p_text:
                note_parts.append(p_text)
        
        if note_parts:
            all_notes[note_num] = ' '.join(note_parts)
    
    # --- Map notes to cantos by note number ranges ---
    # Ranges derived from analyzing [x] references in the raw text:
    canto_note_ranges = {
        1: (1, 39), 2: (40, 57), 3: (58, 77), 4: (78, 111), 5: (112, 133),
        6: (134, 154), 7: (155, 175), 8: (176, 191), 9: (192, 209),
        10: (210, 233), 11: (234, 251), 12: (252, 272), 13: (273, 297),
        14: (298, 317), 15: (318, 344), 16: (345, 360), 17: (361, 390),
        18: (391, 414), 19: (415, 435), 20: (436, 458), 21: (459, 475),
        22: (476, 491), 23: (492, 510), 24: (511, 537), 25: (538, 553),
        26: (554, 584), 27: (585, 605), 28: (606, 633), 29: (634, 655),
        30: (656, 678), 31: (679, 700), 32: (701, 737), 33: (738, 767),
        34: (768, 792),
    }
    
    # Build notes per canto using the ranges
    notes_data = {}
    for cn, (lo, hi) in canto_note_ranges.items():
        key = ("Inferno", cn)
        notes_data[key] = []
        for n in range(lo, hi + 1):
            if n in all_notes:
                line_ref = mina_note_line_map.get((cn, n), None)
                line_refs = [line_ref] if line_ref else []
                notes_data[key].append({"ref": str(line_ref) if line_ref else str(n), "text": all_notes[n], "line_refs": line_refs})
    
    # --- Build canto list ---
    canto_list = []
    global_num = 0
    
    for n in range(1, CANTO_RANGE["Inferno"] + 1):
        global_num += 1
        key = ("Inferno", n)
        lines = cantos_data.get(key, [])
        canto_notes = notes_data.get(key, [])
        canto_list.append({
            "section": "Inferno",
            "number": n,
            "title": f"Песнь {INT_TO_ROMAN.get(n, n)}",
            "global_number": global_num,
            "lines": lines,
            "notes": canto_notes,
        })
    
    note_total = sum(len(c['notes']) for c in canto_list)
    
    return {
        "id": "ru_mina",
        "title": "Божественная комедия. Ад",
        "author": "Данте Алигьери",
        "translator": "Дмитрий Мин",
        "language": "ru",
        "description": "Перевод Дмитрия Мина (1855) — только Ад",
        "has_notes": True,
        "cantos": canto_list,
    }


def parse_en_cary():
    """Parse the English Cary translation with Doré illustrations."""
    import base64
    path = os.path.join(EPUB_DIR, "pg8800-images-3.epub")
    book = epub.read_epub(path)
    
    # Extract image items from EPUB
    img_items = {}
    for item in book.get_items():
        name = item.get_name()
        if name and (name.endswith('.jpg') or name.endswith('.jpeg') or name.endswith('.png')):
            img_items[name] = item.get_content()
    
    # Save images to static dir
    img_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "en_images")
    os.makedirs(img_dir, exist_ok=True)
    
    spine = []
    for item_id, _linear in book.spine:
        item = book.get_item_with_id(item_id)
        if item and item.get_type() == 9:
            content = item.get_body_content().decode('utf-8', errors='replace')
            soup = BeautifulSoup(content, 'lxml')
            spine.append((item.get_name(), soup))
    
    # Index 4-37=Inferno (34), 38-70=Purgatorio (33), 71-103=Paradiso (33)
    section_map = [
        ("Inferno", 4, 38),
        ("Purgatorio", 38, 71),
        ("Paradiso", 71, 104),
    ]
    
    canto_list = []
    global_num = 0
    saved_images = set()
    
    for section, start, end in section_map:
        for i in range(start, min(end, len(spine))):
            global_num += 1
            name, soup = spine[i]
            canto_in_section = i - start + 1
            
            # Extract image sources from this canto's HTML
            canto_images = []
            for img in soup.find_all('img'):
                src = img.get('src', '')
                if src and src in img_items:
                    # Save image to static/en_images/ if not already saved
                    safe_name = src.rsplit('/', 1)[-1] if '/' in src else src
                    out_path = os.path.join(img_dir, safe_name)
                    if safe_name not in saved_images:
                        with open(out_path, 'wb') as f:
                            f.write(img_items[src])
                        saved_images.add(safe_name)
                    canto_images.append(f"/en_images/{safe_name}")
            
            lines = []
            line_no = 0
            
            body = soup.body
            if body is None:
                continue
            
            for p in body.find_all('p', recursive=True):
                if p.find_parent('div', class_='fig'):
                    continue
                
                br_text = ''
                for child in p.children:
                    if isinstance(child, str):
                        br_text += child.strip()
                    elif child.name == 'br':
                        br_text += '\n'
                    elif child.name == 'a':
                        br_text += child.get_text().strip()
                    elif child.name in ('em', 'i'):
                        br_text += child.get_text().strip()
                    else:
                        br_text += child.get_text().strip()
                
                for subline in br_text.split('\n'):
                    subline = subline.strip()
                    if subline and not subline.startswith('[') and 'Illustration' not in subline and not re.match(r'^\d+$', subline):
                        line_no += 1
                        lines.append({"n": line_no, "text": subline})
            
            canto_list.append({
                "section": section,
                "number": canto_in_section,
                "title": f"Canto {INT_TO_ROMAN.get(canto_in_section, canto_in_section)}",
                "global_number": global_num,
                "lines": lines,
                "notes": [],
                "images": canto_images,
            })
    
    return {
        "id": "en_cary",
        "title": "The Divine Comedy",
        "author": "Dante Alighieri",
        "translator": "Henry Francis Cary",
        "language": "en",
        "description": "English translation by Henry Francis Cary with Doré illustrations",
        "has_notes": False,
        "has_images": True,
        "cantos": canto_list,
    }


def parse_it_original():
    """Parse the Italian original."""
    path = os.path.join(EPUB_DIR, "La Divina Commedia di Dante by Dante Alighieri.epub")
    book = epub.read_epub(path)
    
    all_soups = []
    for item_id, _linear in book.spine:
        item = book.get_item_with_id(item_id)
        if not item or item.get_type() != 9:
            continue
        content = item.get_body_content().decode('utf-8', errors='replace')
        soup = BeautifulSoup(content, 'lxml')
        all_soups.append(soup)
    
    canto_list = []
    global_num = 0
    current_section = None
    current_canto = 0
    current_lines = []
    
    for soup in all_soups:
        body = soup.body
        if body is None:
            continue
        
        # Remove boilerplate elements
        for tag in body.find_all('section', class_='pg-boilerplate'):
            tag.decompose()
        for tag in body.find_all('div', id='pg-start-separator'):
            tag.decompose()
        
        for el in body.find_all(['h3', 'p'], recursive=True):
            if el.find_parent('section', class_='pg-boilerplate'):
                continue
            if el.find_parent('div', id='pg-machine-header'):
                continue
            
            if el.name == 'h3':
                h3_text = el.get_text().strip()
                match = re.match(r'(Inferno|Purgatorio|Paradiso)\s*[\u2022\u00b7]\s*Canto\s+(\w+)', h3_text)
                if match:
                    # Confirmed canto header: flush the previous canto before starting a new one.
                    # (Only flush on a real match — a stray non-canto <h3> must not duplicate
                    # the last canto.)
                    if current_section and current_lines:
                        canto_list.append({
                            "section": current_section,
                            "number": current_canto,
                            "title": f"{current_section} \u2022 Canto {INT_TO_ROMAN.get(current_canto, current_canto)}",
                            "global_number": global_num,
                            "lines": current_lines,
                            "notes": [],
                        })
                    current_section = match.group(1)
                    canto_roman = match.group(2)
                    current_canto = ROMAN_TO_INT.get(canto_roman.upper(), 0)
                    if current_canto > 0:
                        global_num += 1
                        current_lines = []
            
            elif el.name == 'p' and current_section and current_canto:
                p_text = el.get_text(separator='\n').strip()
                if not p_text or 'Project Gutenberg' in p_text:
                    continue
                
                for line in p_text.split('\n'):
                    line = line.strip()
                    if line:
                        line_no = len(current_lines) + 1
                        current_lines.append({"n": line_no, "text": line})
    
    if current_section and current_lines:
        canto_list.append({
            "section": current_section,
            "number": current_canto,
            "title": f"{current_section} \u2022 Canto {INT_TO_ROMAN.get(current_canto, current_canto)}",
            "global_number": global_num,
            "lines": current_lines,
            "notes": [],
        })
    
    return {
        "id": "it_original",
        "title": "La Divina Commedia",
        "author": "Dante Alighieri",
        "translator": None,
        "language": "it",
        "description": "Originale italiano",
        "has_notes": False,
        "cantos": canto_list,
    }


def parse_all():
    print("Parsing RU Lozinsky...")
    ru = parse_ru_lozinsky()
    lc = sum(len(c['lines']) for c in ru['cantos'])
    nc = sum(len(c['notes']) for c in ru['cantos'])
    empty = [(c['section'], c['number']) for c in ru['cantos'] if len(c['lines']) == 0]
    print(f"  -> {len(ru['cantos'])} cantos, {lc} lines, {nc} notes")
    if empty:
        print(f"  EMPTY: {empty}")
    
    print("Parsing RU Mina...")
    mina = parse_ru_mina()
    lc = sum(len(c['lines']) for c in mina['cantos'])
    empty = [(c['section'], c['number']) for c in mina['cantos'] if len(c['lines']) == 0]
    print(f"  -> {len(mina['cantos'])} cantos, {lc} lines")
    if empty:
        print(f"  EMPTY: {empty}")
    
    print("Parsing EN Cary...")
    en = parse_en_cary()
    lc = sum(len(c['lines']) for c in en['cantos'])
    empty = [(c['section'], c['number']) for c in en['cantos'] if len(c['lines']) == 0]
    print(f"  -> {len(en['cantos'])} cantos, {lc} lines")
    if empty:
        print(f"  EMPTY: {empty}")
    
    print("Parsing IT Original...")
    it_ = parse_it_original()
    lc = sum(len(c['lines']) for c in it_['cantos'])
    empty = [(c['section'], c['number']) for c in it_['cantos'] if len(c['lines']) == 0]
    print(f"  -> {len(it_['cantos'])} cantos, {lc} lines")
    if empty:
        print(f"  EMPTY: {empty}")
    
    books = {
        "ru_lozinsky": ru,
        "ru_mina": mina,
        "en_cary": en,
        "it_original": it_,
    }
    
    os.makedirs(DATA_DIR, exist_ok=True)
    output_path = os.path.join(DATA_DIR, "books.json")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(books, f, ensure_ascii=False, indent=2)
    print(f"\nSaved to {output_path}")


if __name__ == "__main__":
    parse_all()
