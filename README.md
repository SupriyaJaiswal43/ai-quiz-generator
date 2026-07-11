# AI Quiz Generator — Streamlit Edition

A polished, single-app version of the quiz generator: subject/difficulty
selection, a live countdown timer, hints, streaks, a running scoreboard,
and question history — all in one Streamlit app, powered by Groq's free
API.

## Files

```
streamlit_app/
├── app.py                        # UI + app logic (all screens/state)
├── quiz_engine.py                 # AI call to Groq (MCQ generation)
├── requirements.txt
└── .streamlit/
    └── secrets.toml.example       # copy to secrets.toml and fill in your key
```

## Run locally

```bash
cd streamlit_app
python -m venv venv
venv\Scripts\Activate.ps1        # Windows PowerShell
# source venv/bin/activate       # macOS/Linux

pip install -r requirements.txt

# set up your key
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
# edit .streamlit/secrets.toml and paste your free Groq key
# (get one, no credit card, at https://console.groq.com/keys)

streamlit run app.py
```

It'll open at `http://localhost:8501`.

## Deploy for free on Streamlit Community Cloud

This is the easiest way to get a public link to share.

1. **Push this folder to GitHub.**
   The simplest layout: put `app.py`, `quiz_engine.py`, and
   `requirements.txt` at the **root** of a new GitHub repo (Streamlit
   Cloud needs `app.py` reachable — either at repo root, or you set the
   "Main file path" to `streamlit_app/app.py` if you keep the folder
   structure as-is).

   ```bash
   cd streamlit_app
   git init
   git add app.py quiz_engine.py requirements.txt
   git commit -m "AI quiz generator - streamlit app"
   git branch -M main
   git remote add origin https://github.com/<your-username>/ai-quiz-generator.git
   git push -u origin main
   ```

   **Do NOT commit `.streamlit/secrets.toml`** — it has your real API key.
   Only commit `secrets.toml.example`. If you're using Git for the first
   time, add a `.gitignore` with:
   ```
   .streamlit/secrets.toml
   venv/
   __pycache__/
   ```

2. **Go to https://share.streamlit.io** and sign in with GitHub.

3. Click **"New app"** → pick your repo, branch (`main`), and main file
   path (`app.py`, or `streamlit_app/app.py` depending on your layout).

4. Before/after deploying, open **Settings → Secrets** on the app's
   dashboard and paste:
   ```toml
   GROQ_API_KEY = "gsk_your_real_key_here"
   GROQ_MODEL = "llama-3.3-70b-versatile"
   ```
   This is the cloud equivalent of your local `secrets.toml` — the app
   reads from `st.secrets` either way, so no code changes needed.

5. Click **Deploy**. You'll get a public URL like
   `https://your-app-name.streamlit.app` you can share with anyone.

## What makes this version "more advanced" than a bare MVP

- **Session-based state machine** (`st.session_state`) driving the whole
  quiz flow — question → answer → feedback → next, with no page reloads
  needed for the answer flow.
- **Live countdown timer** using `streamlit-autorefresh`, with automatic
  "time's up" handling that still logs the attempt as incorrect.
- **Streaks** (current + best) in addition to raw score, which rewards
  consecutive correct answers — a small gamification touch.
- **Per-session history log** with subject/difficulty tags so you can see
  what you got wrong and where.
- **AI generates the hint up front** (in the same call as the question),
  instead of a second API round-trip when the hint button is clicked —
  saves a request and keeps the free-tier rate limit budget healthier.
- **Defensive JSON parsing** (`_extract_json` in `quiz_engine.py`) that
  strips stray code fences some open-source models add despite being told
  not to — avoids random crashes on a valid-but-slightly-malformed
  response.

## Note on persistence

Session state (score, history) resets if the browser tab is closed or the
Streamlit Cloud app goes to sleep from inactivity — it's per-session, not
a shared/global leaderboard. For a real cross-user leaderboard, the next
step is wiring in a lightweight external store (e.g. a free Supabase
Postgres table, or even a Google Sheet via `gspread`) and writing
score rows to it in `submit_answer()`.
