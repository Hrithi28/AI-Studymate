"""Session state defaults, so every tab can rely on these keys existing."""
from copy import deepcopy

import streamlit as st

DEFAULTS = {
    "processed": False,      # document fully processed and indexed?
    "doc_name": None,        # name of the processed PDF
    "pages": [],             # extracted pages (file_name, page, text)
    "index_stats": None,     # chunks / pages / model after indexing
    "chat_history": [],      # list of {"role", "content", "source"}
    "last_sources": [],      # sources of the latest answer
    "summary": None,         # generated summary
    "quiz_questions": [],    # generated MCQs
    "quiz_result": None,     # score details after submit
}
PER_DOCUMENT = ("processed", "doc_name", "pages", "index_stats", "chat_history", "last_sources",
                "summary", "quiz_questions", "quiz_result")


def init_state():
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = deepcopy(value)  # copy: never share one list between sessions


def reset_for_new_document():
    """Clear everything that belongs to the previous document."""
    for key in PER_DOCUMENT:
        st.session_state[key] = deepcopy(DEFAULTS[key])
    for key in list(st.session_state.keys()):
        if key.startswith("quiz_q") and key != "quiz_questions":
            del st.session_state[key]
