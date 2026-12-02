
import os
import shutil
import subprocess
import time
from datetime import datetime

import streamlit as st
from google import genai
from google.genai import types


APP_TITLE = "mypsc"
APP_VERSION = "v4.0"
GEMINI_MODEL = "gemini-3.5-flash-lite"
model = genai.GenerativeModel("gemini-3.5-flash-lite")



st.set_page_config(page_title="My PSC", page_icon="📘", layout="centered", initial_sidebar_state="collapsed")

# Mobile-first styling; comfortable line spacing and high-contrast, low-glare dark theme.
st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp { background:#101318; color:#F2F4F8; font-family: Meera, 'Meera Inimai', sans-serif; }
.block-container { max-width:720px; padding:1rem .85rem 3rem; }
h1,h2,h3,p,li,label { color:#F2F4F8 !important; }
h1 {font-size:1.65rem !important; line-height:1.25;}
h2 {font-size:1.3rem !important;}
div[data-testid="stMarkdownContainer"] {line-height:1.65;}
.stButton>button {width:100%; min-height:48px; border-radius:12px; font-size:1rem; white-space:normal;}
.stRadio label {padding:.45rem .25rem; line-height:1.5;}
div[data-testid="stAlert"] {border-radius:12px;}
.small-note {color:#B9C2D0;font-size:.9rem;}
</style>
""", unsafe_allow_html=True)

st.title("📘 My PSC")
st.caption("PSC Study & Practice")

with st.sidebar:
    st.subheader("Settings")
    api_key = st.text_input("Gemini API key", type="password", value=st.secrets.get("GEMINI_API_KEY",""))
    model = st.selectbox("Gemini model", ["gemini-2.5-flash", "gemini-2.0-flash"], index=0)
    st.caption("Keep your API key private. Do not add it to GitHub.")

LEVELS = {
    "LDC — Prelims": "Kerala PSC LDC preliminary level",
    "LDC — Mains": "Kerala PSC LDC mains level",
    "Plus Two Level — Prelims": "Kerala PSC Plus Two level preliminary exam",
    "Plus Two Level — Mains": "Kerala PSC Plus Two level mains exam",
}
TOPICS = ["Random / Mixed", "Kerala", "Indian History", "Geography", "Constitution & Governance",
          "Economics", "Science", "Computer", "Malayalam", "English", "Maths & Mental Ability",
          "Current Affairs", "General Knowledge"]

def ask_gemini(prompt):
    if not api_key:
        st.error("Enter a Gemini API key. Add GEMINI_API_KEY under Settings → Secrets, or enter it temporarily in the sidebar.")
        return None
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=model, contents=prompt,
            config=types.GenerateContentConfig(temperature=0.7, response_mime_type="application/json"))
        return json.loads(response.text)
    except Exception as e:
        st.error(f"Gemini request failed: {e}")
        return None

def make_prompt(level, topic, count=1, related=False):
    return f"""
നീ കേരള PSC പരീക്ഷാ പരിശീലനത്തിനുള്ള മലയാളം ചോദ്യരചയിതാവാണ്.
പരീക്ഷാ വിഭാഗം: {level}
Topic: {topic}
{count} എണ്ണം പുതുതായി തയ്യാറാക്കിയ പരിശീലന MCQ സൃഷ്ടിക്കുക. ചോദ്യങ്ങൾ നിലവാരത്തിനനുസരിച്ച്, വ്യക്തവും വസ്തുതാപരവുമാകണം.
ഔദ്യോഗിക മുൻവർഷ ചോദ്യമെന്ന് അവകാശപ്പെടരുത്. മുൻവർഷ പേപ്പർ നൽകിയിട്ടില്ലെങ്കിൽ PYQ എന്ന് വിളിക്കരുത്.
ഓരോ ചോദ്യത്തിനും കൃത്യമായി A,B,C,D നാല് ഓപ്ഷനുകൾ, ശരിയുത്തരത്തിന്റെ അക്ഷരം, മലയാളത്തിലുള്ള ചുരുക്ക വിശദീകരണം നൽകുക.
വിശദീകരണത്തിന് ശേഷം അതേ ആശയം പരിശീലിക്കാൻ {3 if related else 0} അനുബന്ധ ചോദ്യങ്ങളും അവയുടെ ഉത്തരങ്ങളും നൽകുക.
ആനുകാലിക ചോദ്യമാണെങ്കിൽ വിവരത്തിന് തീയതി/കാലപരിധി വ്യക്തമാക്കുക; ഉറപ്പില്ലാത്ത പുതിയ വിവരങ്ങൾ ഒഴിവാക്കുക.
JSON മാത്രം നൽകുക, ഈ ഘടനയിൽ:
{{"questions":[{{"question":"...","options":{{"A":"...","B":"...","C":"...","D":"..."}},"answer":"A","explanation":"...","related":[{{"question":"...","answer":"..."}}]}}]}}
"""

if "current" not in st.session_state: st.session_state.current = None
if "started" not in st.session_state: st.session_state.started = None
if "history" not in st.session_state: st.session_state.history = []

tab1, tab2, tab3 = st.tabs(["📖 Practice", "🗂️ Previous-year paper", "📊 Progress"])
with tab1:
    level = st.selectbox("Select exam", list(LEVELS.keys()))
    topic = st.selectbox("Topic", TOPICS)
    mode = st.radio("Practice mode", ["One question at a time", "Question set (10)"], horizontal=True)
    related_on = st.toggle("Show related questions after answering", value=True)
    if st.button("Generate questions", type="primary"):
        n = 10 if mode == "Question set (10)" else 1
        with st.spinner("Generating questions…"):
            data = ask_gemini(make_prompt(level, topic, n, related_on))
        if data and data.get("questions"):
            st.session_state.current = {"level":level,"topic":topic,"questions":data["questions"],"index":0,"answers":[]}
            st.session_state.started = time.time()
            st.rerun()

    cur = st.session_state.current
    if cur:
        idx=cur["index"]
        qs=cur["questions"]
        if idx < len(qs):
            q=qs[idx]
            st.progress((idx+1)/len(qs), text=f"Question {idx+1} / {len(qs)}")
            st.subheader(q.get("question",""))
            choice=st.radio("Select your answer", list(q.get("options",{}).keys()),
                format_func=lambda k:f"{k}. {q['options'].get(k,'')}", key=f"choice_{id(cur)}_{idx}")
            if st.button("Check answer", key=f"check_{idx}"):
                elapsed=max(0,int(time.time()-(st.session_state.started or time.time())))
                correct=q.get("answer","").strip().upper()
                is_correct=choice==correct
                cur["answers"].append({"selected":choice,"correct":correct,"seconds":elapsed,"is_correct":is_correct})
                st.session_state.history.append({"level":cur["level"],"topic":cur["topic"],"correct":is_correct,"seconds":elapsed})
                st.session_state["feedback"]=(idx,choice,correct,elapsed)
            fb=st.session_state.get("feedback")
            if fb and fb[0]==idx:
                if fb[1]==fb[2]: st.success(f"Correct! Answer: {fb[2]} · {fb[3]} seconds.")
                else: st.error(f"Incorrect. Correct answer: {fb[2]} · {fb[3]} seconds.")
                st.info(q.get("explanation",""))
                related=q.get("related",[])
                if related_on and related:
                    st.markdown("**Related practice questions**")
                    for j,r in enumerate(related,1):
                        st.markdown(f"{j}. {r.get('question','')}  \n**Answer:** {r.get('answer','')}")
                if st.button("Next question", key=f"next_{idx}"):
                    cur["index"]+=1
                    st.session_state.pop("feedback",None)
                    st.session_state.started=time.time()
                    st.rerun()
        else:
            total=len(cur["answers"]); right=sum(a["is_correct"] for a in cur["answers"])
            secs=sum(a["seconds"] for a in cur["answers"])
            st.success(f"Set complete: {right}/{total} correct · Total time: {secs} seconds")
            if st.button("New set"):
                st.session_state.current=None; st.session_state.pop("feedback",None); st.rerun()

with tab2:
    st.subheader("Previous-year question paper")
    st.write("Upload an actual PSC previous-year paper as PDF or text. Analysis uses only the paper you provide.")
    uploaded=st.file_uploader("Paper file (PDF / TXT)", type=["pdf","txt"])
    if uploaded:
        st.warning("PDF text extraction may require an additional library. TXT is more reliable.")
        if uploaded.name.lower().endswith(".txt"):
            paper=uploaded.getvalue().decode("utf-8",errors="replace")[:18000]
            if st.button("Create practice from this paper"):
                prompt=f"""താഴെയുള്ള ഉപയോക്താവ് നൽകിയ മുൻവർഷ പേപ്പർ മാത്രം ആധാരമാക്കി:
1) ആവർത്തിച്ച വിഷയങ്ങൾ/പാറ്റേണുകൾ ചുരുക്കുക.
2) അതേ രീതിയിലുള്ള 5 പുതിയ പരിശീലന MCQ സൃഷ്ടിക്കുക.
3) അവയെ യഥാർത്ഥ മുൻവർഷ ചോദ്യങ്ങളെന്ന് പറയരുത്; പുതിയ പരിശീലന ചോദ്യങ്ങളെന്ന് ലേബൽ ചെയ്യുക.
എല്ലാം മലയാളത്തിൽ. JSON മാത്രം: {{"analysis":"...","questions":[{{"question":"...","options":{{"A":"...","B":"...","C":"...","D":"..."}},"answer":"A","explanation":"..."}}]}}
പേപ്പർ:
{paper}"""
                result=ask_gemini(prompt)
                if result:
                    st.markdown("**Paper analysis**")
                    st.write(result.get("analysis",""))
                    for i,q in enumerate(result.get("questions",[]),1):
                        with st.expander(f"Practice question {i}: {q.get('question','')}"):
                            for k,v in q.get("options",{}).items(): st.write(f"{k}. {v}")
                            st.write("Answer:",q.get("answer",""))
                            st.write(q.get("explanation",""))
    st.caption("Predictions are not guaranteed; use them only as syllabus- and pattern-based study guidance.")

with tab3:
    st.subheader("Your practice progress")
    hist=st.session_state.history
    if not hist: st.info("Answer some questions to see your progress.")
    else:
        correct=sum(x["correct"] for x in hist)
        st.metric("Correct answers",f"{correct}/{len(hist)}")
        st.metric("Average time",f"{round(sum(x['seconds'] for x in hist)/len(hist),1)} seconds")
        st.write("Attempts by topic")
        for t in sorted(set(x["topic"] for x in hist)):
            rows=[x for x in hist if x["topic"]==t]
            st.write(f"**{t}:** {sum(x['correct'] for x in rows)}/{len(rows)} correct")
        if st.button("Clear this session’s progress"):
            st.session_state.history=[]; st.rerun()

st.divider()
st.caption("Take regular breaks during long study sessions. Set screen brightness comfortably and rest your eyes.")
