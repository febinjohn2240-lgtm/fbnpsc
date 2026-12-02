# 📘 My PSC

A Streamlit app for Kerala PSC practice. It uses Google Gemini to generate MCQs
(Malayalam, English, or mixed) with explanations, tracks your progress, and
collects your mistakes for revision.

## Features

- Exam types: Normal / Assistant PSC, Prelims / Mains
- 12 subjects plus Random / Mixed, 3 difficulty levels, 1 to 20 questions per set
- Question language: Malayalam, English, or Malayalam with English key terms
- Per-question timer, explanations, option-wise notes, related practice questions
- **Revise tab**: mistakes are saved automatically and can be re-practised without any API call; bookmark any question
- **Progress tab**: accuracy by topic (weakest first), weak-area hints, backup and restore as a JSON file
- Avoids repeating your recent questions
- Optional password gate for public deployments

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

mkdir -p .streamlit
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# edit .streamlit/secrets.toml and paste your Gemini API key

streamlit run app.py
```

Get a free API key at <https://aistudio.google.com>. You can also skip the secrets
file and paste the key into the app's sidebar each time.

## Put it on GitHub

```bash
git init
git add .
git commit -m "My PSC app"
git branch -M main
git remote add origin https://github.com/<your-username>/<repo-name>.git
git push -u origin main
```

`.gitignore` already excludes `.streamlit/secrets.toml`. Run `git status` before
committing and confirm that file is **not** listed.

## Deploy free on Streamlit Community Cloud

1. Push the repo to GitHub.
2. Go to <https://share.streamlit.io>, click **New app**, pick your repo, branch `main`, main file `app.py`.
3. Open **Advanced settings → Secrets** and paste:
   ```toml
   GEMINI_API_KEY = "your-key"
   APP_PASSWORD = "choose-a-password"   # recommended, see below
   ```
4. Deploy.

## Things to know

- **Protect your API quota.** On a public link anyone can use your key. Set `APP_PASSWORD`, or keep the repo/app private.
- **Progress is per browser session.** Streamlit Cloud has no database, so refreshing the page clears it. Use *Progress → Download progress backup* and restore it next time.
- **Model name.** Set `GEMINI_MODEL` in secrets (or edit it in the sidebar) if the default is unavailable for your key.
- **AI questions can be wrong**, especially Current Affairs. Verify important facts against the official syllabus and standard textbooks.

## Project layout

```
app.py                         Streamlit UI
psc_core.py                    Prompt, Gemini call, validation, stats (no Streamlit dependency)
test_core.py                   Unit tests:  python -m unittest test_core
requirements.txt
.streamlit/config.toml         Theme
.streamlit/secrets.toml.example
```
