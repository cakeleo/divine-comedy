#!/usr/bin/env python3
"""Build standalone DivinaCommedia.html with inlined data, no server needed."""
import json, re, urllib.parse

# Read sources
with open('static/index.html', 'r') as f:
    html = f.read()

with open('data/books.json', 'r') as f:
    books = json.load(f)

# Build S.books metadata (what /api/books returns)
books_meta = {}
for bid, b in books.items():
    cantos = b.get('cantos', [])
    total_lines = sum(len(c.get('lines', [])) for c in cantos)
    books_meta[bid] = {
        'id': bid,
        'title': b['title'],
        'author': b['author'],
        'translator': b.get('translator'),
        'language': b['language'],
        'description': b.get('description', ''),
        'has_notes': b.get('has_notes', False),
        'has_images': b.get('has_images', False),
        'canto_count': len(cantos),
        'total_lines': total_lines,
        'sections': sorted({c.get('section') for c in cantos if c.get('section')}),
    }

# Build canto list for each book (what /api/books/{id}/cantos returns)
canto_lists = {}
for bid, b in books.items():
    canto_lists[bid] = []
    for c in b.get('cantos', []):
        canto_lists[bid].append({
            'section': c['section'],
            'number': c['number'],
            'title': c.get('title', ''),
            'global_number': c['global_number'],
        })

# Build the DATA object (full books.json, already structured)
# The canto data is already in the right format for direct use
# We just need to be able to look up: DATA[bookId].cantos[cantoIndex]
# where cantoIndex = globalNumber - 1 (since global_number starts at 1)

# Generate the JavaScript code
data_js = 'const BOOKS_DATA = ' + json.dumps(books, ensure_ascii=False) + ';\n'
meta_js = 'const BOOKS_META = ' + json.dumps(books_meta, ensure_ascii=False) + ';\n'
canto_list_js = 'const CANTO_LISTS = ' + json.dumps(canto_lists, ensure_ascii=False) + ';\n'

# New api() function that reads from inlined data
new_api = '''async function api(path) {
  // Simulate network delay for smooth UI
  await new Promise(r => setTimeout(r, 0));

  if (path === '/api/books') {
    return BOOKS_META;
  }

  const m1 = path.match(/^\\/api\\/books\\/([^\\/]+)\\/cantos$/);
  if (m1) {
    return CANTO_LISTS[m1[1]] || [];
  }

  const m2 = path.match(/^\\/api\\/books\\/([^\\/]+)\\/canto\\/(\\d+)$/);
  if (m2) {
    const bookId = m2[1];
    const gn = parseInt(m2[2]);
    const book = BOOKS_DATA[bookId];
    if (!book) throw new Error('Book not found');
    const canto = book.cantos.find(c => c.global_number === gn);
    if (!canto) throw new Error('Canto not found');
    return canto;
  }

  throw new Error('Unknown API path: ' + path);
}'''

# Find and replace the api function
old_api_start = html.index('async function api(path) {')
# Find the next function definition after api
old_api_end = html.index('\nfunction ', old_api_start + 1)
old_api = html[old_api_start:old_api_end]
html = html.replace(old_api, new_api)

# Insert the data before the script
insert_pos = html.index('<script>') + len('<script>')
html = html[:insert_pos] + '\n' + data_js + meta_js + canto_list_js + html[insert_pos:]

# Remove Google Fonts links (require internet) — keep system fonts as fallback
html = re.sub(r'<link rel="preconnect"[^>]*>\s*', '', html)
html = re.sub(r'<link href="https://fonts.googleapis.com[^"]*"[^>]*>\s*', '', html)

# Update image paths: the HTML will be in the same dir as en_images/
# JSON has paths like /en_images/xxx.jpg → en_images/xxx.jpg (relative)
html = html.replace('"/en_images/', '"en_images/')

# Sync images: always reconcile static/en_images -> deploy/en_images
# (copy/update all, remove stale files no longer in source)
import shutil, os

DEPLOY_IMG = 'deploy/en_images'
os.makedirs(DEPLOY_IMG, exist_ok=True)
src_dir = 'static/en_images'
if os.path.isdir(src_dir):
    src_files = set(os.listdir(src_dir))
    for f in src_files:
        shutil.copy2(os.path.join(src_dir, f), os.path.join(DEPLOY_IMG, f))
    dest_files = set(os.listdir(DEPLOY_IMG))
    for stale in dest_files - src_files:
        stale_path = os.path.join(DEPLOY_IMG, stale)
        os.remove(stale_path)
        print(f'Removed stale image: {stale}')
else:
    # No source images: clear dest to avoid serving stale images
    for f in os.listdir(DEPLOY_IMG):
        os.remove(os.path.join(DEPLOY_IMG, f))

# Sync PWA assets (icons + manifest) into deploy/
for name in ('apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'manifest.json'):
    src = os.path.join('static', name)
    if os.path.isfile(src):
        os.makedirs('deploy', exist_ok=True)
        shutil.copy2(src, os.path.join('deploy', name))
        print(f'Copied: {name}')

with open('deploy/index.html', 'w') as f:
    f.write(html)

print(f'Done! deploy/index.html ({len(html)} bytes)')
