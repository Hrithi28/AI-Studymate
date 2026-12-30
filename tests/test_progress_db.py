from core.progress_db import ProgressDB


def row(topic, ok, q="Q?"):
    return {"question": q, "topic": topic, "page": 1, "chosen": "A", "correct_answer": "A" if ok else "B", "is_correct": ok}


def test_save_and_read_attempts(tmp_path):
    db = ProgressDB(str(tmp_path / "p.sqlite"))
    db.save_attempt("A.pdf", [row("Lan", True), row("Lan", False), row("Router", True), row("Router", True)])
    db.save_attempt("B.pdf", [row("Subnet", False)])
    assert [(a["file_name"], a["score"], a["total"]) for a in db.attempts()] == [("B.pdf", 0, 1), ("A.pdf", 3, 4)]
    assert db.attempts("A.pdf")[0]["percent"] == 75


def test_topic_stats_and_weak_topics(tmp_path):
    db = ProgressDB(str(tmp_path / "p.sqlite"))
    db.save_attempt("A.pdf", [row("Lan", True), row("Lan", False), row("Router", True), row("Subnet", False)])
    db.save_attempt("A.pdf", [row("Lan", False), row("Router", True)])
    stats = {s["topic"]: s for s in db.topic_stats("A.pdf")}
    assert stats["Lan"]["questions"] == 3 and stats["Lan"]["correct"] == 1
    assert [w["topic"] for w in db.weak_topics("A.pdf")] == ["Subnet", "Lan"]   # weakest first, Router (100%) is fine


def test_data_persists_between_connections(tmp_path):
    path = str(tmp_path / "p.sqlite")
    ProgressDB(path).save_attempt("A.pdf", [row("Lan", True)])
    assert len(ProgressDB(path).attempts()) == 1
