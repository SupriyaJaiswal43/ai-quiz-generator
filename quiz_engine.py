"""
AI quiz generation logic — talks to Groq's free, OpenAI-compatible API.
Kept separate from app.py so the AI logic can be unit-tested or swapped
out independently of the Streamlit UI.
"""

import re
import json
import random

import streamlit as st
from openai import OpenAI

SYSTEM_PROMPT = """You are an AI Quiz Generator.

When the user gives you a topic or question:
1. Generate exactly four multiple-choice options.
2. Only one option must be correct.
3. The other three must be realistic, plausible distractors (not obviously wrong).
4. Match the question's difficulty to what the user specifies.
5. Keep the question and options concise (options under 12 words each).
6. Also produce a short 1-2 sentence explanation of why the correct answer is right.
7. Also produce one short hint (max 12 words) that nudges toward the answer
   WITHOUT revealing it.
8. Respond with STRICT JSON ONLY, no markdown fences, no extra text, in exactly this shape:

{
  "question": "string",
  "options": ["optionA", "optionB", "optionC", "optionD"],
  "correctAnswer": "string (must exactly match one of the options)",
  "explanation": "string",
  "hint": "string"
}
"""


@st.cache_resource
def _get_client() -> OpenAI:
    api_key = st.secrets.get("GROQ_API_KEY", "")
    if not api_key or api_key.startswith("gsk_xxxx"):
        st.error(
            "GROQ_API_KEY is missing. Add it in `.streamlit/secrets.toml` locally, "
            "or under **Settings → Secrets** if this app is deployed on Streamlit "
            "Community Cloud. Get a free key (no credit card) at "
            "https://console.groq.com/keys"
        )
        st.stop()
    return OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")


def _model_name() -> str:
    return st.secrets.get("GROQ_MODEL", "llama-3.3-70b-versatile")


def _extract_json(raw: str) -> dict:
    """Strip stray ```json fences some open-source models add despite
    instructions not to, then parse."""
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


def generate_mcq(topic: str, subject: str, difficulty: str) -> dict:
    """Generate one MCQ. Returns dict with question, options (shuffled),
    correctAnswer, explanation, hint."""
    client = _get_client()

    user_prompt = (
        f"Topic/Question: {topic}\n"
        f"Subject: {subject}\n"
        f"Difficulty: {difficulty}\n"
        f"Generate one multiple-choice question following the rules."
    )

    response = client.chat.completions.create(
        model=_model_name(),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.7,
        response_format={"type": "json_object"},
    )

    data = _extract_json(response.choices[0].message.content)

    if len(data.get("options", [])) != 4 or data.get("correctAnswer") not in data["options"]:
        raise ValueError("Malformed MCQ returned by the model — please try again.")

    options = data["options"][:]
    random.shuffle(options)
    data["options"] = options

    return data
