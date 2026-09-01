"""
Flask server for the Divine Comedy reader.
Serves the parsed book data via JSON API and the frontend.
"""
import json
import os
from flask import Flask, jsonify, send_from_directory, request

app = Flask(__name__, static_folder="static", static_url_path="")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
STATIC_DIR = os.path.join(BASE_DIR, "static")
BOOKS_PATH = os.path.join(DATA_DIR, "books.json")

# Load books on startup
with open(BOOKS_PATH, 'r', encoding='utf-8') as f:
    books = json.load(f)


@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/api/books")
def get_books():
    """List all available books with metadata."""
    result = {}
    for bid, book in books.items():
        cantos = book["cantos"]
        result[bid] = {
            "id": book["id"],
            "title": book["title"],
            "author": book["author"],
            "translator": book.get("translator"),
            "language": book["language"],
            "description": book.get("description", ""),
            "has_notes": book.get("has_notes", False),
            "has_images": book.get("has_images", False),
            "canto_count": len(cantos),
            "total_lines": sum(len(c["lines"]) for c in cantos),
            "sections": sorted({c["section"] for c in cantos}),
        }
    return jsonify(result)


@app.route("/api/books/<book_id>/cantos")
def get_cantos(book_id):
    """List all cantos for a book."""
    if book_id not in books:
        return jsonify({"error": "Book not found"}), 404
    
    book = books[book_id]
    result = []
    for c in book["cantos"]:
        result.append({
            "section": c["section"],
            "number": c["number"],
            "title": c["title"],
            "global_number": c["global_number"],
            "line_count": len(c["lines"]),
            "note_count": len(c.get("notes", [])),
        })
    return jsonify(result)


@app.route("/api/books/<book_id>/canto/<int:global_number>")
def get_canto(book_id, global_number):
    """Get a specific canto by global number (1-100)."""
    if book_id not in books:
        return jsonify({"error": "Book not found"}), 404
    
    book = books[book_id]
    canto = None
    for c in book["cantos"]:
        if c["global_number"] == global_number:
            canto = c
            break
    
    if canto is None:
        return jsonify({"error": "Canto not found"}), 404
    
    return jsonify({
        "section": canto["section"],
        "number": canto["number"],
        "global_number": canto["global_number"],
        "title": canto["title"],
        "lines": canto["lines"],
        "notes": canto.get("notes", []),
        "images": canto.get("images", []),
    })


@app.route("/api/books/<book_id>/canto/by-section/<section>/<int:number>")
def get_canto_by_section(book_id, section, number):
    """Get a canto by section and number within section."""
    if book_id not in books:
        return jsonify({"error": "Book not found"}), 404
    
    book = books[book_id]
    canto = None
    for c in book["cantos"]:
        if c["section"] == section and c["number"] == number:
            canto = c
            break
    
    if canto is None:
        return jsonify({"error": "Canto not found"}), 404
    
    return jsonify({
        "section": canto["section"],
        "number": canto["number"],
        "global_number": canto["global_number"],
        "title": canto["title"],
        "lines": canto["lines"],
        "notes": canto.get("notes", []),
        "images": canto.get("images", []),
    })


@app.route("/api/search")
def search():
    """Simple search across all books."""
    q = request.args.get("q", "").lower()
    if len(q) > 200:
        q = q[:200]
    if not q or len(q) < 2:
        return jsonify([])
    
    results = []
    for book_id, book in books.items():
        for canto in book["cantos"]:
            for line in canto["lines"]:
                if q in line["text"].lower():
                    results.append({
                        "book_id": book_id,
                        "book_title": book["title"],
                        "section": canto["section"],
                        "canto_number": canto["number"],
                        "global_number": canto["global_number"],
                        "line_number": line["n"],
                        "text": line["text"],
                    })
            for note in canto.get("notes", []):
                if q in note["text"].lower():
                    results.append({
                        "book_id": book_id,
                        "book_title": book["title"],
                        "section": canto["section"],
                        "canto_number": canto["number"],
                        "global_number": canto["global_number"],
                        "type": "note",
                        "ref": note["ref"],
                        "text": note["text"],
                    })
        if len(results) > 200:
            break
    
    return jsonify(results[:200])


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG") == "1"
    print("Starting Divine Comedy Reader server...")
    print("Open http://localhost:5000 in your browser")
    app.run(host="127.0.0.1", port=5000, debug=debug)
