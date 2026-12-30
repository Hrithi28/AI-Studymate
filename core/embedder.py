"""Turn text into vectors (embeddings).

Default: a free local model from HuggingFace (sentence-transformers). No API key needed.
The first run downloads the model (about 90 MB) and then works offline.

Set STUDYMATE_EMBEDDER=fake to use a tiny offline stand-in for tests and quick demos.
"""
import math
import os
import re
import zlib

DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str | None = None):
        from sentence_transformers import SentenceTransformer  # imported here: heavy library
        self.name = model_name or os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL)
        self.model = SentenceTransformer(self.name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return vectors.tolist()


class HashEmbedder:
    """Offline stand-in: hashes words into a 256-number vector. Similar words give similar vectors.
    NOT a real language model; used only for tests and demos without internet."""
    name = "fake-hash-embedder"
    dim = 256

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for text in texts:
            vec = [0.0] * self.dim
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                vec[zlib.crc32(word.encode()) % self.dim] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


def get_embedder():
    if os.getenv("STUDYMATE_EMBEDDER", "").lower() == "fake":
        return HashEmbedder()
    return SentenceTransformerEmbedder()
