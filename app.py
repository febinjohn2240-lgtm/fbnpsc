                f"· Total time: {total_seconds} seconds"
            )
            if st.button("New set"):
                st.session_state.current = None
                st.session_state.feedback = None
                st.session_state.question_started = None
                st.rerun()


# ==================== PREVIOUS-YEAR PAPER TAB ====================
with tab2:
    st.subheader("Previous-year question paper")
    st.write(
        "നിങ്ങൾക്കുള്ള PSC previous-year paper PDF അല്ലെങ്കിൽ TXT ആയി upload ചെയ്യുക. "
        "വിശകലനം upload ചെയ്ത പേപ്പറിനെ അടിസ്ഥാനമാക്കിയാകും."
    )
    uploaded = st.file_uploader("Paper file (PDF / TXT)", type=["pdf", "txt"])
    paper_text = ""

    if uploaded:
        if uploaded.name.lower().endswith(".txt"):
            paper_text = uploaded.getvalue().decode(
                "utf-8", errors="replace"
            )[:18000]
        elif uploaded.name.lower().endswith(".pdf"):
            try:
                from pypdf import PdfReader
                import io

                pdf = PdfReader(io.BytesIO(uploaded.getvalue()))
                paper_text = "\n".join(
                    page.extract_text() or "" for page in pdf.pages
                )[:18000]
                if not paper_text.strip():
                    st.warning(
                        "PDF-ൽ നിന്ന് text ലഭിച്ചില്ല. Text-based PDF അല്ലെങ്കിൽ TXT upload ചെയ്യുക."
                    )
            except ImportError:
                st.warning(
                    "PDF വായിക്കാൻ `pypdf` ആവശ്യമുണ്ട്. requirements.txt-ൽ `pypdf` ചേർക്കുക."
                )
            except Exception as exc:
                st.error(f"PDF വായിക്കാനായില്ല: {exc}")

        if paper_text.strip():
            if st.button("Analyze paper and create practice questions"):
                with st.spinner("Paper വിശകലനം ചെയ്യുന്നു..."):
                    result = ask_gemini(make_paper_prompt(paper_text))
                if result:
                    st.session_state.paper_result = result
                    st.rerun()

    paper_result = st.session_state.paper_result
    if paper_result:
        st.markdown("### Paper analysis")
        st.write(paper_result.get("analysis", ""))
        st.markdown("### New practice questions")
        for i, question in enumerate(paper_result.get("questions", []), 1):
            with st.expander(
                f"Practice question {i}: {question.get('question', '')}"
            ):
                for key, value in question.get("options", {}).items():
                    st.write(f"{key}. {value}")
                st.write("**Answer:**", question.get("answer", ""))
                st.write(question.get("explanation", ""))

    st.caption(
        "Pattern-based suggestions ഉറപ്പായ പ്രവചനങ്ങളല്ല. പഠനസഹായമായി മാത്രം ഉപയോഗിക്കുക."
    )


# ==================== PROGRESS TAB ====================
with tab3:
    st.subheader("Your practice progress")
    history = st.session_state.history

    if not history:
        st.info("Progress കാണാൻ ചില ചോദ്യങ്ങൾക്ക് ഉത്തരം നൽകുക.")
    else:
        correct_count = sum(item["correct"] for item in history)
        total_count = len(history)
        average_time = round(
            sum(item["seconds"] for item in history) / total_count, 1
        )
        st.metric("Correct answers", f"{correct_count}/{total_count}")
        st.metric("Average time", f"{average_time} seconds")
        st.markdown("### Attempts by subject")

        for subject in sorted(set(item["topic"] for item in history)):
            rows = [item for item in history if item["topic"] == subject]
            subject_correct = sum(item["correct"] for item in rows)
            st.write(f"**{subject}:** {subject_correct}/{len(rows)} correct")

        with st.expander("View answer history"):
            for number, item in enumerate(history, 1):
                status = "Correct" if item["correct"] else "Incorrect"
                st.write(
                    f"{number}. {item['question']} — {status} "
                    f"({item['seconds']} sec)"
                )

        if st.button("Clear this session's progress"):
            st.session_state.history = []
            st.rerun()


# -------------------- FOOTER --------------------
st.divider()
st.caption(
    "Take regular breaks during long study sessions. "
    "Set screen brightness comfortably and rest your eyes."
)
