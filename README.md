# Document Question-Answering Service

A lightweight HTTP API + Chat UI that answers user questions strictly from a set of reference documents — no external LLM required. Retrieval is powered by a **keyword overlap algorithm**.

---

## Project Structure

```
deriv-tech-assignment/
├── backend.py       # FastAPI app — /answer endpoint + retrieval logic
├── frontend.py      # Streamlit chat UI
├── dataset.json     # Reference document store (5 documents)
├── requirements.txt # Python dependencies
└── README.md
```

---

## Getting Started

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the backend (Terminal 1)

```bash
uvicorn backend:app --host 0.0.0.0 --port 8000
```

### 3. Start the frontend (Terminal 2)

```bash
streamlit run frontend.py
```

Open `http://localhost:8501` in your browser to use the chat UI.  
The FastAPI docs are available at `http://localhost:8000/docs`.

---

## API Reference

### `POST /answer`

**Request body**
```json
{
  "question": "How do I request a refund?"
}
```

**Response — match found (confidence ≥ 0.8)**
```json
{
  "answer": "Customers can request a refund within 30 days of purchase...",
  "citations": [
    {
      "doc_id": "doc_1",
      "title": "Refund Policy",
      "snippet": "Customers can request a refund within 30 days of purchase."
    }
  ],
  "confidence": 0.857,
  "fallback": false
}
```

**Response — no match (confidence < 0.8)**
```json
{
  "answer": "I could not find enough evidence in the provided documents",
  "fallback": true
}
```

---

## Keyword Overlap Algorithm

The retrieval method measures how many words from the user's question also appear in each document. No ML model or embeddings are used.

### Step 1 — Tokenization

```python
def tokenize(text: str) -> set:
    return set(re.findall(r"\b[a-zA-Z0-9]+\b", text.lower()))
```

- Extracts all alphanumeric words using a regex
- Lowercases everything for case-insensitive matching
- Returns a **set**, so duplicate words are counted only once

**Example:**
```
"How do I request a Refund?" → {"how", "do", "i", "request", "a", "refund"}
```

### Step 2 — Keyword Overlap Score

```python
def keyword_overlap_score(question_tokens: set, doc_tokens: set) -> float:
    intersection = question_tokens & doc_tokens
    return len(intersection) / len(question_tokens)
```

The `&` operator finds words present in **both** the question and the document.

```
score = |question_tokens ∩ doc_tokens| / |question_tokens|
```

| question_tokens | doc_tokens (excerpt) | intersection | score |
|---|---|---|---|
| `{how, do, i, request, a, refund}` | `{customers, can, request, a, refund, within, ...}` | `{request, a, refund}` | 3/6 = **0.50** |
| `{request, a, refund}` | `{customers, can, request, a, refund, within, ...}` | `{request, a, refund}` | 3/3 = **1.00** |

The score is always between `0.0` (no overlap) and `1.0` (every question word matched).

### Step 3 — Snippet Extraction

For each matched document, the most relevant sentence is identified by finding the sentence with the highest number of overlapping tokens with the question:

```python
for sentence in sentences:
    score = len(question_tokens & tokenize(sentence))
```

The best-scoring sentence is returned as the `snippet` in the citation (truncated to 150 characters if needed).

### Step 4 — Ranking

All 5 documents are scored. They are sorted in descending order and the highest-scoring document is treated as the top result.

---

## Fallback Logic

The threshold is set at **0.8** (80% of question words must appear in the document).

```
confidence >= 0.8  →  Return answer + citations + confidence, fallback: false
confidence <  0.8  →  Return fallback message,                  fallback: true
```

| Scenario | Example Question | Behaviour |
|---|---|---|
| High overlap | "How do I request a refund?" (targeted, specific) | Answer + citations returned |
| Low overlap | "What is the weather today?" (no relevant keywords) | Fallback message returned |
| Partial overlap | "Tell me about plans" (vague, fewer matching tokens) | Depends on score — may fall back |

The fallback prevents the system from returning an answer when the question does not relate closely enough to any document, ensuring **responses are always grounded in the reference data**.

---

## Reference Documents (`dataset.json`)

| ID | Title |
|---|---|
| doc_1 | Refund Policy |
| doc_2 | Account Security |
| doc_3 | API Rate Limits |
| doc_4 | Data Retention |
| doc_5 | Billing Plans |
