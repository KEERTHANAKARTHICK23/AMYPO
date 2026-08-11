# AMYPO PS6 - Lightweight Model for Assignment & Assessment Evaluation

HackWithAMYPO National Hackathon 2026 - Problem Statement 6 of 8, Assessment
Intelligence track. Stage 2 MVP: a working rubric-based scoring engine with
duplicate detection, feedback generation, and the required `/evaluate` API,
built without any paid third-party APIs and running well under the 8GB RAM
constraint.

## What's here

| Requirement | Where |
|---|---|
| Rubric-based scoring engine | `app/scoring.py` |
| Short-answer/descriptive evaluation model | `app/embeddings.py` (MiniLM) |
| Copy / near-duplicate detection module | `app/duplicate_detection.py` |
| Feedback generation module | `app/feedback.py` |
| Instructor review & override dashboard | `app/main.py` + `dashboard/` (see below) |
| `POST /api/v1/evaluate`, `GET /api/v1/health` | `app/main.py` |
| Sample rubrics (CS subject) | `data/rubrics/*.json` |
| Sample answers of varying quality | `data/sample_answers.json` |
| Scoring-agreement evaluation harness | `evaluate_harness.py` |
| Architecture diagram | `docs/architecture.png` |
| Model / technique card | `docs/MODEL_CARD.md` |
| Unit tests | `tests/test_scoring.py` |

## Quickstart

### Option A: Docker (one command)
```bash
docker compose up --build
```
Service is up at `http://localhost:8000`. First build downloads the ~80MB
MiniLM weights into the image so it also runs offline after that.

### Option B: Local Python
```bash
python -m venv venv && source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Try it

```bash
curl http://localhost:8000/api/v1/health

curl -X POST http://localhost:8000/api/v1/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "submission_id": "sub_001",
    "question_id": "q_hash_table_001",
    "rubric_id": "cs_hash_table_v1",
    "answer_text": "A hash table uses a hash function to convert a key into an array index. Collisions are handled with chaining or open addressing. Average lookup is O(1), worst case O(n)."
  }'
```

Interactive docs (Swagger UI, auto-generated from the same schema as
`openapi.yaml`) are at `http://localhost:8000/docs`.

## Run the tests
```bash
python -m pytest tests/ -v
# or, no pytest needed:
python tests/test_scoring.py
```

## Run the evaluation harness (scoring accuracy vs human graders)
```bash
python evaluate_harness.py --benchmark data/benchmark_human_scores.json
```
Reports mean absolute error and Pearson correlation against human scores -
this is what AMYPO's 45%-weighted "Scoring Accuracy" criterion measures.
Swap in AMYPO's own benchmark set (same JSON shape) once provided.

## How scoring works (short version)
Each rubric criterion has a short reference phrase describing what a
correct answer should say. We embed the student's answer and every
criterion's reference phrase with the same sentence-embedding model
(MiniLM), then score each criterion by cosine similarity - scaled so
partial credit is possible, not just hit/miss. This is what makes scoring
deterministic and consistent across similar answers, and it's what lets
feedback name exactly which rubric points were hit or missed (see
`docs/MODEL_CARD.md` for the full writeup).

## Instructor dashboard
The MVP dashboard is intentionally minimal for Stage 2 - a static HTML page
(`dashboard/index.html`) that calls `/api/v1/evaluate` and lets an
instructor see the score breakdown and manually override the final score
before it's saved. Open it directly in a browser once the API is running,
or swap in Streamlit/React for Stage 3 if a richer UI is needed.

## Stage 3 plan (not yet implemented here)
- Multi-modal ingestion: OCR (Tesseract/PaddleOCR) for handwritten/scanned
  answers, Whisper (tiny/base) for audio/video, PyMuPDF for PDFs - all
  feeding into the same `answer_text` the scoring engine already consumes.
- Persistent storage (SQLite + a vector index like FAISS) for rubrics,
  submissions, and duplicate-detection embeddings, replacing the in-memory
  stores used in this MVP.
- Optional small local LLM (quantized 1-3B via llama.cpp) to rewrite the
  templated feedback into more natural prose, fed the same structured
  per-criterion data so feedback can't drift from the actual score.
- Threshold calibration (`MATCH_THRESHOLD`, `MIN_SIM`,
  `DUPLICATE_THRESHOLD`) against AMYPO's full benchmark set.

## Constraints satisfied
- **No paid third-party APIs**: MiniLM and TF-IDF fallback both run fully
  locally; no calls to OpenAI/Anthropic/etc. for the core scoring path.
- **≤8GB RAM**: MiniLM is ~80MB on disk; the whole service typically runs
  under 1GB RSS.
- **Rubric-based scoring + partial credit**: see `app/scoring.py`.
- **Copy/near-duplicate detection**: see `app/duplicate_detection.py`.
- **Consistent scoring across similar answers**: deterministic embeddings
  mean the same answer always gets the same score.
