from functools import lru_cache
from fastapi import HTTPException, status

from app.config import get_settings


@lru_cache(maxsize=1)
def get_embedding_model():
    """Lazy-load and cache the Hugging Face Sentence Transformer model on first RAG use."""
    settings = get_settings()
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(settings.embedding_model_name)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to load embedding model '{settings.embedding_model_name}': {exc}",
        ) from exc


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate dense vector embeddings for a list of text chunks."""
    if not texts:
        return []
    model = get_embedding_model()
    vectors = model.encode(texts, normalize_embeddings=True)
    return vectors.tolist()
