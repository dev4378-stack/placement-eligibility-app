from typing import List, Optional
from pydantic import BaseModel, Field


class IngestDoc(BaseModel):
    source: str = Field(default="user")
    text: str


class IngestRequest(BaseModel):
    docs: List[IngestDoc]


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


class SearchItem(BaseModel):
    document_id: int
    chunk_index: int
    score: float
    source: str
    content: str


class SearchResponse(BaseModel):
    items: List[SearchItem]


class AskRequest(BaseModel):
    question: str
    top_k: int = 5
    temperature: float = 0.3


class AskResponse(BaseModel):
    answer: str
    citations: List[SearchItem]