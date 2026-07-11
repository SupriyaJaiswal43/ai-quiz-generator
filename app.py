import time
import random

import streamlit as st
from streamlit_autorefresh import st_autorefresh

from quiz_engine import generate_mcq

# ─────────────────────────────────────────────────────────────────────────
# Page config + styling
# ─────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Quiz Generator & Evaluator",
    page_icon="🧠",
    layout="centered",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #0f172a; color: #e2e8f0; }
    div[data-testid="stMetricValue"] { color: #e2e8f0; }
    .quiz-question {
        font-size: 1.35rem;
        font-weight: 700;
        margin: 0.75rem 0 1.25rem 0;
        color: #f8fafc;
    }
    .quiz-tag {
        display: inline-block;
        background: #1e293b;
        color: #93c5fd;
        border-radius: 999px;
        padding: 3px 12px;
        font-size: 0.78rem;
        margin-right: 6px;
    }
    .timer-badge {
        float: right;
        font-weight: 700;
        color: #fbbf24;
    }
    .explanation-box {
        background: #111827;
        border-left: 4px solid #6366f1;
        padding: 12px 16px;
        border-radius: 8px;
        margin-top: 10px;
        color: #cbd5e1;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SUBJECTS = ["General", "Science", "History", "Programming", "AI", "Python",
            "Java", "SQL", "Banking", "Finance", "GK", "Sports", "Maths"]
DIFFICULTIES = ["Easy", "Medium", "Hard"]
TIMER_OPTIONS = {"No timer": 0, "30s": 30, "60s": 60, "90s": 90}
LETTERS = ["A", "B", "C", "D"]

# ─────────────────────────────────────────────────────────────────────────
# Session state
# ─────────────────────────────────────────────────────────────────────────
defaults = {
    "question": None,       # current MCQ dict
    "answered": False,
    "selected": None,
    "hint_shown": False,
    "deadline": None,       # epoch seconds when timer runs out
    "score": 0,
    "streak": 0,
    "best_streak": 0,
    "history": [],          # list of {question, subject, difficulty, correct}
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


def reset_for_new_question():
    st.session_state.question = None
    st.session_state.answered = False
    st.session_state.selected = None
    st.session_state.hint_shown = False
    st.session_state.deadline = None


def ask_question(topic, subject, difficulty, timer_seconds):
    with st.spinner("AI is writing your question…"):
        try:
            q = generate_mcq(topic, subject, difficulty)
        except Exception as e:
            st.error(f"Couldn't generate a question: {e}")
            return
    st.session_state.question = q
    st.session_state.subject = subject
    st.session_state.difficulty = difficulty
    st.session_state.answered = False
    st.session_state.selected = None
    st.session_state.hint_shown = False
    st.session_state.deadline = (time.time() + timer_seconds) if timer_seconds else None


def submit_answer(letter, options, correct_answer):
    st.session_state.selected = letter
    st.session_state.answered = True
    idx = LETTERS.index(letter)
    is_correct = options[idx] == correct_answer
    if is_correct:
        st.session_state.score += 10
        st.session_state.streak += 1
        st.session_state.best_streak = max(st.session_state.best_streak, st.session_state.streak)
    else:
        st.session_state.streak = 0
    st.session_state.history.append({
        "question": st.session_state.question["question"],
        "subject": st.session_state.subject,
        "difficulty": st.session_state.difficulty,
        "correct": is_correct,
    })


# ─────────────────────────────────────────────────────────────────────────
# Sidebar — controls + scoreboard
# ─────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Quiz Settings")
    subject = st.selectbox("Subject", SUBJECTS)
    difficulty = st.selectbox("Difficulty", DIFFICULTIES, index=1)
    timer_label = st.selectbox("Timer", list(TIMER_OPTIONS.keys()), index=2)
    timer_seconds = TIMER_OPTIONS[timer_label]

    st.divider()
    st.header("📊 Scoreboard")
    total = len(st.session_state.history)
    correct = sum(1 for h in st.session_state.history if h["correct"])
    accuracy = f"{(correct / total * 100):.0f}%" if total else "—"

    c1, c2 = st.columns(2)
    c1.metric("Score", st.session_state.score)
    c2.metric("Accuracy", accuracy)
    c3, c4 = st.columns(2)
    c3.metric("Streak", st.session_state.streak)
    c4.metric("Best streak", st.session_state.best_streak)

    if st.session_state.history:
        with st.expander(f"History ({total} questions)"):
            for i, h in enumerate(reversed(st.session_state.history), 1):
                icon = "✅" if h["correct"] else "❌"
                st.markdown(f"{icon} **{h['subject']}** · {h['difficulty']} — {h['question']}")

    if st.button("🔄 Reset scoreboard", use_container_width=True):
        st.session_state.score = 0
        st.session_state.streak = 0
        st.session_state.best_streak = 0
        st.session_state.history = []
        st.rerun()

# ─────────────────────────────────────────────────────────────────────────
# Main area
# ─────────────────────────────────────────────────────────────────────────
st.title("🧠 AI Quiz Generator & Evaluator")
st.caption("Ask about anything — the AI builds a 4-option question, grades your answer, and explains why.")

topic = st.text_input(
    "What do you want to be quizzed on?",
    placeholder="e.g. Newton's laws, SQL joins, capital of Japan, Python decorators…",
)

col_a, col_b = st.columns([1, 1])
with col_a:
    generate_clicked = st.button("🎲 Generate Question", type="primary", use_container_width=True)
with col_b:
    next_clicked = st.button("➡️ New Question (keep topic)", use_container_width=True)

if generate_clicked:
    if not topic.strip():
        st.warning("Type a topic first.")
    else:
        reset_for_new_question()
        ask_question(topic, subject, difficulty, timer_seconds)

if next_clicked and topic.strip():
    reset_for_new_question()
    ask_question(topic, subject, difficulty, timer_seconds)

q = st.session_state.question

if q:
    # Live countdown
    time_up = False
    if st.session_state.deadline and not st.session_state.answered:
        st_autorefresh(interval=1000, key="quiz_timer")
        remaining = int(st.session_state.deadline - time.time())
        if remaining <= 0:
            time_up = True
            remaining = 0
        st.markdown(
            f'<span class="quiz-tag">{st.session_state.subject}</span>'
            f'<span class="quiz-tag">{st.session_state.difficulty}</span>'
            f'<span class="timer-badge">⏱ {remaining}s</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<span class="quiz-tag">{st.session_state.subject}</span>'
            f'<span class="quiz-tag">{st.session_state.difficulty}</span>',
            unsafe_allow_html=True,
        )

    st.markdown(f'<div class="quiz-question">{q["question"]}</div>', unsafe_allow_html=True)

    if time_up and not st.session_state.answered:
        st.session_state.answered = True
        st.session_state.selected = None
        st.session_state.streak = 0
        st.session_state.history.append({
            "question": q["question"],
            "subject": st.session_state.subject,
            "difficulty": st.session_state.difficulty,
            "correct": False,
        })
        st.warning("⏰ Time's up!")

    cols = st.columns(2)
    for i, opt in enumerate(q["options"]):
        letter = LETTERS[i]
        col = cols[i % 2]
        disabled = st.session_state.answered

        label = f"**{letter}.** {opt}"
        button_type = "secondary"
        if st.session_state.answered:
            if opt == q["correctAnswer"]:
                label = f"✅ **{letter}.** {opt}"
            elif letter == st.session_state.selected:
                label = f"❌ **{letter}.** {opt}"

        if col.button(label, key=f"opt_{letter}_{id(q)}", disabled=disabled, use_container_width=True):
            submit_answer(letter, q["options"], q["correctAnswer"])
            st.rerun()

    # Hint
    if not st.session_state.answered:
        if st.button("💡 Show hint"):
            st.session_state.hint_shown = True
        if st.session_state.hint_shown:
            st.info(f"Hint: {q.get('hint', 'No hint available for this question.')}")

    # Result + explanation
    if st.session_state.answered:
        is_correct = (
            st.session_state.selected is not None
            and q["options"][LETTERS.index(st.session_state.selected)] == q["correctAnswer"]
        )
        if is_correct:
            st.success("✅ Correct! +10 points")
        elif st.session_state.selected is not None:
            st.error(f"❌ Incorrect — correct answer: **{q['correctAnswer']}**")
        st.markdown(f'<div class="explanation-box">{q["explanation"]}</div>', unsafe_allow_html=True)

        if st.button("Next Question →", type="primary"):
            reset_for_new_question()
            ask_question(topic, subject, difficulty, timer_seconds)
            st.rerun()
else:
    st.info("👆 Type a topic above and click **Generate Question** to start.")
