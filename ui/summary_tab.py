"""Summary tab: the LLM summarises the uploaded PDF."""
import streamlit as st

from core.learning import summarize
from ui.errors import friendly
from ui.services import get_llm_cached, get_store


def _as_text(summary: dict) -> str:
    lines = [f"Summary of {st.session_state.doc_name}", ""]
    for item in summary["topics"]:
        page = f" (pages {item['pages']})" if item["pages"] else ""
        lines += [item["topic"] + page] + [f"- {p}" for p in item["points"]] + [""]
    lines += ["Quick revision points"] + [f"- {p}" for p in summary["revision_points"]]
    return "\n".join(lines)


def _generate():
    try:
        with st.spinner("Reading your notes and writing a summary..."):
            chunks = get_store().get_chunks(st.session_state.doc_name)
            st.session_state.summary = summarize(chunks, get_llm_cached())
    except Exception as error:
        st.error(friendly(error))


def render_summary_tab():
    ready = st.session_state.processed
    if not ready:
        st.info("👈 Upload and process a PDF in the sidebar first.")

    if st.button("✨ Generate summary", type="primary", disabled=not ready):
        _generate()

    summary = st.session_state.summary
    if summary is None:
        st.caption("Press the button to get a topic-wise summary and quick revision points.")
        return

    st.caption(f"Summary of {st.session_state.doc_name}")
    topics = summary["topics"]
    for start in range(0, len(topics), 3):
        row = topics[start:start + 3]
        for col, item in zip(st.columns(3), row):
            with col.container(border=True):
                st.markdown(f"**{item['topic']}**")
                if item["pages"]:
                    st.caption(f"Pages {item['pages']}")
                for point in item["points"]:
                    st.markdown(f"- {point}")

    if summary["revision_points"]:
        st.markdown("#### ⚡ Quick revision points")
        st.success("\n".join(f"- {p}" for p in summary["revision_points"]))
    st.download_button("⬇️ Download summary (.txt)", _as_text(summary), file_name="summary.txt")
