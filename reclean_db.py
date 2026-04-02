"""
Re-clean all existing notes in the DB using the UPDATED noise filter.
Run this after strengthening app.py noise patterns.
"""
import sqlite3
import re

DB_PATH = "study_assistant.db"

_NOISE_PATTERNS = [
    re.compile(r'^\s*$'),
    re.compile(r'^[^a-zA-Z]*$'),
    re.compile(r'#'),
    re.compile(r'=\s*\d'),
    re.compile(r'\b(int|float|str|print|input|def|import|return|class|for|while|if|else|elif|try|except)\s*[\(=]'),
    re.compile(r"^\s*[a-z_]+\s*[=,]\s*[a-z0-9_\"',\s]+$"),
    re.compile(r'https?://'),
    re.compile(r'^[A-Z][a-z]+(\s[A-Z][a-z]+){0,3}$'),
    # Slide-specific
    re.compile(r'^WAP\b', re.IGNORECASE),
    re.compile(r'^Write\s+a\s+(Program|program|code)\b'),
    re.compile(r'[+\-*/%]\s*[+\-*/%]\s*[+\-*/%]'),
    re.compile(r'(==|!=|>=|<=|\|\||&&).*(==|!=|>=|<=|\|\||&&)'),
    re.compile(r'^Letters?\s*[\u2013-]'),
    re.compile(r'\bSpecial\s+Symbols\b'),
    re.compile(r'^(True|False)\s+(if|when|for)\b'),
    re.compile(r'\bWhitespaces?\s*[\u2013-]'),
    re.compile(r'(\bASCII\b|\bUnicode\b).{0,30}(process|handle|represent)'),
]
_MIN_LINE_WORDS = 7
_MIN_ALPHA_RATIO = 0.60


def _is_noisy(line):
    s = line.strip()
    if not s:
        return True
    if len(s.split()) < _MIN_LINE_WORDS:
        return True
    alpha_ratio = sum(c.isalpha() for c in s) / max(len(s), 1)
    if alpha_ratio < _MIN_ALPHA_RATIO:
        return True
    for p in _NOISE_PATTERNS:
        if p.search(s):
            return True
    return False


def clean_extracted_text(raw):
    lines = raw.splitlines()
    clean_lines = [line.strip() for line in lines if not _is_noisy(line)]
    cleaned = "\n".join(clean_lines)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    return cleaned.strip()


con = sqlite3.connect(DB_PATH)
cur = con.cursor()
rows = cur.execute("SELECT id, filename, content FROM notes").fetchall()

print(f"Found {len(rows)} note(s) in DB. Re-cleaning with updated filters...")

for note_id, filename, content in rows:
    original_chars = len(content)
    cleaned = clean_extracted_text(content)
    cleaned_chars = len(cleaned)
    removed = original_chars - cleaned_chars
    cur.execute("UPDATE notes SET content = ? WHERE id = ?", (cleaned, note_id))
    print(f"  [{note_id}] {filename}: {original_chars} -> {cleaned_chars} chars ({removed} removed)")
    if cleaned:
        preview = cleaned[:300].replace('\n', ' ')
        print(f"  Preview: {preview}...")

con.commit()
con.close()
print("\nDone. Flask auto-reloader will rebuild the TF-IDF index on next request.")
