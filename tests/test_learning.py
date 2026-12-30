import pytest

from core.learning import generate_quiz, summarize
from core.llm import parse_json
from tests.helpers import ScriptedLLM

CHUNKS = [{"page": p, "text": f"Notes text for page {p}. " * 5, "file_name": "a.pdf", "chunk_index": 0} for p in range(1, 5)]

SUMMARY = {"topics": [{"topic": "Basics", "points": ["Point one", "Point two"], "pages": "1-2"}], "revision_points": ["Remember this"]}


def good(i, **over):
    q = {"question": f"Question {i}?", "options": ["A", "B", "C", "D"], "answer_index": 1,
         "explanation": "Because.", "topic": "networks basics", "page": 2}
    return {**q, **over}


def test_parse_json_handles_fences_and_extra_words():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('Sure! Here it is: {"a": 1} Hope it helps') == {"a": 1}
    with pytest.raises(ValueError):
        parse_json("no json here")


def test_summary_single_call():
    llm = ScriptedLLM(SUMMARY)
    result = summarize(CHUNKS, llm)
    assert result["topics"][0]["topic"] == "Basics" and result["revision_points"] == ["Remember this"]
    assert len(llm.prompts) == 1 and "[Page 3]" in llm.prompts[0]


def test_summary_long_document_uses_map_then_merge():
    big = [{"page": p, "text": "x" * 9000, "file_name": "a.pdf", "chunk_index": 0} for p in range(1, 4)]
    llm = ScriptedLLM(SUMMARY, SUMMARY, SUMMARY, SUMMARY)       # 3 parts + 1 merge
    summarize(big, llm)
    assert len(llm.prompts) == 4 and "[TASK:SUMMARY_MERGE]" in llm.prompts[-1]


def test_summary_rejects_empty_result():
    with pytest.raises(ValueError):
        summarize(CHUNKS, ScriptedLLM({"topics": [], "revision_points": []}))


def test_quiz_keeps_valid_questions_and_tracks_correct_answer():
    llm = ScriptedLLM({"questions": [good(1), good(2, options=["A", "A", "C", "D"]), good(3, answer_index=7), good(4, page=42)]})
    quiz = generate_quiz(CHUNKS, llm, n=5)
    assert len(quiz) == 2                                         # duplicates and bad index dropped
    for q in quiz:
        assert q["options"][q["answer_index"]] == "B"             # shuffle kept the right answer
        assert q["topic"] == "Networks Basics"
    assert quiz[1]["page"] is None                                # page not in the notes is not trusted


def test_quiz_with_no_valid_questions_raises():
    with pytest.raises(ValueError):
        generate_quiz(CHUNKS, ScriptedLLM({"questions": [{"question": "x"}]}))
