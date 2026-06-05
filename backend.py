import json
import re
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Document QA Service")

DATASET_PATH = Path(__file__).parent / "dataset.json"

with open(DATASET_PATH, "r") as f:
    DOCUMENTS = json.load(f)


class QuestionRequest(BaseModel):
    question: str


def tokenize(text: str) -> set:
    return set(re.findall(r"\b[a-zA-Z0-9]+\b", text.lower()))


def keyword_overlap_score(question_tokens: set, doc_tokens: set) -> float:
    if not question_tokens:
        return 0.0
    intersection = question_tokens & doc_tokens
    print(intersection)
    return len(intersection) / len(question_tokens)


def extract_snippet(content: str, question_tokens: set, snippet_len: int = 150) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", content)
    best_sentence = ""
    best_score = -1
    for sentence in sentences:
        score = len(question_tokens & tokenize(sentence))
        if score > best_score:
            best_score = score
            best_sentence = sentence
    if len(best_sentence) > snippet_len:
        return best_sentence[:snippet_len].rstrip() + "..."
    return best_sentence


def retrieve(question: str):
    question_tokens = tokenize(question)
    print(question_tokens)
    scored = []
    for doc in DOCUMENTS:
        doc_tokens = tokenize(doc["title"] + " " + doc["content"])
        score = keyword_overlap_score(question_tokens, doc_tokens)
        scored.append((score, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


@app.post("/answer")
def answer(request: QuestionRequest):
    question = request.question.strip()
    scored_docs = retrieve(question)
    question_tokens = tokenize(question)

    top_score, top_doc = scored_docs[0]
    for score, doc in scored_docs:
        print(score)
        print(doc['id'], doc['title'])


    THRESHOLD = 0.2

    if top_score >= THRESHOLD:
        citations = []
        for score, doc in scored_docs:
            if score >= THRESHOLD:
                citations.append({
                    "doc_id": doc["id"],
                    "title": doc["title"],
                    "snippet": extract_snippet(doc["content"], question_tokens)
                })

        answer_text = top_doc["content"]

        return {
            "answer": answer_text,
            "citations": citations,
            "confidence": round(top_score, 4),
            "fallback": False
        }
    else:
        return {
            "answer": "I could not find enough evidence in the provided documents",
            "fallback": True
        }
