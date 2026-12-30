"""Glue for the backend pipeline: pages -> chunks -> embeddings -> ChromaDB."""
from core.chunker import chunk_pages, DEFAULT_CHUNK_SIZE, DEFAULT_OVERLAP

EMBED_BATCH = 32


def index_document(pages, embedder, store, chunk_size=DEFAULT_CHUNK_SIZE, overlap=DEFAULT_OVERLAP, progress=None) -> dict:
    """Index one document. `progress(done, total)` is called after each embedding batch."""
    file_name = pages[0]["file_name"]
    chunks = chunk_pages(pages, chunk_size, overlap)
    store.delete_document(file_name)  # start clean if this file was indexed before
    if not chunks:
        return {"file_name": file_name, "pages": len(pages), "chunks": 0, "avg_chars": 0, "model": embedder.name}

    embeddings = []
    for start in range(0, len(chunks), EMBED_BATCH):
        batch = chunks[start:start + EMBED_BATCH]
        embeddings.extend(embedder.embed([c["text"] for c in batch]))
        if progress:
            progress(min(start + EMBED_BATCH, len(chunks)), len(chunks))
    store.add_chunks(chunks, embeddings)

    return {
        "file_name": file_name,
        "pages": len(pages),
        "pages_with_text": len({c["page"] for c in chunks}),
        "chunks": len(chunks),
        "avg_chars": round(sum(len(c["text"]) for c in chunks) / len(chunks)),
        "model": embedder.name,
    }
