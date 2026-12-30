"""Document index tab: shows what was chunked, embedded and stored, and lets you test search."""
import pandas as pd
import streamlit as st
from ui.services import get_embedder_cached, get_store


def render_index_tab():
    stats = st.session_state.index_stats
    if not st.session_state.processed or not stats:
        st.info("👈 Process a PDF first. This tab shows how it was split, embedded and stored.")
        return

    name = st.session_state.doc_name
    store = get_store()

    metrics = [("Pages", stats["pages"]), ("Chunks stored", stats["chunks"]),
               ("Avg chunk size", f"{stats['avg_chars']} chars")]
    for col, (label, value) in zip(st.columns(3), metrics):
        with col.container(border=True):
            st.metric(label, value)
    st.caption(f"Embedding model: {stats['model']}. Each chunk is saved in ChromaDB with its vector, its text and its page number.")

    st.markdown("#### 🔎 Test the search")
    st.caption("This is the retrieval step that the Q&A will use next. It finds chunks by meaning, not just keywords.")
    query = st.text_input("Type a question", placeholder="e.g. Which device forwards packets between networks?")
    k = st.slider("Number of results", 1, 8, 3)
    if query.strip():
        vector = get_embedder_cached().embed([query])[0]
        results = store.search(vector, k=k, file_name=name)
        if not results:
            st.warning("No chunks found.")
        for rank, hit in enumerate(results, start=1):
            with st.container(border=True):
                st.markdown(f"**#{rank} · Page {hit['page']}** · similarity {hit['similarity']:.0%}")
                st.write(hit["text"])

    st.markdown("#### 🧩 All chunks")
    rows = store.get_chunks(name)
    pages = sorted({r["page"] for r in rows})
    choice = st.selectbox("Filter by page", ["All pages"] + pages)
    table = [{"Page": r["page"], "Chunk": r["chunk_index"] + 1, "Characters": len(r["text"]), "Text": r["text"]}
             for r in rows if choice == "All pages" or r["page"] == choice]
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
