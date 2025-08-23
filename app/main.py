import json
import os
from typing import AsyncGenerator, List

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .db import Base, engine, get_session
from .llm import get_model_name, stream_chat
from .models import Document, Embedding
from .rag import ingest_documents, search_top_k
from .schemas import AskRequest, AskResponse, IngestRequest, SearchRequest, SearchResponse, SearchItem
from .telemetry import TimingMiddleware

app = FastAPI(title="AI RAG App")
app.add_middleware(TimingMiddleware)

# Create tables on startup (simple demo)
Base.metadata.create_all(bind=engine)

# Serve static frontend from /web
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web")
if os.path.isdir(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")


# Dependency to get a DB session per request
async def get_db() -> Session:
    with get_session() as session:
        yield session


@app.post("/ingest")
def ingest(req: IngestRequest, db: Session = Depends(get_db)) -> JSONResponse:
    pairs = [(d.source, d.text) for d in req.docs]
    count = ingest_documents(db, pairs)
    return JSONResponse({"chunks": count})


@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest, db: Session = Depends(get_db)) -> SearchResponse:
    results = search_top_k(db, req.query, top_k=req.top_k)
    items: List[SearchItem] = []
    for emb, score in results:
        items.append(
            SearchItem(
                document_id=emb.document_id,
                chunk_index=emb.chunk_index,
                score=score,
                source=db.query(Document).get(emb.document_id).source,
                content=emb.content,
            )
        )
    return SearchResponse(items=items)


@app.post("/ask")
async def ask(req: AskRequest, db: Session = Depends(get_db)):
    results = search_top_k(db, req.question, top_k=req.top_k)
    citations: List[SearchItem] = []
    context_blocks: List[str] = []
    for emb, score in results:
        source = db.query(Document).get(emb.document_id).source
        context_blocks.append(f"Source: {source}\nChunk {emb.chunk_index}: {emb.content}")
        citations.append(
            SearchItem(
                document_id=emb.document_id,
                chunk_index=emb.chunk_index,
                score=score,
                source=source,
                content=emb.content,
            )
        )

    system = "You are a helpful assistant. Use the provided context. If unsure, say you don't know."
    user = (
        "Question: "
        + req.question
        + "\n\nContext:\n"
        + ("\n\n".join(context_blocks) if context_blocks else "(no context)")
        + "\n\nAnswer with citations like [Source]."
    )

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]

    async def gen() -> AsyncGenerator[bytes, None]:
        for chunk in stream_chat(messages, model=get_model_name(), temperature=req.temperature):
            yield chunk.encode("utf-8")

    return StreamingResponse(gen(), media_type="text/plain")