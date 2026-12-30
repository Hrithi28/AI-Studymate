"""Sidebar: upload, process (extract -> chunk -> embed -> store) and a step-by-step status."""
import streamlit as st

from core.indexer import index_document
from core.llm import llm_status
from core.pdf_extractor import extract_pages
from ui.services import get_embedder_cached, get_store
from ui.state import reset_for_new_document


def render_sidebar():
    with st.sidebar:
        st.markdown("### 📄 Your document")
        uploaded = st.file_uploader("Upload a PDF", type="pdf", help="Text-based study PDFs work best.")
        process = st.button("⚙️ Process document", type="primary", disabled=uploaded is None, width="stretch")

        if process and uploaded is not None:
            _process(uploaded)

        st.divider()
        _render_steps(uploaded)
        st.divider()
        provider, has_key = llm_status()
        if has_key:
            st.caption(f"🤖 LLM: {provider} ✓")
        else:
            st.warning(f"No API key found for {provider}. Add it to your .env file and restart the app.")
        st.caption("🔒 Answers come only from your uploaded PDF.")


def _process(uploaded):
    with st.status("Processing your document...", expanded=True) as status:
        st.write("📖 Reading pages...")
        try:
            pages = extract_pages(uploaded.getvalue(), uploaded.name)
        except Exception as error:  # corrupt or unreadable PDF
            status.update(label="Could not read this PDF", state="error")
            st.error(f"{error}")
            return

        reset_for_new_document()
        if not any(p["text"] for p in pages):
            status.update(label="No readable text found", state="error")
            st.warning("This looks like a scanned PDF (images only). It needs OCR, which is not supported yet.")
            return

        st.write("✂️ Splitting into chunks and creating embeddings...")
        bar = st.progress(0.0, text="Embedding chunks...")
        try:
            stats = index_document(
                pages, get_embedder_cached(), get_store(),
                progress=lambda done, total: bar.progress(done / total, text=f"Embedding chunks {done}/{total}"),
            )
        except Exception as error:
            status.update(label="Indexing failed", state="error")
            st.error(f"Indexing failed: {error}")
            return

        st.session_state.pages = pages
        st.session_state.doc_name = uploaded.name
        st.session_state.index_stats = stats
        st.session_state.processed = True
        status.update(label="Document ready!", state="complete", expanded=False)
    st.toast(f"{uploaded.name} is ready. Ask your first question!", icon="✅")


def _render_steps(uploaded):
    ready = st.session_state.processed
    has_file = uploaded is not None or ready
    name = st.session_state.doc_name

    def mark(done, current):
        return "✅" if done else ("👉" if current else "⬜")

    st.markdown("**Progress**")
    st.markdown(
        f"{mark(has_file, not has_file)} Upload a PDF  \n"
        f"{mark(ready, has_file and not ready)} Process it  \n"
        f"{mark(False, ready)} Ask, summarise, quiz"
    )

    if ready and (uploaded is None or uploaded.name == name):
        st.success(f"**{name}** is ready")
        stats = st.session_state.index_stats
        if stats:
            st.caption(f"{stats['pages']} pages · {stats['chunks']} chunks indexed")
    elif uploaded is not None:
        st.info(f"**{uploaded.name}** selected. Press *Process document*.")
    else:
        st.caption("No file uploaded yet.")
