from core.embedder import HashEmbedder
from core.indexer import index_document
from core.rag import NOT_FOUND_MESSAGE, answer_question
from core.vector_store import VectorStore
from tests.helpers import ScriptedLLM

PAGES = [
    {"file_name": "Net.pdf", "page": 1, "text": "A LAN connects computers within a limited geographical area such as a campus."},
    {"file_name": "Net.pdf", "page": 2, "text": "A router forwards data packets between different networks."},
    {"file_name": "Net.pdf", "page": 3, "text": "A subnet mask separates the network part of an IP address from the host part."},
]


def setup(tmp_path):
    store, embedder = VectorStore(path=str(tmp_path)), HashEmbedder()
    index_document(PAGES, embedder, store)
    return store, embedder


def ask(tmp_path, question, llm):
    store, embedder = setup(tmp_path)
    return answer_question(question, embedder, store, llm, "Net.pdf", min_similarity=0.2)


def test_answer_with_source_page(tmp_path):
    llm = ScriptedLLM({"found": True, "answer": "A router forwards packets.", "pages": [2]})
    result = ask(tmp_path, "What does a router do with packets?", llm)
    assert result["found"] and result["answer"] == "A router forwards packets."
    assert [s["page"] for s in result["sources"]] == [2]
    assert "[Page 2]" in llm.prompts[0]          # the retrieved chunk was given to the LLM


def test_model_says_not_found(tmp_path):
    result = ask(tmp_path, "What does a router do?", ScriptedLLM({"found": False, "answer": "", "pages": []}))
    assert result == {"found": False, "answer": NOT_FOUND_MESSAGE, "sources": []}
    assert NOT_FOUND_MESSAGE == "Sorry, this is not in the uploaded notes."


def test_irrelevant_question_never_reaches_llm(tmp_path):
    llm = ScriptedLLM()                          # no replies: any call would raise IndexError
    result = ask(tmp_path, "Who won football cup yesterday?", llm)
    assert result["found"] is False and llm.prompts == []


def test_invented_page_number_is_ignored(tmp_path):
    llm = ScriptedLLM({"found": True, "answer": "Routers forward packets.", "pages": [99]})
    result = ask(tmp_path, "What does a router do with packets?", llm)
    assert [s["page"] for s in result["sources"]] == [2]  # falls back to the retrieved chunk


def test_plain_text_reply_is_still_handled(tmp_path):
    result = ask(tmp_path, "What does a router do with packets?", ScriptedLLM("Routers forward packets."))
    assert result["found"] and result["sources"][0]["page"] == 2


def test_not_found_token_in_plain_text(tmp_path):
    assert ask(tmp_path, "What does a router do?", ScriptedLLM("NOT_FOUND"))["found"] is False
