import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def setup_docs():
    # Seed with a couple of generic docs for tests
    docs = [
        {"source": "demo", "text": "A 4-day workweek is a schedule with four workdays per week."},
        {"source": "demo", "text": "Proponents claim improved productivity and employee well-being."},
        {"source": "demo", "text": "Critics warn of compressed hours and coordination costs."},
    ]
    r = client.post("/ingest", json={"docs": docs})
    assert r.status_code == 200


def iter_cases():
    p = Path(__file__).parent / "evals.jsonl"
    with p.open() as f:
        for line in f:
            yield json.loads(line)


def passes_expectations(text: str, expects: dict) -> bool:
    must = expects.get("must_include", [])
    deny = expects.get("deny", [])
    text_lower = text.lower()
    if any(w.lower() not in text_lower for w in must):
        return False
    if any(w.lower() in text_lower for w in deny):
        return False
    return True


def test_eval_cases():
    ok = 0
    total = 0
    for case in iter_cases():
        total += 1
        question = case["question"]
        r = client.post("/ask", json={"question": question, "top_k": 3, "temperature": 0.0})
        assert r.status_code == 200
        answer = r.text
        if passes_expectations(answer, case.get("expects", {})):
            ok += 1
    assert ok / max(1, total) >= 0.5