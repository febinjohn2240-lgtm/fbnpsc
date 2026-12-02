"""My PSC - Kerala PSC practice app (Streamlit + Gemini)."""
from __future__ import annotations

import hmac
import json
import os
import random
import time
import uuid
from datetime import datetime

import pandas as pd
import streamlit as st

import psc_core as core

# ---------- PAGE CONFIG ----------
st.set_page_config(
    page_title="My PSC",
    page_icon="📘",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Malayalam:wght@400;600&display=swap');
.block-container { max-width: 760px; padding: 1rem .9rem 3rem; }
div[data-testid="stMarkdownContainer"], div[data-testid="stRadio"] label p {
    font-family: 'Noto Sans Malayalam', 'Source Sans Pro', sans-serif; line-height: 1.7;
}
.stButton button, .stDownloadButton button { min-height: 46px; border-radius: 10px; white-space: normal; }
div[data-testid="stAlert"] { border-radius: 10px; }
</style>
""",
    unsafe_allow_html=True,
)


# ---------- SETTINGS ----------
def setting(name: str, default: str = "") -> str:
    """Read from Streamlit secrets first, then environment variables."""
    try:
        value = st.secrets.get(name)
    except Exception:
        value = None
    return str(value) if value else os.getenv(name, default)


# ---------- STATE ----------
DEFAULTS = {"quiz": None, "history": [], "mistakes": [], "bookmarks": [], "authed": False}
for _name, _initial in DEFAULTS.items():
    if _name not in st.session_state:
        st.session_state[_name] = _initial.copy() if isinstance(_initial, list) else _initial

st.title("📘 My PSC")
st.caption("Kerala PSC study & practice")

# Optional password gate (set APP_PASSWORD in secrets when deploying publicly)
_app_password = setting("APP_PASSWORD")
if _app_password and not st.session_state.authed:
    entered = st.text_input("Password", type="password")
    if entered:
        if hmac.compare_digest(entered, _app_password):
            st.session_state.authed = True
            st.rerun()
        else:
            st.error("Wrong password.")
    st.stop()

# ---------- SIDEBAR ----------
secret_key = setting("GEMINI_API_KEY")
with st.sidebar:
    st.subheader("Settings")
    typed_key = st.text_input(
        "Gemini API key",
        type="password",
        placeholder="Using key from secrets" if secret_key else "Paste your key here",
        help="Get a free key at aistudio.google.com. Never commit it to GitHub.",
    )
    model = st.text_input("Gemini model", value=setting("GEMINI_MODEL", core.DEFAULT_MODEL))
    fallback_model = st.text_input(
        "Backup model",
        value=setting("GEMINI_FALLBACK_MODEL", core.DEFAULT_FALLBACK_MODEL),
        help="Used automatically when the main model is busy (503 / rate limit). Leave empty to disable.",
    )
    st.caption("If you get a 'model not found' error, change the model names above.")
api_key = typed_key.strip() or secret_key


# ---------- HELPERS ----------
def start_quiz(questions, exam, subject, related, source="ai", short=0):
    st.session_state.quiz = {
        "id": uuid.uuid4().hex[:8],
        "exam": exam,
        "subject": subject,
        "questions": questions,
        "position": 0,
        "results": {},
        "related": related,
        "source": source,
        "short": short,
        "q_start": time.time(),
    }


def start_mistake_review():
    # Runs as a button callback (before widgets are drawn), so changing the
    # "page" widget key here is allowed.
    pool = st.session_state.mistakes
    if pool:
        picked = random.sample(pool, min(10, len(pool)))
        start_quiz(picked, "Mistakes revision", "Mistakes", related=False, source="mistakes")
        st.session_state.page = "Practice"


def remove_by_question(items: list, text: str):
    items[:] = [x for x in items if x.get("question") != text]


def record_answer(quiz: dict, pos: int, q: dict, selected: str):
    seconds = max(0, int(time.time() - quiz["q_start"]))
    correct = selected == q["answer"]
    quiz["results"][pos] = {"selected": selected, "correct": correct, "seconds": seconds}
    topic = q.get("topic") or quiz["subject"]
    st.session_state.history.append(
        {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "exam": quiz["exam"],
            "subject": topic,
            "correct": correct,
            "seconds": seconds,
            "question": q["question"],
        }
    )
    if not correct:
        remove_by_question(st.session_state.mistakes, q["question"])
        st.session_state.mistakes.append(q)
    elif quiz["source"] == "mistakes":
        remove_by_question(st.session_state.mistakes, q["question"])


def is_bookmarked(q: dict) -> bool:
    return any(b.get("question") == q["question"] for b in st.session_state.bookmarks)


def toggle_bookmark(q: dict):
    if is_bookmarked(q):
        remove_by_question(st.session_state.bookmarks, q["question"])
    else:
        st.session_state.bookmarks.append(q)


def show_explanations(q: dict, expanded_notes: bool):
    st.markdown("**Explanation**")
    st.info(q.get("explanation") or "Explanation unavailable.")
    notes = q.get("option_explanations", {})
    if any(notes.values()):
        with st.expander("Option-wise notes", expanded=expanded_notes):
            for k in core.LETTERS:
                st.markdown(f"**{k}. {q['options'][k]}** — {notes.get(k) or 'No note provided.'}")
    if q.get("related"):
        st.markdown("**Related practice questions**")
        for i, item in enumerate(q["related"], 1):
            with st.expander(f"{i}. {item['question']}"):
                st.write("**Answer:**", item["answer"])


# ---------- PRACTICE PAGE ----------
def render_setup():
    mode = st.radio("Practice by", ["Subject", "Search a topic / person"], horizontal=True)
    exam = st.selectbox("Exam", core.EXAMS)

    topic = ""
    if mode == "Subject":
        subject = st.selectbox("Subject", core.SUBJECTS)
    else:
        topic = core.clean_topic(
            st.text_input(
                "Topic or person",
                placeholder="e.g. Sree Narayana Guru, Vaikom Satyagraha, Periyar River, Article 21",
                help="Every question will be about this topic.",
            )
        )
        subject = f"Search: {topic}" if topic else "Search"

    col1, col2 = st.columns(2)
    difficulty = col1.selectbox("Difficulty", core.DIFFICULTIES, index=1)
    language = col2.selectbox("Language", core.LANGUAGES)
    count = st.select_slider("Number of questions", options=[5, 10, 25, 50], value=10)
    related = st.toggle("Show related questions after answering", value=True)
    if count >= 25:
        st.caption("Large sets are made in batches of 10, so this can take a minute or two.")

    if st.button("Generate questions", type="primary"):
        if not api_key:
            st.error("Add your Gemini API key in the sidebar (top-left arrow) or in Streamlit secrets.")
            return
        if mode != "Subject" and not topic:
            st.error("Type a topic or person to search for.")
            return
        avoid = [h["question"] for h in st.session_state.history[-15:]]
        bar = st.progress(0.0, text="Preparing questions…")
        try:
            questions = core.generate_questions(
                api_key=api_key,
                model=model.strip() or core.DEFAULT_MODEL,
                exam=exam,
                subject=subject,
                n=count,
                difficulty=difficulty,
                language=language,
                related=related,
                avoid=avoid,
                topic=topic,
                fallback_model=fallback_model,
                on_progress=lambda done, total: bar.progress(
                    min(done / total, 1.0), text=f"Prepared {done} of {total} questions…"
                ),
            )
        except core.GeminiError as exc:
            bar.empty()
            if exc.transient:
                st.error(
                    "Google's Gemini servers are busy right now (temporary). The app already retried and "
                    "tried the backup model. Please wait a minute and press Generate again."
                )
                with st.expander("Technical details"):
                    st.code(str(exc))
            else:
                st.error(f"Could not generate questions: {exc}")
            return
        bar.empty()
        if not questions:
            st.warning("No valid questions came back. Please try again.")
            return
        start_quiz(questions, exam, subject, related, short=max(0, count - len(questions)))
        st.rerun()


def render_question(quiz: dict):
    pos, questions = quiz["position"], quiz["questions"]
    q = questions[pos]
    result = quiz["results"].get(pos)

    if quiz["short"] and pos == 0:
        st.caption(f"Note: only {len(questions)} questions could be generated this time ({quiz['short']} fewer than requested).")
    st.progress(pos / len(questions), text=f"Question {pos + 1} of {len(questions)}")
    st.markdown(f"### {q['question']}")

    selected = st.radio(
        "Choose your answer",
        list(core.LETTERS),
        index=None if result is None else core.LETTERS.index(result["selected"]),
        format_func=lambda k: f"{k}. {q['options'][k]}",
        key=f"choice_{quiz['id']}_{pos}",
        disabled=result is not None,
    )

    if result is None:
        if st.button("Check answer", type="primary", disabled=selected is None, key=f"check_{quiz['id']}_{pos}"):
            record_answer(quiz, pos, q, selected)
            st.rerun()
        return

    if result["correct"]:
        st.success(f"Correct! Answer: {q['answer']} · {result['seconds']} sec")
    else:
        st.error(f"Incorrect. Correct answer: {q['answer']}. {q['options'][q['answer']]} · {result['seconds']} sec")
    show_explanations(q, expanded_notes=not result["correct"])

    col1, col2 = st.columns(2)
    label = "Remove bookmark" if is_bookmarked(q) else "🔖 Bookmark"
    if col1.button(label, key=f"bm_{quiz['id']}_{pos}"):
        toggle_bookmark(q)
        st.rerun()
    last = pos + 1 >= len(questions)
    if col2.button("Finish" if last else "Next question", type="primary", key=f"next_{quiz['id']}_{pos}"):
        quiz["position"] += 1
        quiz["q_start"] = time.time()
        st.rerun()


def render_results(quiz: dict):
    results = quiz["results"]
    total = len(quiz["questions"])
    right = sum(1 for r in results.values() if r["correct"])
    seconds = sum(r["seconds"] for r in results.values())
    st.success(f"Completed: {right}/{total} correct · Total time: {seconds} sec")
    c1, c2 = st.columns(2)
    c1.metric("Score", f"{round(100 * right / total)}%")
    c2.metric("Avg per question", f"{round(seconds / total, 1)} sec")

    st.markdown("**Review**")
    for i, q in enumerate(quiz["questions"]):
        r = results.get(i)
        icon = "✅" if r and r["correct"] else "❌"
        with st.expander(f"{icon} {i + 1}. {q['question']}"):
            if r:
                st.write(f"Your answer: **{r['selected']}. {q['options'][r['selected']]}**")
            st.write(f"Correct answer: **{q['answer']}. {q['options'][q['answer']]}**")
            show_explanations(q, expanded_notes=False)

    if st.button("Start a new practice", type="primary"):
        st.session_state.quiz = None
        st.rerun()


def page_practice():
    quiz = st.session_state.quiz
    if not quiz:
        render_setup()
        return
    if quiz["source"] == "mistakes":
        st.caption("Revising your earlier mistakes. Correct answers remove a question from the list.")
    if quiz["position"] < len(quiz["questions"]):
        render_question(quiz)
        if st.button("End session"):
            st.session_state.quiz = None
            st.rerun()
    else:
        render_results(quiz)


# ---------- REVISE PAGE ----------
def page_revise():
    mistakes = st.session_state.mistakes
    st.markdown(f"**Mistakes to revise:** {len(mistakes)}")
    if mistakes:
        st.button("Practice my mistakes (no API needed)", type="primary", on_click=start_mistake_review)
    else:
        st.info("Wrong answers are collected here automatically.")

    st.divider()
    bookmarks = st.session_state.bookmarks
    st.markdown(f"**Bookmarked questions:** {len(bookmarks)}")
    for i, q in enumerate(list(bookmarks)):
        with st.expander(f"🔖 {q['question']}"):
            for k in core.LETTERS:
                st.write(f"{k}. {q['options'][k]}")
            st.write(f"**Answer: {q['answer']}. {q['options'][q['answer']]}**")
            show_explanations(q, expanded_notes=False)
            if st.button("Remove bookmark", key=f"rmbm_{i}"):
                remove_by_question(st.session_state.bookmarks, q["question"])
                st.rerun()


# ---------- PROGRESS PAGE ----------
def page_progress():
    history = st.session_state.history
    if not history:
        st.info("Answer some questions to see your progress.")
    else:
        total = len(history)
        right = sum(1 for x in history if x["correct"])
        c1, c2, c3 = st.columns(3)
        c1.metric("Correct", f"{right}/{total}")
        c2.metric("Accuracy", f"{round(100 * right / total)}%")
        c3.metric("Avg time", f"{round(sum(x['seconds'] for x in history) / total, 1)} sec")

        rows = core.topic_stats(history)
        st.markdown("**By topic (weakest first)**")
        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            column_config={
                "Accuracy": st.column_config.ProgressColumn("Accuracy", min_value=0, max_value=100, format="%d%%")
            },
        )
        weak = [r["Topic"] for r in rows if r["Attempted"] >= 3 and r["Accuracy"] < 60]
        if weak:
            st.warning("Focus on: " + ", ".join(weak))

    st.divider()
    st.markdown("**Backup & restore**")
    st.caption("Progress lives in this browser session only. Download a backup to keep it.")
    backup = {k: st.session_state[k] for k in ("history", "mistakes", "bookmarks")}
    st.download_button(
        "Download progress backup",
        data=json.dumps(backup, ensure_ascii=False, indent=1),
        file_name=f"my-psc-progress-{datetime.now():%Y%m%d}.json",
        mime="application/json",
    )
    uploaded = st.file_uploader("Restore from backup", type="json")
    if uploaded is not None and st.button("Restore (replaces current progress)"):
        try:
            data = core.validate_backup(json.load(uploaded))
        except (json.JSONDecodeError, UnicodeDecodeError):
            data = None
        if data is None:
            st.error("That file is not a valid My PSC backup.")
        else:
            for key, value in data.items():
                st.session_state[key] = value
            st.success("Progress restored.")
            st.rerun()

    if history and st.button("Clear progress"):
        st.session_state.history = []
        st.session_state.mistakes = []
        st.rerun()


# ---------- ROUTER ----------
if "page" not in st.session_state:
    st.session_state.page = "Practice"
st.radio(
    "Menu",
    ["Practice", "Revise", "Progress"],
    horizontal=True,
    key="page",
    label_visibility="collapsed",
)

{"Practice": page_practice, "Revise": page_revise, "Progress": page_progress}[st.session_state.page]()

st.divider()
st.caption(
    "AI-generated questions can contain mistakes. Verify important facts with the official syllabus "
    "and standard textbooks. Take regular breaks."
)
