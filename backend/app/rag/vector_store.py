from functools import lru_cache
from pathlib import Path

from app.config import get_settings

COLLECTION_NAME = "brandcraft_guidelines"


@lru_cache(maxsize=1)
def get_chroma_collection():
    """Return persistent ChromaDB collection for BrandCraft brand guidelines."""
    import chromadb

    settings = get_settings()
    chroma_dir = Path(settings.chroma_db_dir)
    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))
    return client.get_or_create_collection(name=COLLECTION_NAME)


def add_document_chunks(
    project_id: int,
    document_id: int,
    filename: str,
    chunks: list[str],
    embeddings: list[list[float]],
) -> None:
    """Store document chunks and embeddings in ChromaDB tagged with project_id."""
    if not chunks:
        return
    collection = get_chroma_collection()
    ids = [f"doc_{document_id}_chunk_{idx}" for idx in range(len(chunks))]
    metadatas = [
        {
            "project_id": int(project_id),
            "document_id": int(document_id),
            "filename": filename,
            "chunk_index": idx,
        }
        for idx in range(len(chunks))
    ]
    collection.add(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas)


def query_project_chunks(
    project_id: int,
    query_embedding: list[float],
    top_k: int = 4,
) -> list[dict]:
    """Retrieve the most relevant chunks strictly filtered by project_id."""
    collection = get_chroma_collection()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"project_id": int(project_id)},
    )

    documents = (results.get("documents") or [[]])[0]
    metadatas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    matches: list[dict] = []
    for idx, doc_text in enumerate(documents):
        meta = metadatas[idx] if idx < len(metadatas) else {}
        dist = distances[idx] if idx < len(distances) else None
        matches.append(
            {
                "text": doc_text,
                "filename": meta.get("filename", "unknown"),
                "document_id": int(meta.get("document_id", 0)),
                "distance": float(dist) if dist is not None else None,
            }
        )
    return matches


def delete_document_chunks(document_id: int) -> None:
    """Remove all ChromaDB vectors associated with a given document ID."""
    collection = get_chroma_collection()
    collection.delete(where={"document_id": int(document_id)})
