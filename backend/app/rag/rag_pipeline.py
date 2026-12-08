from pathlib import Path

from app.rag import document_loader, embedding_service, vector_store
from app.services import groq_service


def index_document(project_id: int, document_id: int, file_path: Path) -> int:
    """Extract text, split into chunks, embed, and store in ChromaDB."""
    text = document_loader.extract_text_from_file(file_path)
    chunks = document_loader.split_text_into_chunks(text)
    embeddings = embedding_service.embed_texts(chunks)
    vector_store.add_document_chunks(
        project_id=project_id,
        document_id=document_id,
        filename=file_path.name,
        chunks=chunks,
        embeddings=embeddings,
    )
    return len(chunks)


def retrieve_project_context(project_id: int, query: str, top_k: int = 4) -> list[dict]:
    """Embed query and retrieve top-k matching chunks for the specified project."""
    query_vectors = embedding_service.embed_texts([query])
    if not query_vectors:
        return []
    return vector_store.query_project_chunks(
        project_id=project_id,
        query_embedding=query_vectors[0],
        top_k=top_k,
    )


def query_rag_with_llm(
    project_id: int,
    query: str,
    top_k: int = 4,
    language: str = "en",
) -> tuple[str, list[dict]]:
    """Retrieve project context from ChromaDB and synthesize an answer using Groq."""
    matches = retrieve_project_context(project_id=project_id, query=query, top_k=top_k)
    if not matches:
        return (
            "No branding documents were found for this project yet. "
            "Upload a PDF, TXT, or DOCX brand guideline first.",
            [],
        )

    context_blocks = [
        f"[Source: {m['filename']} | Document #{m['document_id']}]\n{m['text']}"
        for m in matches
    ]
    rag_context = "\n\n".join(context_blocks)

    answer = groq_service.generate_chat_completion(
        message=query,
        conversation_history=[],
        rag_context=rag_context,
        language=language,
    )
    return answer, matches


def remove_document_vectors(document_id: int) -> None:
    """Delete vectors for a removed document."""
    vector_store.delete_document_chunks(document_id)
