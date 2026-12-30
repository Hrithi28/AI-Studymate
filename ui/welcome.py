"""Header and first-time guidance."""
import streamlit as st
from ui.styles import hero


def render_header():
    if st.session_state.processed:
        pills = [f"📄 {st.session_state.doc_name}"]
        stats = st.session_state.index_stats
        if stats:
            pills.append(f"{stats['pages']} pages · {stats['chunks']} chunks")
        hero("Ask questions, get summaries, practise quizzes and track your progress.", pills)
    else:
        hero("Turn your study PDFs into answers, summaries, quizzes and revision cards.")
        cols = st.columns(3)
        steps = [("1️⃣ Upload", "Add your study PDF using the sidebar."),
                 ("2️⃣ Process", "We split it into chunks and make it searchable."),
                 ("3️⃣ Learn", "Ask questions, read summaries and take quizzes.")]
        for col, (title, text) in zip(cols, steps):
            with col.container(border=True):
                st.markdown(f"**{title}**")
                st.caption(text)
