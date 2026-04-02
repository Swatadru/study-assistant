# 🎓 Syllabus-Based AI Study Assistant
### Note-Restricted Doubt Solver · Question Generator · Quiz Mode · Quick Revision

> **Closed-Book AI** — Answers come **only** from your uploaded notes. No internet, no hallucinations.

---

## 📁 Project Structure

```
study-assistant/
├── app.py                          # Flask backend (all logic here)
├── requirements.txt                # Python dependencies
├── study_assistant.db              # SQLite DB (auto-created on first run)
│
├── templates/                      # Jinja2 HTML pages
│   ├── base.html                   # Shared layout + sidebar nav
│   ├── index.html                  # Home page
│   ├── upload.html                 # Upload Notes page
│   ├── doubt.html                  # Ask Doubt (chat interface)
│   ├── revision.html               # Quick Revision page
│   ├── questions.html              # Exam Question Generator page
│   └── quiz.html                   # Quiz Mode page
│
├── static/
│   ├── css/
│   │   └── style.css               # Dark glassmorphism UI
│   └── js/
│       ├── main.js                 # Shared utilities (sidebar, shortcuts)
│       ├── upload.js               # File upload + notes list
│       ├── doubt.js                # Chat-style doubt solver
│       ├── questions.js            # Question generation UI
│       ├── quiz.js                 # MCQ quiz engine
│       └── revision.js             # Revision extractor UI
│
├── uploads/                        # Uploaded files (auto-created)
│
└── sample_notes/                   # Ready-to-use test files
    ├── computer_science_notes.txt
    └── physics_notes.txt
```

---

## ⚙️ Setup & Installation

### Prerequisites
- **Python 3.8+** installed

### Step 1 — Clone / Navigate to the project folder
```bash
cd study-assistant
```

### Step 2 — Install dependencies
```bash
# Windows
python -m pip install -r requirements.txt

# macOS / Linux
pip3 install -r requirements.txt
```

**Packages installed:**
| Package | Purpose |
|---|---|
| `Flask` | Web framework |
| `flask-cors` | Cross-origin support |
| `PyPDF2` | PDF text extraction |

> **No sklearn, no NLTK, no external APIs.** TF-IDF is implemented from scratch in pure Python.

### Step 3 — Start the server
```bash
python app.py
```

You should see:
```
============================================================
 Syllabus-Based AI Study Assistant
 Running at http://127.0.0.1:5000
============================================================
```

### Step 4 — Open your browser
Go to → **http://127.0.0.1:5000**

---

## 🚀 Quick Demo (5 Minutes)

1. **Upload Notes** → Go to `/upload` → click **Browse File** → select `sample_notes/computer_science_notes.txt` → click Upload
2. **Ask a Doubt** → Go to `/doubt` → type `What is a stack?` → press Enter
3. **Quick Revision** → Go to `/revision` → click **Extract Revision Content**
4. **Generate Questions** → Go to `/questions` → click **Generate Questions**
5. **Take a Quiz** → Go to `/quiz` → click **Start Quiz**

---

## 🧠 How It Works

### TF-IDF Search Engine (Pure Python)
```
User Question
     │
     ▼
 Tokenize + Remove Stopwords
     │
     ▼
 Compute TF-IDF vector for query
     │
     ▼
 Cosine Similarity against all note chunks
     │
     ▼
 Return top-3 chunks above threshold 0.05
     │
     ▼
 Found? → Return answer  |  Not found? → "This topic is not available in uploaded notes"
```

### Text Chunking
Notes are split into **overlapping 300-word chunks** (50-word overlap) so context is preserved across chunk boundaries.

### Question Generation (Rule-Based NLP)
| Type | Strategy |
|---|---|
| **2-mark** | Extract definition sentences → "What is X?" patterns |
| **5-mark** | Find process/method sentences → "Explain / Describe X" |
| **10-mark** | Broad topic phrases from top sentences → analytical templates |

### MCQ Generation
- Blanks out a key content word from a sentence
- Pulls 3 distractors from other capitalized nouns in the notes
- Shuffles options randomly each time

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Home page |
| `GET` | `/upload` | Upload page |
| `GET` | `/doubt` | Doubt solver page |
| `GET` | `/revision` | Quick revision page |
| `GET` | `/questions` | Question generator page |
| `GET` | `/quiz` | Quiz mode page |
| `POST` | `/api/upload` | Upload a PDF or TXT file |
| `GET` | `/api/notes` | List all uploaded notes |
| `DELETE` | `/api/notes/<id>` | Delete a note by ID |
| `POST` | `/api/ask` | Ask a question (TF-IDF search) |
| `POST` | `/api/generate-questions` | Generate 2/5/10-mark questions |
| `GET` | `/api/revision` | Get key points, definitions, concepts |
| `GET` | `/api/quiz` | Get MCQ questions |

### Example: Ask a Doubt
```bash
curl -X POST http://127.0.0.1:5000/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is a linked list?"}'
```

Response:
```json
{
  "found": true,
  "answer": "A linked list is a linear data structure where elements are stored in nodes..."
}
```

If not in notes:
```json
{
  "found": false,
  "answer": "This topic is not available in uploaded notes."
}
```

---

## 🧪 Sample Test Scenarios

### Test 1 — Doubt Solver (Closed-Book Check)
| Question | Expected |
|---|---|
| "What is a stack?" | Answer from CS notes ✅ |
| "What is Newton's second law?" | Answer from Physics notes ✅ |
| "Who is Elon Musk?" | "This topic is not available in uploaded notes." ✅ |
| "What is the price of gold?" | "This topic is not available in uploaded notes." ✅ |

### Test 2 — Revision Output
After uploading CS notes, revision should show:
- Key points about arrays, stacks, queues, trees
- Definitions with "is a", "refers to" patterns
- Sentences flagged with "important", "key", "principle"

### Test 3 — Quiz
- 10 MCQs auto-generated from note content
- Correct answer highlighted in green
- Score shown with performance label at the end

---

## 🎨 Design Features
- **Dark glassmorphism** UI with animated gradient orbs
- **Responsive** — works on mobile too (hamburger menu)
- **Inter** font from Google Fonts
- Smooth hover animations and micro-transitions
- Active sidebar highlight for current page
- "Closed-Book AI 🔒" branding in sidebar footer

---

## ⚠️ Important Constraints
- ✅ System answers **ONLY** from uploaded notes
- ✅ **No internet access** used for answer generation
- ✅ **No external AI APIs** (ChatGPT, Gemini, etc.)
- ✅ TF-IDF implemented in **pure Python** (no sklearn)
- ✅ All data stored **locally** in SQLite + memory

---

## 🛠 Troubleshooting

| Issue | Fix |
|---|---|
| `python` not found | Use `python3` or full path `C:\...\Python313\python.exe` |
| PDF shows 0 chars | The PDF may be image-only (scanned). Use a text-based PDF. |
| Quiz fails to generate | Upload at least one note file first |
| Port 5000 in use | Edit `app.py` last line: `port=5001` |

---

## 📦 Dependencies Summary
```
Flask==3.0.3
flask-cors==4.0.1
PyPDF2==3.0.1
```
> Zero external AI libraries. All NLP is custom rule-based + TF-IDF.
