"""SQLite storage for quiz results and weak-topic analysis."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

WEAK_THRESHOLD = 0.6   # topics below 60% accuracy are "weak areas"

SCHEMA = """
CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name TEXT NOT NULL,
    taken_at TEXT NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS quiz_answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL REFERENCES quiz_attempts(id),
    question TEXT NOT NULL,
    topic TEXT NOT NULL,
    page INTEGER,
    chosen TEXT,
    correct_answer TEXT NOT NULL,
    is_correct INTEGER NOT NULL
);
"""


class ProgressDB:
    def __init__(self, path: str | None = None):
        self.path = path or os.getenv("PROGRESS_DB", "studymate.sqlite")
        with self._connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            yield db
            db.commit()
        finally:
            db.close()

    def save_attempt(self, file_name: str, rows: list[dict]) -> int:
        """rows: [{question, topic, page, chosen, correct_answer, is_correct}]"""
        score = sum(1 for r in rows if r["is_correct"])
        with self._connect() as db:
            cursor = db.execute("INSERT INTO quiz_attempts (file_name, taken_at, score, total) VALUES (?, ?, ?, ?)",
                                (file_name, datetime.now().isoformat(timespec="seconds"), score, len(rows)))
            attempt_id = cursor.lastrowid
            db.executemany(
                "INSERT INTO quiz_answers (attempt_id, question, topic, page, chosen, correct_answer, is_correct) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(attempt_id, r["question"], r["topic"], r.get("page"), r.get("chosen"), r["correct_answer"], int(r["is_correct"]))
                 for r in rows])
        return attempt_id

    def attempts(self, file_name: str | None = None) -> list[dict]:
        sql, args = "SELECT * FROM quiz_attempts", ()
        if file_name:
            sql, args = sql + " WHERE file_name = ?", (file_name,)
        with self._connect() as db:
            rows = db.execute(sql + " ORDER BY id DESC", args).fetchall()
        return [{**dict(r), "percent": round(100 * r["score"] / r["total"])} for r in rows]

    def topic_stats(self, file_name: str | None = None) -> list[dict]:
        """Per-topic totals across all attempts, weakest first."""
        sql = ("SELECT a.topic AS topic, COUNT(*) AS questions, SUM(a.is_correct) AS correct "
               "FROM quiz_answers a JOIN quiz_attempts t ON t.id = a.attempt_id")
        args = ()
        if file_name:
            sql, args = sql + " WHERE t.file_name = ?", (file_name,)
        with self._connect() as db:
            rows = db.execute(sql + " GROUP BY a.topic", args).fetchall()
        stats = [{"topic": r["topic"], "questions": r["questions"], "correct": r["correct"],
                  "accuracy": r["correct"] / r["questions"]} for r in rows]
        return sorted(stats, key=lambda s: (s["accuracy"], s["topic"]))

    def weak_topics(self, file_name: str | None = None) -> list[dict]:
        return [s for s in self.topic_stats(file_name) if s["accuracy"] < WEAK_THRESHOLD]
