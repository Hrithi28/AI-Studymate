"""Chat Q&A tab: ChromaDB retrieval + LLM, answers only from the uploaded PDF."""
import streamlit as st

from core.rag import NOT_FOUND_MESSAGE, answer_question
from ui.errors import friendly
from ui.services import get_embedder_cached, get_llm_cached, get_store

TEST_QUESTION = "Who won the football world cup?"


def _ask(question: str):
    st.session_state.pending_question = question


def _answer(question: str):
    try:
        with st.spinner("Searching your notes..."):
            result = answer_question(question, get_embedder_cached(), get_store(), get_llm_cached(), st.session_state.doc_name)
    except Exception as error:
        st.session_state.chat_history.append({"role": "assistant", "content": friendly(error), "sources": [], "found": False, "error": True})
        st.session_state.last_sources = []
        return
    st.session_state.chat_history.append({"role": "assistant", "content": result["answer"], "sources": result["sources"],
                                          "found": result["found"], "error": False})
    st.session_state.last_sources = result["sources"]


def render_chat_tab():
    ready = st.session_state.processed
    if not ready:
        st.info("👈 Upload and process a PDF in the sidebar to start asking questions.")

    chat_col, source_col = st.columns([3, 1.4], gap="large")

    with chat_col:
        history_box = st.container(height=420, border=True)
        typed = st.chat_input("Ask a question about your PDF...", disabled=not ready)
        prompt = typed or st.session_state.pop("pending_question", None)

        if ready and not st.session_state.chat_history:
            st.caption("Ask about anything in your notes. Answers come only from the PDF and show the page number.")
            st.button("🧪 Test: ask something that is not in the notes", on_click=_ask, args=(TEST_QUESTION,))
        elif st.session_state.chat_history:
            if st.button("🗑️ Clear chat"):
                st.session_state.chat_history = []
                st.session_state.last_sources = []
                st.rerun()

    if prompt and ready:
        st.session_state.chat_history.append({"role": "user", "content": prompt, "sources": [], "found": True, "error": False})
        _answer(prompt)
        st.rerun()

    with history_box:
        if not st.session_state.chat_history:
            st.caption("Your conversation will appear here.")
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"], avatar="🧑‍🎓" if message["role"] == "user" else "📚"):
                if message.get("error"):
                    st.error(message["content"])
                    continue
                st.write(message["content"])
                if message["role"] == "assistant":
                    if message["found"]:
                        pages = ", ".join(str(s["page"]) for s in message["sources"])
                        st.caption(f":green[✔ From your notes] · {message['sources'][0]['file_name']} · page {pages}")
                    else:
                        st.caption(":orange[⚠ Not found in the document]")

    with source_col:
        with st.container(border=True):
            st.markdown("#### 📍 Source")
            sources = st.session_state.last_sources
            last = st.session_state.chat_history[-1] if st.session_state.chat_history else None
            if sources:
                st.metric("Source page" if len(sources) == 1 else "Source pages", ", ".join(str(s["page"]) for s in sources))
                st.write(f"**File:** {sources[0]['file_name']}")
                for s in sources:
                    with st.expander(f"Page {s['page']} · match {s['similarity']:.0%}", expanded=len(sources) == 1):
                        st.write(s["snippet"])
            elif last and last["role"] == "assistant" and last.get("error"):
                st.warning("The answer could not be generated. See the message in the chat.")
            elif last and last["role"] == "assistant":
                st.warning(NOT_FOUND_MESSAGE)
                st.caption("The app does not guess when the PDF has no answer.")
            else:
                st.caption("The file name and page number of the supporting passage will appear here.")
