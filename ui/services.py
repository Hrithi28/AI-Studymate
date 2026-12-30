"""Heavy objects are created once and reused (st.cache_resource)."""
import streamlit as st
from core.embedder import get_embedder
from core.llm import get_llm
from core.progress_db import ProgressDB
from core.vector_store import VectorStore


@st.cache_resource(show_spinner="Loading the embedding model (first time only)...")
def get_embedder_cached():
    return get_embedder()


@st.cache_resource
def get_store():
    return VectorStore()


@st.cache_resource
def get_llm_cached():
    return get_llm()      # raises LLMError (not cached) if the API key is missing


@st.cache_resource
def get_progress_db():
    return ProgressDB()
