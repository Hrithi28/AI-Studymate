"""A little styling on top of Streamlit's theme (see .streamlit/config.toml)."""
import streamlit as st

CSS = """
<style>
.block-container {padding-top: 3.5rem; max-width: 1200px;}
.hero {background: linear-gradient(135deg, #1F3A5F 0%, #2A7F8E 100%); color: #fff;
       padding: 1.3rem 1.6rem; border-radius: 14px; margin-bottom: 1rem;}
.hero h1 {color: #fff; margin: 0; font-size: 1.8rem; padding: 0;}
.hero p {margin: .25rem 0 0; opacity: .92; font-size: .98rem;}
.pill {display: inline-block; padding: .15rem .7rem; border-radius: 999px; margin: .6rem .4rem 0 0;
       background: rgba(255,255,255,.2); font-size: .8rem;}
</style>
"""


def apply_styles():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(subtitle: str, pills: list[str] | None = None):
    pill_html = "".join(f"<span class='pill'>{p}</span>" for p in (pills or []))
    st.markdown(f"<div class='hero'><h1>📚 AI StudyMate</h1><p>{subtitle}</p>{pill_html}</div>", unsafe_allow_html=True)
