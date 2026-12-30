import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

from core.embedder import HashEmbedder
from core.indexer import index_document
from core.progress_db import ProgressDB
from ui.services import get_store

APP = str(Path(__file__).resolve().parents[1] / "app.py")
DOC = "Computer_Networks.pdf"
PAGES = [
    {"file_name": DOC, "page": 1, "text": "A LAN connects computers within a limited area. It is common in campuses."},
    {"file_name": DOC, "page": 2, "text": "A router forwards packets between networks. It chooses the best path."},
    {"file_name": DOC, "page": 3, "text": "A subnet mask separates the network part of an IP address from the host part."},
]
NOT_FOUND = "Sorry, this is not in the uploaded notes."


def fresh(processed=True):
    at = AppTest.from_file(APP, default_timeout=30)
    if processed:
        stats = index_document(PAGES, HashEmbedder(), get_store())
        at.session_state["processed"] = True
        at.session_state["doc_name"] = DOC
        at.session_state["pages"] = PAGES
        at.session_state["index_stats"] = stats
    at.run()
    return at


def button(at, label):
    return next(b for b in at.button if label in b.label)


def test_app_loads_with_five_tabs():
    at = fresh(processed=False)
    assert not at.exception and len(at.tabs) == 5
    assert "Process document" in at.sidebar.button[0].label and at.sidebar.button[0].disabled


def test_chat_answers_from_pdf_with_source_page():
    at = fresh()
    at.chat_input[0].set_value("What does a router do with packets?").run()
    assert not at.exception
    last = at.session_state["chat_history"][-1]
    assert last["found"] and [s["page"] for s in last["sources"]] == [2]


def test_chat_not_in_pdf_shows_required_message():
    at = fresh()
    button(at, "Test: ask something").click().run()
    last = at.session_state["chat_history"][-1]
    assert last["content"] == NOT_FOUND and last["sources"] == []
    assert not at.exception


def test_summary_generates():
    at = fresh()
    button(at, "Generate summary").click().run()
    assert not at.exception
    assert at.session_state["summary"]["topics"]


def test_quiz_submit_locked_then_scores_and_saves_to_sqlite():
    before = len(ProgressDB().attempts(DOC))
    at = fresh()
    button(at, "Generate quiz").click().run()
    questions = at.session_state["quiz_questions"]
    assert questions and button(at, "Submit answers").disabled
    quiz_radios = [r for r in at.radio if r.key and r.key.startswith('quiz_q')]
    for i, radio in enumerate(quiz_radios):
        q = questions[i]
        radio.set_value(q["options"][q["answer_index"]] if i < 3 else q["options"][(q["answer_index"] + 1) % 4])
    at.run()
    button(at, "Submit answers").click().run()
    result = at.session_state["quiz_result"]
    assert (result["score"], result["total"]) == (3, 4) and result["saved"]
    assert len(ProgressDB().attempts(DOC)) == before + 1
    assert not at.exception


def test_progress_dashboard_reads_sqlite():
    ProgressDB().save_attempt(DOC, [
        {"question": "Q1", "topic": "Subnets", "page": 3, "chosen": "A", "correct_answer": "B", "is_correct": False},
        {"question": "Q2", "topic": "Subnets", "page": 3, "chosen": "B", "correct_answer": "B", "is_correct": True},
        {"question": "Q3", "topic": "Subnets", "page": 3, "chosen": "A", "correct_answer": "B", "is_correct": False}])
    at = fresh()
    labels = {m.label: m.value for m in at.metric}
    assert "Quizzes taken" in labels and "Weak areas" in labels
    assert int(labels["Weak areas"]) >= 1


def test_index_tab_search_finds_right_page():
    at = fresh()
    at.text_input[0].set_value("Which device forwards packets between networks?").run()
    assert not at.exception
    assert any("Page 2" in m.value for m in at.markdown)
