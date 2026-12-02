import json
import os
import time

import streamlit as st
from google import genai
from google.genai import types


# -------------------- APP SETTINGS --------------------
APP_TITLE = "My PSC"
APP_VERSION = "v4.1"
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

st.set_page_config(
    page_title="My PSC",
    page_icon="📘",
    layout="centered",
    initial_sidebar_state="collapsed",
)


# -------------------- LIGHT, READABLE STYLE --------------------
st.markdown("""
<style>
:root { color-scheme: light; }
.stApp {
    background: #F5F7FA;
    color: #202631;
    font-family: Meera, 'Meera Inimai', sans-serif;
}
.block-container {
    max-width: 760px;
    padding: 1.1rem .9rem 3rem;
}
h1, h2, h3, p, li, label,
[data-testid="stMarkdownContainer"] {
    color: #202631 !important;
}
h1 { font-size: 1.7rem !important; line-height: 1.3; }
h2 { font-size: 1.35rem !important; }
div[data-testid="stMarkdownContainer"] { line-height: 1.7; }

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background: #FFFFFF !important;
    color: #202631 !important;
    border: 1px solid #C8CFD8 !important;
    border-radius: 9px !important;
}
div[data-baseweb="select"] > div {
    background: #FFFFFF !important;
    color: #202631 !important;
    border-color: #C8CFD8 !important;
}
div[role="listbox"],
div[role="option"] {
    background: #FFFFFF !important;
    color: #202631 !important;
}
div[role="option"]:hover { background: #E8EEF8 !important; }
.stRadio label {
    padding: .45rem .25rem;
    line-height: 1.55;
    color: #202631 !important;
}
.stButton > button,
.stFormSubmitButton > button {
    width: 100%;
    min-height: 48px;
    border-radius: 11px;
    font-size: 1rem;
    white-space: normal;
    background: #2457A7;
    color: #FFFFFF;
    border: 1px solid #2457A7;
}
.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #194681;
    color: #FFFFFF;
    border-color: #194681;
}
div[data-testid="stAlert"] { border-radius: 12px; }
div[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #D9DEE6;
    border-radius: 10px;
}
hr { border-color: #D9DEE6; }
.small-note { color: #5C6675; font-size: .9rem; }
</style>
""", unsafe_allow_html=True)

st.title("📘 My PSC")
