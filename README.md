# 🎓 AI Adaptive Personal Tutor

> **Assess → Detect → Teach → Guide → Practice → Retest → Measure → Adapt → Repeat**

An intelligent, adaptive learning system that acts as a **personal AI tutor** — identifying student weaknesses, generating personalized remedial content, guiding through doubts with hints (not direct answers), and measuring improvement through reassessment.

---

## 🎯 What Makes This Different From ChatGPT/Gemini?

| Regular AI Chatbot | AI Adaptive Tutor |
|---|---|
| Student asks question → Gets answer | Student assessed → Weakness identified |
| Stateless conversations | Persistent student learning profile |
| No concept of student knowledge | Topic-wise performance tracking |
| Same response to everyone | Personalized to each student's gaps |
| No follow-up or reassessment | Re-test → Before/After comparison |
| No study material integration | RAG from uploaded PDF notes |
| Gives answers immediately | Guided hints — builds reasoning |

**Core Philosophy:** Gemini is the language engine. Our application provides the educational intelligence around it.

---

## ✨ Features

### 🔐 Authentication
- Secure registration with bcrypt-hashed passwords (Werkzeug PBKDF2)
- Login / Logout
- Profile management
- Language preference (English, Hindi, Kannada)

### 📝 Diagnostic Quiz
- Balanced questions across topics and difficulties
- MCQ format with A/B/C/D options
- Topic-mapped question bank (48 original ML questions)
- Real-time scoring and topic breakdown

### 🔍 Weakness Detection (ML-Ready)
- Transparent rule-based baseline:
  - ≥75% → **Strong**
  - 50-74% → **Average**
  - <50% → **Weak**
- Weighted scoring: 60% latest + 40% average (rewards improvement)
- ML-ready feature extraction (Decision Tree / Logistic Regression / Random Forest ready)
- Incorrect answer pattern analysis

### 🧠 AI Weak Concept Analysis
- Gemini analyzes specific incorrect answers
- Returns structured: `{topic, weak_concepts[], reason, severity}`
- Identifies sub-concept gaps (not just "Random Forest = 42%")

### 📚 Personalized Remedial Learning
- Complexity adapted to student level (Beginner/Intermediate/Advanced)
- RAG-augmented with student's uploaded study material
- Covers: explanation, example, key points, common mistakes, mini-practice

### 🤖 AI Doubt Solver (Signature Feature)
**Direct Mode:**
- Full explanation + example + answer

**Guided Learning Mode:**
- Hint 1 → Student attempt → AI evaluation → Hint 2 → ...
- Never reveals final answer until student has genuinely tried
- Supportive, non-shaming tone
- Persistent session state across interactions

### 📄 RAG (Retrieval-Augmented Generation)
- Upload PDF study material
- Extract → Clean → Chunk (500 chars with 50 char overlap)
- TF-IDF embeddings → FAISS vector index (persisted to disk)
- Semantic similarity search on student questions
- Context injected into Gemini prompts
- No full PDF sent every time

### 💪 Adaptive Practice
- Difficulty adapts to score (Easy → Medium → Hard)
- AI-generated questions targeting specific weak concepts
- Mix of database and AI questions
- Re-test mode uses new questions (not repeats)

### 🔄 Reassessment & Improvement
- Before score (diagnostic) vs After score (re-test)
- Improvement = After − Before (exact calculation from DB)
- Personalized AI feedback on improvement
- Learning progress history

### 📈 Progress Dashboard
- Radar chart of topic performance
- Bar chart: topic scores with thresholds
- Line chart: score progression over time per topic
- Before/After comparison chart
- Quiz history timeline
- AI-powered study recommendations

### 🌐 Multilingual Support
- English, Hindi, Kannada
- AI content generated in selected language

---

## 🏗️ Architecture

```
STUDENT
  ↓
STREAMLIT UI (app.py + pages/)
  ↓
PYTHON BACKEND (backend/)
  ├── auth.py           → Register/Login (Werkzeug hash)
  ├── quiz_engine.py    → Questions, evaluation, scoring
  ├── weakness_detection.py → Topic classification (rule-based + ML-ready)
  ├── performance.py    → Stats, history, improvement
  └── recommendations.py → Next topic selection

  ↓
STUDENT MODEL (SQLite via SQLAlchemy)
  ↓
  ├── ML / Analytics (weakness_detection.py)
  │   "What is the student weak at?"
  │
  ├── RAG SYSTEM (rag/)
  │   "What does the student's study material say?"
  │   PDF → Text → Chunks → Embeddings → FAISS
  │
  └── GEMINI API (ai/)
      "How to explain and teach it?"
      ├── remedial_generator.py → Personalized content
      ├── guided_tutor.py       → Progressive hints
      ├── question_generator.py → AI practice questions
      └── answer_evaluator.py   → Free-text evaluation
```

---

## 🗄️ Database Design (SQLite)

| Table | Purpose |
|---|---|
| `users` | Student accounts with hashed passwords |
| `subjects` | Learning subjects (Machine Learning etc.) |
| `topics` | Topics within each subject |
| `questions` | Question bank (bank + ai_generated) |
| `quiz_attempts` | Each quiz session (diagnostic/practice/retest) |
| `answers` | Per-question student answers |
| `topic_performance` | Running average + latest score per topic |
| `doubts` | Student questions to the AI tutor |
| `guided_attempts` | Hint/attempt history for guided sessions |
| `documents` | Uploaded PDF metadata |
| `learning_progress` | Before/after scores and improvement |

---

## 🤖 ML Approach

**Current: Transparent Rule-Based Baseline**
```python
if weighted_score >= 75: return "strong"
elif weighted_score >= 50: return "average"
else: return "weak"
# Weighted = 60% latest + 40% average
```

**ML-Ready Structure** — When sufficient data exists (100+ records), replace with:
```python
# Features available: avg_score, latest_score, attempt_count,
# error_rate, easy_accuracy, medium_accuracy, hard_accuracy
from sklearn.ensemble import RandomForestClassifier
# or DecisionTreeClassifier, LogisticRegression
```

The `weakness_detection.py` module has `extract_features()` and `ml_classify_weakness()` functions ready for this upgrade.

---

## 🔍 RAG Architecture

```
Student uploads PDF
    ↓
validate_pdf() — type, size, corruption check
    ↓
extract_text_from_pdf() — PyPDF2
    ↓
chunk_text() — 500 char chunks, 50 char overlap, sentence-aware
    ↓
generate_embeddings() — TF-IDF (sklearn), 384-dim
    ↓
VectorStore.add_documents() — FAISS IndexFlatIP (cosine similarity)
    ↓ (persisted to data/vector_store/student_N/)
Student asks question
    ↓
generate_query_embedding()
    ↓
VectorStore.search() — top-5 chunks by similarity
    ↓
Retrieved context → Gemini prompt
    ↓
AI responds using student's own study material
```

**Rules:**
- Never sends full PDF to Gemini
- Embeddings persisted — not regenerated on every query
- Minimum relevance threshold (score > 0.1)
- Context clearly labeled in prompts

---

## 🎓 Guided Learning Mode — Full Flow

```
Student: "What is overfitting?"
         ↓
Hint 1: "Think about what happens when a model perfectly memorizes training data..."
         ↓
Student attempt: "The model gets too accurate?"
         ↓
AI evaluates: is_correct=false, feedback="You're on the right track.
              Think about what happens on NEW data..."
         ↓
Hint 2: "If a student memorizes every answer in a textbook word-for-word,
          do they truly understand the concept?"
         ↓
Student attempt: "The model memorizes training examples but fails on unseen data"
         ↓
AI evaluates: is_correct=true
         ↓
✅ Correct! Full explanation + next steps
```

---

## 🚀 Installation

### Prerequisites
- Python 3.11+
- pip

### Setup

```bash
# 1. Clone or download the project
cd ai_adaptive_tutor

# 2. Create virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment
cp .env.example .env
# Edit .env and add your Gemini API key
```

### Get Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Create a free API key
3. Add to `.env`:
```
GEMINI_API_KEY=your_api_key_here
```

### Run the Application

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`

---

## 🧪 Demo Account

```
Email:    demo@student.com
Password: demo123
```

The demo account is created automatically on first run.

---

## 🔬 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test class
pytest tests/test_all.py::TestAuthentication -v
pytest tests/test_all.py::TestQuiz -v
pytest tests/test_all.py::TestWeaknessDetection -v
pytest tests/test_all.py::TestRAG -v
pytest tests/test_all.py::TestGeminiClient -v

# With coverage
pip install pytest-cov
pytest tests/ --cov=. --cov-report=html
```

---

## 🔄 Complete Demo Flow

1. **Register** → Login as demo@student.com / demo123
2. **Dashboard** → See empty state (no quizzes yet)
3. **Diagnostic Test** → Select Machine Learning, take 10-question quiz
4. **Submit** → System calculates topic-wise performance
5. **View Weaknesses** → See weak (🔴), average (🟡), strong (🟢) topics
6. **My Weaknesses** → AI analyzes incorrect answers → shows weak concepts
7. **Remedial Learning** → Select weak topic → Generate personalized content
8. **Study Materials** → Upload a Machine Learning PDF
9. **Ask AI** → Select Guided Mode → "Why does Random Forest use multiple decision trees?"
10. **Get Hint 1** → Think about it, submit attempt
11. **Get Hint 2** → Stronger guidance until correct or final explanation
12. **Practice** → Take targeted practice questions for weak concept
13. **Re-Test** → New questions, same topic, measure improvement
14. **Progress** → See before=42% → after=81% (+39 pts)
15. **Dashboard** → Status updates, next recommendation shown

---

## 🛠️ Troubleshooting

| Problem | Solution |
|---|---|
| `GEMINI_API_KEY` not set | Add key to `.env` file, restart app |
| `faiss` import error | `pip install faiss-cpu` |
| `PyPDF2` import error | `pip install PyPDF2` |
| Database errors | Delete `data/tutor.db`, restart (re-seeds automatically) |
| PDF not processing | Check file is not image-based (needs extractable text) |
| Rate limit error | Wait 1-2 minutes, app retries automatically |
| Port 8501 in use | `streamlit run app.py --server.port 8502` |

---

## ⚡ API Rate Limit Handling

- Automatic retry with exponential backoff (2 retries, 3s / 6s wait)
- All computations (scoring, charts, weakness detection) work without API
- Clear error messages instead of crashes
- "AI features temporarily unavailable" fallback
- No duplicate API calls (session state caching)

---

## 🔒 Security

- Passwords hashed with Werkzeug PBKDF2 (not stored in plaintext)
- API key stored in `.env` (excluded from git via `.gitignore`)
- Input validation on all forms
- File type and size validation for PDF uploads
- No raw stack traces shown to users

---

## 📦 Project Structure

```
ai_adaptive_tutor/
├── app.py                    # Main Streamlit app + auth + navigation
│
├── pages/
│   ├── dashboard.py          # Student dashboard with metrics + charts
│   ├── diagnostic_test.py    # Quiz setup, taking, results
│   ├── weaknesses.py         # Weakness display with AI concept analysis
│   ├── remedial_learning.py  # AI-generated personalized content
│   ├── ask_ai.py             # Direct + Guided mode doubt solver
│   ├── practice.py           # Targeted practice + re-test + improvement
│   ├── progress.py           # Charts: radar, improvement, history
│   ├── study_materials.py    # PDF upload + RAG management
│   ├── profile.py            # Profile + password management
│   └── settings.py           # API status + feature checklist
│
├── backend/
│   ├── database.py           # SQLAlchemy setup
│   ├── models.py             # ORM models (11 tables)
│   ├── auth.py               # Register, login, profile, password
│   ├── quiz_engine.py        # Questions, evaluation, topic scoring
│   ├── weakness_detection.py # Rule-based + ML-ready classifier
│   ├── performance.py        # Stats, history, improvement tracking
│   └── recommendations.py   # Next topic recommendation engine
│
├── ai/
│   ├── gemini_client.py      # API client with retry + JSON parsing
│   ├── prompts.py            # All prompt templates
│   ├── remedial_generator.py # Personalized learning content
│   ├── guided_tutor.py       # GuidedSession + hint progression
│   ├── question_generator.py # AI question generation + validation
│   └── answer_evaluator.py   # Free-text evaluation + feedback
│
├── rag/
│   ├── pdf_processor.py      # PDF extraction + validation
│   ├── chunker.py            # Sentence-aware text chunking
│   ├── embeddings.py         # TF-IDF embeddings (384-dim)
│   ├── vector_store.py       # FAISS IndexFlatIP + persistence
│   └── retriever.py          # Orchestration: upload → process → query
│
├── utils/
│   ├── validation.py         # Input validation
│   └── helpers.py            # UI helpers, status formatting
│
├── tests/
│   └── test_all.py           # pytest tests (40+ test cases)
│
├── data/                     # Created automatically
│   ├── tutor.db              # SQLite database
│   ├── vector_store/         # FAISS indexes per student
│   └── uploads/              # Uploaded PDFs
│
├── seed_data.py              # DB seeding: 10 topics, 48 questions, demo user
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🚧 Known Limitations

1. **Embedding quality**: TF-IDF is keyword-based, not semantic. Sentence Transformers would give better RAG results but require more resources.
2. **ML classifier**: Currently rule-based. Needs 100+ student records to train meaningfully.
3. **Image PDFs**: Can't extract text from scanned/image PDFs (needs OCR like Tesseract).
4. **Single subject**: Demo has Machine Learning only. More subjects can be added easily.
5. **Concurrent users**: SQLite has write-lock limitations. For production, use PostgreSQL.

---

## 🔮 Future Improvements

- [ ] More subjects (Data Science, Web Development, Mathematics)
- [ ] Sentence Transformers for better semantic RAG
- [ ] Trained ML model for weakness classification when data grows
- [ ] Spaced repetition algorithm for review scheduling
- [ ] Learning streak and gamification
- [ ] Export progress report as PDF
- [ ] Voice input for AI doubt solver
- [ ] PostgreSQL for multi-user production deployment
- [ ] OAuth login (Google)
- [ ] Mobile-responsive PWA

---

## 📝 License

MIT License — Built for educational purposes and portfolio demonstration.

---

*"The goal of education is not to fill a bucket but to light a fire."* — W.B. Yeats
