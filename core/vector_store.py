"""Local vector database (ChromaDB). Stores each chunk's vector, text and page metadata on disk."""
import os

import chromadb

BATCH = 500


class VectorStore:
    def __init__(self, path: str | None = None, collection: str = "studymate"):
        self.client = chromadb.PersistentClient(path=path or os.getenv("CHROMA_DIR", "chroma_db"))
        # cosine distance: smaller = more similar; we report similarity = 1 - distance
        self.collection = self.client.get_or_create_collection(collection, metadata={"hnsw:space": "cosine"})

    def add_chunks(self, chunks: list[dict], embeddings: list[list[float]]) -> None:
        for start in range(0, len(chunks), BATCH):
            part = chunks[start:start + BATCH]
            self.collection.upsert(  # upsert: re-processing a file never creates duplicates
                ids=[c["chunk_id"] for c in part],
                embeddings=embeddings[start:start + BATCH],
                documents=[c["text"] for c in part],
                metadatas=[{"file_name": c["file_name"], "page": c["page"], "chunk_index": c["chunk_index"]} for c in part],
            )

    def delete_document(self, file_name: str) -> None:
        self.collection.delete(where={"file_name": file_name})

    def count(self, file_name: str | None = None) -> int:
        if file_name is None:
            return self.collection.count()
        return len(self.collection.get(where={"file_name": file_name}, include=[])["ids"])

    def get_chunks(self, file_name: str) -> list[dict]:
        data = self.collection.get(where={"file_name": file_name}, include=["documents", "metadatas"])
        rows = [{"chunk_id": i, "text": d, **m} for i, d, m in zip(data["ids"], data["documents"], data["metadatas"])]
        return sorted(rows, key=lambda r: (r["page"], r["chunk_index"]))

    def search(self, query_embedding: list[float], k: int = 4, file_name: str | None = None) -> list[dict]:
        total = self.count(file_name)
        if total == 0:
            return []
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, total),
            where={"file_name": file_name} if file_name else None,
            include=["documents", "metadatas", "distances"],
        )
        return [
            {"text": doc, "file_name": meta["file_name"], "page": meta["page"],
             "chunk_index": meta["chunk_index"], "similarity": round(1 - dist, 4)}
            for doc, meta, dist in zip(result["documents"][0], result["metadatas"][0], result["distances"][0])
        ]
