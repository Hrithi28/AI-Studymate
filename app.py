"""AI StudyMate - Streamlit app: frontend + PDF processing (chunking, embeddings, ChromaDB)."""
import streamlit as st

from ui.state import init_state
from ui.styles import apply_styles
from ui.sidebar import render_sidebar
from ui.welcome import render_header
from ui.chat_tab import render_chat_tab
from ui.summary_tab import render_summary_tab
from ui.quiz_tab import render_quiz_tab
from ui.progress_tab import render_progress_tab
from ui.index_tab import render_index_tab

st.set_page_config(page_title="AI StudyMate", page_icon="📚", layout="wide")

init_state()
apply_styles()
render_sidebar()
render_header()

chat_tab, summary_tab, quiz_tab, progress_tab, index_tab = st.tabs(
    ["💬 Chat Q&A", "📝 Summary", "🧠 Quiz", "📊 Progress", "🔍 Document index"]
)
with chat_tab:
    render_chat_tab()
with summary_tab:
    render_summary_tab()
with quiz_tab:
    render_quiz_tab()
with progress_tab:
    render_progress_tab()
with index_tab:
    render_index_tab()
