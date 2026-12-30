from core.embedder import HashEmbedder
from core.indexer import index_document
from core.vector_store import VectorStore

PAGES = [
    {"file_name": "Net.pdf", "page": 1, "text": "A LAN connects computers within a limited geographical area such as a campus."},
    {"file_name": "Net.pdf", "page": 2, "text": "A router forwards data packets between different networks."},
    {"file_name": "Net.pdf", "page": 3, "text": "A subnet mask separates the network part of an IP address from the host part."},
]


def build(tmp_path):
    store, embedder = VectorStore(path=str(tmp_path)), HashEmbedder()
    stats = index_document(PAGES, embedder, store)
    return store, embedder, stats


def test_index_and_search_returns_correct_page(tmp_path):
    store, embedder, stats = build(tmp_path)
    assert stats["chunks"] == 3
    hit = store.search(embedder.embed(["Which device forwards packets between networks?"])[0], k=1)[0]
    assert hit["page"] == 2 and hit["file_name"] == "Net.pdf"


def test_reprocessing_does_not_duplicate(tmp_path):
    store, embedder, _ = build(tmp_path)
    index_document(PAGES, embedder, store)
    assert store.count("Net.pdf") == 3


def test_delete_document(tmp_path):
    store, _, _ = build(tmp_path)
    store.delete_document("Net.pdf")
    assert store.count() == 0


def test_data_survives_restart(tmp_path):
    build(tmp_path)
    assert VectorStore(path=str(tmp_path)).count("Net.pdf") == 3  # saved on disk
