import os
from typing import Generator, Iterable, List, Optional
from openai import OpenAI


def get_model_name() -> str:
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    return model


def get_embeddings_model_name() -> str:
    return os.environ.get("EMBEDDINGS_MODEL", "text-embedding-3-small")


def get_openai_client() -> OpenAI:
    # Uses OPENAI_API_KEY from environment
    return OpenAI()


def stream_chat(
    messages: List[dict],
    *,
    model: Optional[str] = None,
    temperature: float = 0.3,
) -> Generator[str, None, None]:
    """
    Streams assistant text chunks from OpenAI Chat Completions.
    Yields small strings suitable for StreamingResponse.
    """
    client = get_openai_client()
    model_to_use = model or get_model_name()

    stream = client.chat.completions.create(
        model=model_to_use,
        temperature=temperature,
        messages=messages,
        stream=True,
    )
    for chunk in stream:
        choice = chunk.choices[0] if chunk.choices else None
        if choice and choice.delta and choice.delta.content:
            yield choice.delta.content


def embed_texts(texts: Iterable[str], *, model: Optional[str] = None) -> List[List[float]]:
    """
    Returns embeddings for a list of texts as a list of float vectors.
    """
    client = get_openai_client()
    model_to_use = model or get_embeddings_model_name()
    texts_list = list(texts)
    if not texts_list:
        return []

    res = client.embeddings.create(model=model_to_use, input=texts_list)
    # openai v1 returns data with .embedding
    vectors = [d.embedding for d in res.data]
    return vectors