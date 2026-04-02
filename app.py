"""
Syllabus-Based AI Study Assistant - Main Flask Application
=========================================================
A closed-book AI study assistant that works ONLY with uploaded notes.
"""

from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import os
import json
import re
import math
import sqlite3
import hashlib
from datetime import datetime

# PDF parsing
try:
    import PyPDF2
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

# ---------------------------------------------------------------------------
# App Setup
# ---------------------------------------------------------------------------
app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# ---------------------------------------------------------------------------
# Database Initialisation
# ---------------------------------------------------------------------------
DB_PATH = "study_assistant.db"

def init_db():
    """Create the SQLite tables if they don't exist."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT    NOT NULL,
            content  TEXT    NOT NULL,
            uploaded TEXT    NOT NULL
        )
    """)
    con.commit()
    con.close()

init_db()

# ---------------------------------------------------------------------------
# Helper: Text Extraction & Cleaning
# ---------------------------------------------------------------------------

# Patterns that identify noisy / non-prose lines from slide-style PDFs
_NOISE_PATTERNS = [
    re.compile(r'^\s*$'),                                    # blank lines
    re.compile(r'^[^a-zA-Z]*$'),                             # no letters at all
    re.compile(r'#'),                                        # Python/code comments
    re.compile(r'=\s*\d'),                                   # assignments like a = 1
    re.compile(r'\b(int|float|str|print|input|def|import|return|class|for|while|if|else|elif|try|except)\s*[\(=]'),
    re.compile(r'^\s*[a-z_]+\s*[=,]\s*[a-z0-9_"\',\s]+$'), # short code assignments
    re.compile(r'https?://'),                                # URLs
    re.compile(r'^[A-Z][a-z]+(\s[A-Z][a-z]+){0,3}$'),      # Short title-case headings ≤4 words
    # ---- Slide-specific patterns ----
    re.compile(r'^WAP\b', re.IGNORECASE),                   # "WAP to input..."
    re.compile(r'^Write\s+a\s+(Program|program|code)\b'),   # "Write a Program to..."
    re.compile(r'[+\-*/%]\s*[+\-*/%]\s*[+\-*/%]'),          # operator tables: + - * / %
    re.compile(r'(==|!=|>=|<=|\|\||&&).*(==|!=|>=|<=|\|\||&&)'), # repeated operators
    re.compile(r'^Letters?\s*[–-]'),                         # "Letters – A to Z" slide headers
    re.compile(r'\bSpecial\s+Symbols\b'),                    # "Special Symbols" slide
    re.compile(r'^(True|False)\s+(if|when|for)\b'),          # exercise answers like "Print True if"
    re.compile(r'\bWhitespaces?\s*[–-]'),                    # "Whitespaces – Blank Space..."
    re.compile(r'(\bASCII\b|\bUnicode\b).{0,30}(process|handle|represent)'),  # low-level encoding slides
    re.compile(r'\bgive\s+code\b', re.IGNORECASE),          # "give code eg of all 3"
    re.compile(r'input\s*\(\s*\)'),                          # bare input() calls
    re.compile(r'^Print\s+(True|False)\b'),                 # "Print True if a is..."
    re.compile(r'\bLiteral[s]?\b.{0,20}\bor\b'),            # "data or literals" slide junk
    re.compile(r'Logical\s+Operators\s*\('),                # "Logical Operators ( not, and"
]

# Minimum number of words a line must have to be kept
_MIN_LINE_WORDS = 7   # raised from 6 to be stricter

# Minimum ratio of alphabetic characters (filters symbol/operator-heavy lines)
_MIN_ALPHA_RATIO = 0.60


def _is_noisy_line(line: str) -> bool:
    """Return True if the line is a slide fragment, code snippet, or header noise."""
    stripped = line.strip()
    if not stripped:
        return True
    # Word count threshold
    if len(stripped.split()) < _MIN_LINE_WORDS:
        return True
    # Alpha ratio: lines dominated by symbols/numbers are noise
    alpha_ratio = sum(c.isalpha() for c in stripped) / max(len(stripped), 1)
    if alpha_ratio < _MIN_ALPHA_RATIO:
        return True
    # Matches any known noise pattern
    for pat in _NOISE_PATTERNS:
        if pat.search(stripped):
            return True
    return False


def clean_extracted_text(raw: str) -> str:
    """
    Remove slide-style noise from extracted text and fix sentence boundaries:
    - Strip header/title-only lines (e.g. "Apna College", "Type Casting")
    - Remove code fragments (assignments, function calls, comments)
    - Remove lines shorter than _MIN_LINE_WORDS words
    - Ensure every kept line ends with sentence-terminating punctuation so
      adjacent lines don't fuse into run-on sentences when joined.
    - Collapse multiple blank lines.
    Returns cleaned prose suitable for indexing.
    """
    _SENTENCE_END = frozenset('.!?:;')
    lines = raw.splitlines()
    clean_lines = []
    for line in lines:
        if not _is_noisy_line(line):
            s = line.strip()
            # Guarantee a period at the end so sentences stay separated
            if s and s[-1] not in _SENTENCE_END:
                s += '.'
            clean_lines.append(s)
    # Join with a space (not bare newline) so sentence splitter works cleanly
    cleaned = ' '.join(clean_lines)
    # Normalise multiple spaces
    cleaned = re.sub(r'  +', ' ', cleaned)
    return cleaned.strip()


def extract_text_from_pdf(filepath: str) -> str:
    """Extract raw text from a PDF file using PyPDF2, then clean it."""
    if not PDF_SUPPORT:
        return ""
    text_parts = []
    with open(filepath, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    raw = "\n".join(text_parts)
    return clean_extracted_text(raw)


def extract_text_from_txt(filepath: str) -> str:
    """Read a plain text file and clean it."""
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()
    return clean_extracted_text(raw)


def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> list:
    """
    Split cleaned text into overlapping word-level chunks for TF-IDF search.
    Returns a list of chunk strings.
    """
    words = text.split()
    chunks = []
    step = chunk_size - overlap
    for i in range(0, len(words), step):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
    return chunks

# ---------------------------------------------------------------------------
# TF-IDF Implementation (pure Python - no sklearn dependency)
# ---------------------------------------------------------------------------

def tokenize(text: str) -> list:
    """Lowercase, strip punctuation, split into tokens."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return [w for w in text.split() if len(w) > 2]


STOP_WORDS = set([
    "the","a","an","and","or","but","in","on","at","to","for","of","with",
    "is","are","was","were","be","been","being","have","has","had","do","does",
    "did","will","would","could","should","may","might","shall","can","this",
    "that","these","those","it","its","we","you","he","she","they","them",
    "their","our","your","his","her","i","me","my","am","not","from","by",
    "as","if","so","about","into","than","then","there","here","just","also"
])

def remove_stopwords(tokens: list) -> list:
    return [t for t in tokens if t not in STOP_WORDS]


class TFIDFSearchEngine:
    """
    Lightweight TF-IDF search engine backed by an in-memory index.
    The index is rebuilt whenever notes are added/removed.
    """

    def __init__(self):
        self.chunks: list   = []   # list of raw chunk strings
        self.tf_matrix: list = []  # tf_matrix[i][term] = tf score
        self.idf_map: dict  = {}   # idf_map[term] = idf value
        self.ready: bool    = False

    # ---- Building the index -----------------------------------------------

    def build_index(self, all_text_chunks: list):
        """
        Build TF-IDF index from a flat list of text chunks.
        Called after any note upload or deletion.
        """
        self.chunks = all_text_chunks
        if not self.chunks:
            self.tf_matrix = []
            self.idf_map   = {}
            self.ready     = False
            return

        N = len(self.chunks)
        token_sets = []

        # Calculate Term Frequency per chunk
        self.tf_matrix = []
        for chunk in self.chunks:
            tokens = remove_stopwords(tokenize(chunk))
            freq: dict = {}
            for t in tokens:
                freq[t] = freq.get(t, 0) + 1
            total = max(len(tokens), 1)
            tf = {t: freq[t] / total for t in freq}
            self.tf_matrix.append(tf)
            token_sets.append(set(freq.keys()))

        # Calculate Inverse Document Frequency
        doc_freq: dict = {}
        for ts in token_sets:
            for term in ts:
                doc_freq[term] = doc_freq.get(term, 0) + 1
        self.idf_map = {
            term: math.log((N + 1) / (df + 1)) + 1
            for term, df in doc_freq.items()
        }

        self.ready = True

    def _tfidf_vector(self, tf: dict) -> dict:
        return {term: tf_val * self.idf_map.get(term, 0)
                for term, tf_val in tf.items()}

    def _cosine_similarity(self, vec_a: dict, vec_b: dict) -> float:
        dot = sum(vec_a.get(t, 0) * vec_b.get(t, 0) for t in vec_b)
        mag_a = math.sqrt(sum(v ** 2 for v in vec_a.values()))
        mag_b = math.sqrt(sum(v ** 2 for v in vec_b.values()))
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)

    # ---- Searching --------------------------------------------------------

    def search(self, query: str, top_k: int = 3, threshold: float = 0.05) -> list:
        """
        Return top_k chunks most similar to the query.
        Returns [] if nothing scores above threshold.
        """
        if not self.ready or not self.chunks:
            return []

        q_tokens = remove_stopwords(tokenize(query))
        if not q_tokens:
            return []

        q_freq: dict = {}
        for t in q_tokens:
            q_freq[t] = q_freq.get(t, 0) + 1
        total_q = max(len(q_tokens), 1)
        q_tf = {t: q_freq[t] / total_q for t in q_freq}
        q_vec = self._tfidf_vector(q_tf)

        scores = []
        for i, chunk in enumerate(self.chunks):
            doc_vec = self._tfidf_vector(self.tf_matrix[i])
            score   = self._cosine_similarity(q_vec, doc_vec)
            scores.append((score, chunk))

        scores.sort(key=lambda x: x[0], reverse=True)
        results = [chunk for score, chunk in scores[:top_k] if score >= threshold]
        return results


# Global search engine instance
search_engine = TFIDFSearchEngine()


def reload_search_engine():
    """Re-read all notes from DB and rebuild the TF-IDF index."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT content FROM notes")
    rows = cur.fetchall()
    con.close()

    all_chunks = []
    for (content,) in rows:
        all_chunks.extend(chunk_text(content))
    search_engine.build_index(all_chunks)


reload_search_engine()

# ---------------------------------------------------------------------------
# NLP Helpers: Question / MCQ / Summary Generation
# ---------------------------------------------------------------------------

def extract_sentences(text: str) -> list:
    """
    Split text into clean, meaningful sentences.
    Strategy:
    1. First split on newlines (each line is already a logical sentence after
       clean_extracted_text ensured periods at line ends).
    2. Then split each line further on .!? boundaries to handle multi-sentence
       lines from PDFs.
    3. Filter: drop fragments < 7 words, code-like lines, symbol-heavy lines.
    """
    # Step 1 & 2: split on newlines then on sentence-ending punctuation
    raw_sentences = []
    for line in text.splitlines():
        # Split on . ! ? followed by whitespace or end of string
        parts = re.split(r'(?<=[.!?])(?:\s+|$)', line.strip())
        raw_sentences.extend(parts)

    # Also handle text that arrived as one long string (no newlines)
    if len(raw_sentences) <= 1:
        raw_sentences = re.split(r'(?<=[.!?])\s+', text.strip())

    result = []
    for s in raw_sentences:
        s = s.strip()
        if len(s.split()) < 7:
            continue
        if _is_noisy_line(s):
            continue
        alpha_ratio = sum(c.isalpha() for c in s) / max(len(s), 1)
        if alpha_ratio < 0.55:
            continue
        result.append(s)
    return result


def extract_definitions(text: str) -> list:
    """Find sentences that look like definitions (contain 'is', 'are', 'refers to', etc.)."""
    patterns = [
        r'.+\s+is\s+(a|an|the)\s+.+',
        r'.+\s+refers? to\s+.+',
        r'.+\s+defined as\s+.+',
        r'.+\s+means?\s+.+',
        r'.+\s+consists? of\s+.+',
    ]
    results = []
    for sentence in extract_sentences(text):
        for pat in patterns:
            if re.search(pat, sentence, re.IGNORECASE):
                results.append(sentence)
                break
    return results


def extract_key_points(text: str) -> list:
    """Return the most informative sentences based on token richness."""
    sentences = extract_sentences(text)
    scored = []
    for s in sentences:
        tokens = remove_stopwords(tokenize(s))
        score  = len(set(tokens))  # unique informative tokens
        scored.append((score, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [s for _, s in scored[:15]]


def generate_short_questions(sentences: list) -> list:
    """2-mark questions: 'What is X?' with short answer from definition sentences."""
    questions = []  # list of {"question": ..., "answer": ...}
    seen = set()
    for sent in sentences[:15]:
        match = re.match(r'^(.+?)\s+(is|are|refers? to|means?)\s+(.+)', sent, re.IGNORECASE)
        if match:
            subject = match.group(1).strip()
            if len(subject.split()) <= 8:
                q = f"What {match.group(2)} {subject}?"
                # Short answer = the definition part (first clause)
                answer = re.split(r'[.;]', match.group(3))[0].strip()
                if q not in seen:
                    seen.add(q)
                    questions.append({"question": q, "answer": answer})
    # Fallback: "Define X" with the full sentence as answer
    for s in sentences:
        if len(questions) >= 8:
            break
        first_clause = s.split('.')[0].strip()
        q = f"Define: {first_clause}?"
        if q not in seen and len(s) < 200:
            seen.add(q)
            questions.append({"question": q, "answer": s.strip()})
    return questions[:8]


def build_topic_answer(seed_sentence: str, all_sentences: list, target_count: int) -> str:
    """
    Build a rich multi-sentence answer anchored to seed_sentence.
    - Extracts key tokens from the seed.
    - Scores all other sentences by keyword overlap.
    - Returns seed + top related sentences joined into a paragraph.
    """
    seed_tokens = set(remove_stopwords(tokenize(seed_sentence)))
    if not seed_tokens:
        return seed_sentence.strip()

    scored = []
    for s in all_sentences:
        if s.strip() == seed_sentence.strip():
            continue
        s_tokens = set(remove_stopwords(tokenize(s)))
        overlap  = len(seed_tokens & s_tokens)
        if overlap > 0:
            scored.append((overlap, s.strip()))

    scored.sort(key=lambda x: x[0], reverse=True)
    collected = [seed_sentence.strip()] + [s for _, s in scored[:target_count - 1]]
    return ' '.join(collected)


def generate_medium_questions(sentences: list, full_text: str) -> list:
    """5-mark questions: proper interrogative questions with 5-6 sentence answers."""
    questions = []  # list of {"question": ..., "answer": ...}
    seen_q = set()

    for sent in sentences[:20]:
        q = None

        # Pattern 1: definition sentence
        m = re.match(r'^(.{5,60})\s+(is|are)\s+(a|an|the)\s+(.+)', sent, re.IGNORECASE)
        if m:
            subject = m.group(1).strip().rstrip(',')
            q = f"What {m.group(2)} {subject}? Explain in detail."

        # Pattern 2: keyword sentence
        if not q:
            km = re.search(
                r'\b(importance|role|types?|functions?|methods?|process|steps?'
                r'|advantages?|disadvantages?|features?|characteristics?|properties|uses?)\b',
                sent, re.IGNORECASE)
            if km:
                keyword = km.group(1)
                before  = sent[:km.start()].strip().split()
                subject = " ".join(before[-4:]) if before else "this concept"
                q = f"Explain the {keyword} of {subject}."

        # Pattern 3: fallback
        if not q and len(sent.split()) >= 8:
            topic = " ".join(sent.split()[:6]).rstrip(',.;:')
            q = f"Explain the following concept in detail: '{topic}'."

        if q and q not in seen_q:
            seen_q.add(q)
            rich_answer = build_topic_answer(sent, sentences, target_count=6)
            questions.append({"question": q, "answer": rich_answer})

        if len(questions) >= 6:
            break

    return questions


def generate_long_questions(sentences: list) -> list:
    """10-mark questions: broad analytical questions with 10-12 sentence answers."""
    templates = [
        "Discuss in detail the following concept from your notes: '{topic}'.",
        "Explain with examples: '{topic}'.",
        "Compare and contrast the key ideas related to: '{topic}'.",
        "Write a detailed note on: '{topic}'.",
    ]
    questions = []  # list of {"question": ..., "answer": ...}
    seen_q = set()
    for i, sent in enumerate(sentences[:8]):
        topic = " ".join(sent.split()[:8]).rstrip(',.;:')
        tmpl  = templates[i % len(templates)]
        q = tmpl.format(topic=topic)
        if q not in seen_q:
            seen_q.add(q)
            rich_answer = build_topic_answer(sent, sentences, target_count=12)
            questions.append({"question": q, "answer": rich_answer})
        if len(questions) >= 4:
            break
    return questions


def generate_mcqs(sentences: list, full_text: str) -> list:
    """
    Generate proper multiple-choice questions from notes.
    Strategy:
      1. Find definition-style sentences: "X is a/an Y..." → "What is X?"
      2. For factual sentences → "Which of the following is TRUE about [topic]?"
    Distractors are drawn from other definitions in the notes.
    """
    import random

    # ---- Step 1: Extract (subject, definition) pairs from notes ----
    def_pattern = re.compile(
        r'^(.{4,60})\s+(is|are)\s+(a|an|the)\s+(.{10,200})',
        re.IGNORECASE
    )

    pairs = []   # list of {subject, answer, sentence}
    for sent in sentences:
        m = def_pattern.match(sent.strip())
        if not m:
            continue
        subject   = m.group(1).strip().rstrip(',')
        qualifier = m.group(3)          # 'a' / 'an' / 'the'
        definition = m.group(4).strip()
        # Keep definition short enough to be a readable option
        definition = re.split(r'[.;]', definition)[0].strip()  # first clause only
        if len(definition.split()) < 3 or len(definition.split()) > 25:
            continue
        if len(subject.split()) > 7:
            continue
        answer = f"{qualifier} {definition}".capitalize()
        pairs.append({"subject": subject, "answer": answer, "sent": sent})

    # ---- Step 2: Build MCQs from definition pairs ----
    mcqs = []
    all_answers = [p["answer"] for p in pairs]

    for i, pair in enumerate(pairs):
        subject = pair["subject"]
        answer  = pair["answer"]
        verb    = "is" if not subject.lower().endswith("s") else "are"

        # 3 distractors = other definitions (not the correct one)
        distractors = [a for j, a in enumerate(all_answers)
                       if j != i and a.lower() != answer.lower()][:3]
        # Pad with generic fallbacks if needed
        fallbacks = ["None of the above", "All of the above", "Not mentioned in notes"]
        for fb in fallbacks:
            if len(distractors) >= 3:
                break
            distractors.append(fb)

        options = distractors[:3] + [answer]
        random.shuffle(options)

        mcqs.append({
            "question": f"What {verb} {subject}?",
            "options":  options,
            "answer":   answer
        })
        if len(mcqs) >= 10:
            break

    # ---- Step 3: If not enough definition pairs, fall back to True/False style ----
    if len(mcqs) < 5:
        for sent in sentences:
            if len(mcqs) >= 10:
                break
            words = sent.split()
            if len(words) < 8:
                continue
            # Topic = first noun phrase (first 4 words)
            topic = " ".join(words[:4])
            # Correct answer is the sentence itself (truncated)
            answer = sent[:120].strip()
            # Distractors: other sentences
            distractors = [s[:120].strip() for s in sentences
                           if s != sent and len(s.split()) >= 8][:3]
            for fb in ["None of the above", "All of the above", "Not mentioned in notes"]:
                if len(distractors) >= 3:
                    break
                distractors.append(fb)
            options = distractors[:3] + [answer]
            random.shuffle(options)
            mcqs.append({
                "question": f"Which of the following statements about '{topic}' is TRUE?",
                "options":  options,
                "answer":   answer
            })

    return mcqs


# ---------------------------------------------------------------------------
# Routes: Frontend Pages
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/upload")
def upload_page():
    return render_template("upload.html")

@app.route("/doubt")
def doubt_page():
    return render_template("doubt.html")

@app.route("/questions")
def questions_page():
    return render_template("questions.html")

@app.route("/quiz")
def quiz_page():
    return render_template("quiz.html")

@app.route("/revision")
def revision_page():
    return render_template("revision.html")

# ---------------------------------------------------------------------------
# Routes: API
# ---------------------------------------------------------------------------

@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Upload a PDF or TXT note file."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    filename  = file.filename
    ext       = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ("pdf", "txt"):
        return jsonify({"error": "Only PDF and TXT files are supported"}), 400

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    # Extract text
    if ext == "pdf":
        if not PDF_SUPPORT:
            return jsonify({"error": "PyPDF2 is not installed. Cannot parse PDF."}), 500
        content = extract_text_from_pdf(filepath)
    else:
        content = extract_text_from_txt(filepath)

    if not content.strip():
        return jsonify({"error": "Could not extract text from file. File may be empty or unsupported."}), 400

    # Persist to DB
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(
        "INSERT INTO notes (filename, content, uploaded) VALUES (?, ?, ?)",
        (filename, content, datetime.now().isoformat())
    )
    con.commit()
    con.close()

    reload_search_engine()
    return jsonify({"message": f"'{filename}' uploaded successfully.", "chars": len(content)})


@app.route("/api/notes", methods=["GET"])
def api_list_notes():
    """Return list of uploaded notes."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id, filename, uploaded FROM notes ORDER BY id DESC")
    rows = cur.fetchall()
    con.close()
    return jsonify([{"id": r[0], "filename": r[1], "uploaded": r[2]} for r in rows])


@app.route("/api/notes/<int:note_id>", methods=["DELETE"])
def api_delete_note(note_id):
    """Delete a note by ID."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    con.commit()
    con.close()
    reload_search_engine()
    return jsonify({"message": "Note deleted."})


@app.route("/api/ask", methods=["POST"])
def api_ask():
    """
    Doubt Solver: search only within uploaded notes using TF-IDF.
    Accepts 'seen_sentences' list from the client so repeat questions
    return NEW sentences from the notes instead of the same answer.
    """
    data        = request.get_json() or {}
    query       = data.get("question", "").strip()
    client_seen = set(data.get("seen_sentences", []))  # keys of sentences already shown

    if not query:
        return jsonify({"error": "Question is required."}), 400

    # Wider search pool to ensure we get fresh content even on repeat queries
    results = search_engine.search(query, top_k=8, threshold=0.03)
    if not results:
        return jsonify({
            "answer": "This topic is not available in uploaded notes.",
            "found": False
        })

    # Build a deduplicated candidate list (key, sentence) across all chunks
    all_candidates: list = []
    dedup_keys: set      = set()

    for chunk in results:
        parts = re.split(r'(?<=[.!?])\s+', chunk.strip())
        for part in parts:
            part = part.strip()
            if not part or len(part.split()) < 5:
                continue
            key = re.sub(r'[^a-z0-9\s]', '', part.lower()).strip()
            if key and key not in dedup_keys:
                dedup_keys.add(key)
                all_candidates.append((key, part))

    if not all_candidates:
        return jsonify({"answer": "Could not extract a clear answer from the notes.", "found": False})

    # Prefer sentences the user has NOT seen yet; fall back to seen ones if needed
    fresh   = [(k, s) for k, s in all_candidates if k not in client_seen]
    already = [(k, s) for k, s in all_candidates if k in client_seen]
    chosen  = (fresh + already)[:5]

    answer_sentences = [s for _, s in chosen]
    returned_keys    = [k for k, _ in chosen]

    return jsonify({
        "answer":        ' '.join(answer_sentences),
        "found":         True,
        "returned_keys": returned_keys  # client stores these and sends back next time
    })


@app.route("/api/generate-questions", methods=["POST"])
def api_generate_questions():
    """Generate 2/5/10-mark questions with answers from all uploaded notes."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT content FROM notes")
    rows = cur.fetchall()
    con.close()

    if not rows:
        return jsonify({"error": "No notes uploaded yet."}), 400

    full_text = "\n".join(r[0] for r in rows)
    sentences = extract_sentences(full_text)
    defs      = extract_definitions(full_text)

    # Each generator now returns [{"question": ..., "answer": ...}]
    short_qs  = generate_short_questions(defs if defs else sentences)
    medium_qs = generate_medium_questions(sentences, full_text)
    long_qs   = generate_long_questions(sentences)

    return jsonify({
        "short":  short_qs,
        "medium": medium_qs,
        "long":   long_qs
    })


@app.route("/api/revision", methods=["GET"])
def api_revision():
    """Quick Revision: extract key points, definitions, and important concepts."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT content FROM notes")
    rows = cur.fetchall()
    con.close()

    if not rows:
        return jsonify({"error": "No notes uploaded yet."}), 400

    full_text   = "\n".join(r[0] for r in rows)
    key_points  = extract_key_points(full_text)
    definitions = extract_definitions(full_text)
    sentences   = extract_sentences(full_text)

    # "Important concepts" = sentences with certain indicator words
    concepts = [s for s in sentences if re.search(
        r'\b(important|note|remember|key|concept|principle|law|theorem|formula|rule|significant)\b',
        s, re.IGNORECASE)][:10]

    return jsonify({
        "key_points":  key_points,
        "definitions": definitions[:10],
        "concepts":    concepts
    })


@app.route("/api/quiz", methods=["GET"])
def api_quiz():
    """Generate MCQs from uploaded notes."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT content FROM notes")
    rows = cur.fetchall()
    con.close()

    if not rows:
        return jsonify({"error": "No notes uploaded yet."}), 400

    full_text = "\n".join(r[0] for r in rows)
    sentences = extract_sentences(full_text)
    mcqs      = generate_mcqs(sentences, full_text)

    if not mcqs:
        return jsonify({"error": "Could not generate quiz questions from notes."}), 400

    return jsonify({"questions": mcqs})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print(" Syllabus-Based AI Study Assistant")
    print(" Running at http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=True, host="0.0.0.0", port=5000)

