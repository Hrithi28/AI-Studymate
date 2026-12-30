"""Quiz tab: MCQs generated from the PDF, graded, and saved to SQLite."""
import streamlit as st

from core.learning import generate_quiz
from ui.errors import friendly
from ui.services import get_llm_cached, get_progress_db, get_store


def _clear_answers():
    for key in [k for k in st.session_state if k.startswith("quiz_q") and k != "quiz_questions"]:
        del st.session_state[key]


def _generate(n: int):
    _clear_answers()
    st.session_state.quiz_result = None
    st.session_state.quiz_questions = []
    try:
        with st.spinner("Writing questions from your notes..."):
            chunks = get_store().get_chunks(st.session_state.doc_name)
            st.session_state.quiz_questions = generate_quiz(chunks, get_llm_cached(), n)
    except Exception as error:
        st.error(friendly(error))


def _answered(questions) -> int:
    return sum(st.session_state.get(f"quiz_q{i}") is not None for i in range(len(questions)))


def _grade(questions):
    rows = []
    for i, q in enumerate(questions):
        chosen = st.session_state.get(f"quiz_q{i}")
        right = q["options"][q["answer_index"]]
        rows.append({"question": q["question"], "topic": q["topic"], "page": q["page"], "chosen": chosen,
                     "correct_answer": right, "is_correct": chosen == right, "explanation": q["explanation"]})
    saved = True
    try:
        get_progress_db().save_attempt(st.session_state.doc_name, rows)
    except Exception:
        saved = False
    st.session_state.quiz_result = {"score": sum(r["is_correct"] for r in rows), "total": len(rows), "rows": rows, "saved": saved}


def render_quiz_tab():
    ready = st.session_state.processed
    if not ready:
        st.info("👈 Upload and process a PDF in the sidebar first.")

    with st.container(border=True):
        left, right = st.columns([3, 1], vertical_alignment="bottom")
        n = left.slider("Number of questions", 3, 10, 5, disabled=not ready)
        clicked = right.button("🧠 Generate quiz", type="primary", disabled=not ready, width="stretch")
    if clicked:
        _generate(n)

    questions = st.session_state.quiz_questions
    if not questions:
        st.caption("Press the button to get multiple-choice questions from your notes.")
        return

    result = st.session_state.quiz_result
    quiz_col, score_col = st.columns([3, 1.3], gap="large")

    with quiz_col:
        if result is None:
            answered = _answered(questions)
            st.progress(answered / len(questions), text=f"Answered {answered} of {len(questions)}")
            for i, q in enumerate(questions):
                with st.container(border=True):
                    st.radio(f"**Q{i + 1}. {q['question']}**", q["options"], index=None, key=f"quiz_q{i}")
            all_done = answered == len(questions)
            if st.button("✅ Submit answers", type="primary", disabled=not all_done):
                _grade(questions)
                st.rerun()
            if not all_done:
                st.caption("Answer every question to enable Submit.")
        else:
            st.markdown("#### Review your answers")
            for number, row in enumerate(result["rows"], start=1):
                icon = "✅" if row["is_correct"] else "❌"
                with st.expander(f"{icon} Q{number}. {row['question']}", expanded=not row["is_correct"]):
                    st.write(f"**Your answer:** {row['chosen']}")
                    if not row["is_correct"]:
                        st.write(f"**Correct answer:** {row['correct_answer']}")
                    page = f" · page {row['page']}" if row["page"] else ""
                    st.caption(f"Topic: {row['topic']}{page}. {row['explanation']}")

    with score_col:
        with st.container(border=True):
            st.markdown("#### 🎯 Score")
            if result is None:
                st.metric("Your score", "-- / --")
                st.caption("Submit the quiz to see your score.")
            else:
                score, total = result["score"], result["total"]
                st.metric("Your score", f"{score} / {total}")
                st.progress(score / total)
                if score == total:
                    st.success("Perfect! 🎉")
                elif score / total >= 0.6:
                    st.info("Good work. Review the missed topics.")
                else:
                    st.warning("Keep practising. Revisit the summary first.")
                weak = sorted({r["topic"] for r in result["rows"] if not r["is_correct"]})
                if weak:
                    st.caption("Practise: " + ", ".join(weak))
                if result["saved"]:
                    st.caption("💾 Saved to your progress dashboard.")
                else:
                    st.warning("Could not save this result to the database.")
                st.button("🔄 New quiz", on_click=_generate, args=(len(questions),), width="stretch")
