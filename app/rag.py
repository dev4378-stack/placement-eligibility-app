import json
import math
from typing import Iterable, List, Tuple

import numpy as np
from sqlalchemy.orm import Session

from .llm import embed_texts
from .models import Document, Embedding


def split_text(text: str, target_chars: int = 1200, overlap: int = 200) -> List[str]:
    """
    Naively split text into overlapping character chunks. Simple and reliable for demos.
    """
    clean = " ".join(text.split())
    if len(clean) <= target_chars:
        return [clean]
    chunks: List[str] = []
    start = 0
    while start < len(clean):
        end = start + target_chars
        chunk = clean[start:end]
        chunks.append(chunk)
        if end >= len(clean):
            break
        start = max(0, end - overlap)
    return chunks


def _l2_norm(vec: List[float]) -> float:
    arr = np.asarray(vec, dtype=np.float32)
    return float(np.linalg.norm(arr) + 1e-9)


def ingest_documents(session: Session, docs: Iterable[Tuple[str, str]]) -> int:
    """
    Ingests documents. Each item is (source, text). Splits into chunks, embeds, stores rows.
    Returns the number of chunks embedded.
    """
    total_chunks = 0
    for source, text in docs:
        document = Document(source=source or "user", text=text)
        session.add(document)
        session.flush()

        chunks = split_text(text)
        vectors = embed_texts(chunks)
        for idx, (chunk, vec) in enumerate(zip(chunks, vectors)):
            norm = _l2_norm(vec)
            e = Embedding(
                document_id=document.id,
                chunk_index=idx,
                content=chunk,
                vector_json=json.dumps(vec),
                vector_norm=norm,
            )
            session.add(e)
            total_chunks += 1
    return total_chunks


def search_top_k(session: Session, query: str, top_k: int = 5) -> List[Tuple[Embedding, float]]:
    """
    Returns top_k (Embedding, score) by cosine similarity.
    """
    if top_k <= 0:
        return []

    query_vec = embed_texts([query])[0]
    q = np.asarray(query_vec, dtype=np.float32)
    q_norm = float(np.linalg.norm(q) + 1e-9)

    # Load all embeddings (demo scale). For production, use pgvector.
    rows: List[Embedding] = session.query(Embedding).all()
    if not rows:
        return []

    sims: List[Tuple[Embedding, float]] = []
    for row in rows:
        v = np.asarray(json.loads(row.vector_json), dtype=np.float32)
        denom = (q_norm * row.vector_norm)
        score = float(np.dot(q, v) / denom)
        sims.append((row, score))

    sims.sort(key=lambda x: x[1], reverse=True)
    return sims[:top_k]