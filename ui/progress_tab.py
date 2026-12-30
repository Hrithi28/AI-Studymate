"""Progress dashboard: quiz scores, topics covered and weak areas, read from SQLite."""
import pandas as pd
import streamlit as st

from core.progress_db import WEAK_THRESHOLD
from ui.services import get_progress_db


def render_progress_tab():
    db = get_progress_db()
    doc = st.session_state.doc_name
    scope = "All documents"
    if doc:
        scope = st.radio("Show progress for", ["This document", "All documents"], horizontal=True)
    file_name = doc if scope == "This document" else None

    attempts = db.attempts(file_name)
    if not attempts:
        st.info("No quiz results yet. Take a quiz in the **Quiz** tab and your scores and weak topics will appear here.")
        return

    topics = db.topic_stats(file_name)
    weak = [t for t in topics if t["accuracy"] < WEAK_THRESHOLD]
    overall = sum(a["score"] for a in attempts) / sum(a["total"] for a in attempts)

    metrics = [("Quizzes taken", len(attempts)), ("Topics covered", len(topics)),
               ("Overall accuracy", f"{overall:.0%}"), ("Weak areas", len(weak))]
    for col, (label, value) in zip(st.columns(4), metrics):
        with col.container(border=True):
            st.metric(label, value)

    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            st.markdown("#### 📈 Accuracy by topic")
            st.bar_chart(pd.DataFrame(topics).set_index("topic")["accuracy"], color="#2A7F8E")
    with right:
        with st.container(border=True):
            st.markdown("#### ⚠️ Weak areas")
            if not weak:
                st.success("No weak topics. Keep it up!")
            for t in weak:
                st.markdown(f"**{t['topic']}** · :red[{t['accuracy']:.0%}] ({t['correct']}/{t['questions']} correct)")
                st.progress(float(t["accuracy"]))
            if weak:
                st.caption(f"Topics below {WEAK_THRESHOLD:.0%} accuracy. Take another quiz to practise them.")

    with st.container(border=True):
        st.markdown("#### 🗒️ Quiz history")
        table = pd.DataFrame([{"Date": a["taken_at"].replace("T", " "), "Document": a["file_name"],
                               "Score": f"{a['score']} / {a['total']}", "Percent": f"{a['percent']}%"} for a in attempts])
        st.dataframe(table, hide_index=True, width="stretch")
