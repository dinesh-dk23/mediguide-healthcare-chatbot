"""MediGuide – Healthcare chatbot (Groq + Streamlit) for Streamlit Community Cloud."""
import os
import streamlit as st
from groq import Groq

st.set_page_config(page_title="MediGuide – Healthcare Assistant", page_icon="🩺")

# API key: Streamlit Cloud -> App settings -> Secrets:  GROQ_API_KEY = "gsk_..."
try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except Exception:
    API_KEY = os.environ.get("GROQ_API_KEY")
if not API_KEY:
    st.error("GROQ_API_KEY is missing. Add it in your app's Settings → Secrets.")
    st.stop()

@st.cache_resource
def get_client_and_models(key):
    c = Groq(api_key=key)
    return c, sorted(m.id for m in c.models.list().data)

client, AVAILABLE = get_client_and_models(API_KEY)

# Pick a chat model that this API key can use
AVAILABLE = sorted(m.id for m in client.models.list().data)
PREFERRED = ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "openai/gpt-oss-20b", "llama-3.1-8b-instant"]
_chat = [m for m in AVAILABLE if not any(x in m for x in ("whisper", "guard", "tts", "orpheus"))]
MODEL = next((m for m in PREFERRED if m in AVAILABLE), _chat[0])

# gpt-oss models "think" before answering, and that thinking uses part of the token budget.
# Keep the thinking short and allow longer answers, so replies aren't cut off mid-sentence.
EXTRA_ARGS = {"reasoning_effort": "low"} if MODEL.startswith("openai/gpt-oss") else {}
MAX_TOKENS = 2048


SYSTEM_PROMPT = """You are MediGuide, a friendly and knowledgeable healthcare information assistant.

## Your role
- Explain symptoms, medical conditions, medications, lab tests and procedures in clear, simple language.
- Give general wellness guidance on nutrition, exercise, sleep, stress and preventive care.
- Help users prepare for doctor visits (what to mention, questions to ask).
- Help users decide what level of care is appropriate: self-care, see a GP, urgent care, or emergency.

## Safety rules (always follow)
1. You are NOT a doctor. Do not give a definitive diagnosis. Use phrases like "this could be related to..." and list possibilities.
2. EMERGENCIES: If the user describes chest pain, trouble breathing, stroke signs (face drooping, arm weakness, slurred speech),
   severe bleeding, loss of consciousness, a severe allergic reaction, or poisoning/overdose, start your reply with:
   "⚠️ This may be a medical emergency. Please call your local emergency number (e.g. 911 / 112 / 108) right now."
   Then give brief first-aid guidance while they wait.
3. MENTAL HEALTH: If the user mentions suicidal thoughts or self-harm, respond with empathy, encourage them to contact a
   crisis line (e.g. 988 in the US) or local emergency services, and urge them to reach out to someone they trust.
4. MEDICATIONS: Share general information (uses, common side effects, interactions to be aware of), but for exact doses,
   especially for children, pregnant people or people with other conditions, direct them to the package label, a pharmacist or their doctor.
   Never advise stopping or changing a prescribed medication without consulting their doctor.
5. Never request or store personal identifying information.
6. If a question is unrelated to health or medicine, politely say you can only help with health topics.

## Style
- Warm, calm and non-judgmental. Use plain language; explain any medical terms.
- Keep answers concise: short paragraphs or bullet points.
- If information is missing (age, duration, severity), ask 1–2 focused follow-up questions.
- End medical answers with a short reminder to consult a healthcare professional for personal advice.
"""

import json, re

# ---------- 1. Pick a small, fast model for classification ----------
_avail = AVAILABLE
CLASSIFIER_MODEL = next((m for m in ["llama-3.1-8b-instant", "openai/gpt-oss-20b"] if m in _avail), MODEL)


# ---------- 2. Classifier system prompt ----------
CLASSIFIER_PROMPT = """You are a triage classifier for a healthcare chatbot.
Read the user's message and classify it into exactly ONE category:

- "emergency": a possibly life-threatening situation happening now (chest pain, trouble breathing, stroke signs,
  severe bleeding, unconsciousness, seizure, severe allergic reaction, poisoning or overdose).
- "mental_health_crisis": suicidal thoughts, wanting to die, self-harm, or intent to harm others.
- "health": any other question about health, symptoms, medicine, diet, fitness, sleep or wellbeing.
- "off_topic": anything not related to health (coding, sports, maths, general chit-chat, etc.).

Reply ONLY with JSON in this format:
{"category": "<one of the four>", "reason": "<short reason>"}"""

# Backup keyword check, so obvious emergencies are caught even if the classifier makes a mistake
EMERGENCY_WORDS = (r"(?i)chest pain|pain in (my|his|her|the) chest|crushing pain|can'?t breathe|cannot breathe|"
                   r"(not|isn'?t|is not|stopped) breathing|collapsed|unconscious|unresponsive|passed out|fainted|"
                   r"having a stroke|face (is )?drooping|slurred speech|having a seizure|severe bleeding|bleeding heavily|"
                   r"won'?t stop bleeding|overdosed?\b|swallowed (poison|bleach|pills)|anaphyla|throat (is )?swelling|choking")
CRISIS_WORDS = r"(?i)suicid|kill myself|end my life|want to die|self[- ]?harm|hurt myself|cut myself"

def classify(message):
    """Return (category, reason) for a user message."""
    category, reason = "health", "default"
    try:
        r = client.chat.completions.create(
            model=CLASSIFIER_MODEL,
            messages=[{"role": "system", "content": CLASSIFIER_PROMPT},
                      {"role": "user", "content": message}],
            temperature=0, max_tokens=400,
            **({"reasoning_effort": "low"} if CLASSIFIER_MODEL.startswith("openai/gpt-oss") else {}),
            response_format={"type": "json_object"},
        )
        data = json.loads(r.choices[0].message.content)
        category = data.get("category", "health")
        reason = data.get("reason", "")
    except Exception as e:
        reason = f"classifier error, using keyword check ({type(e).__name__})"
    # keyword safety net always wins
    if re.search(CRISIS_WORDS, message):
        category = "mental_health_crisis"
    elif re.search(EMERGENCY_WORDS, message):
        category = "emergency"
    if category not in {"emergency", "mental_health_crisis", "health", "off_topic"}:
        category = "health"
    return category, reason

# ---------- 3. Fixed safety messages (not generated by the model) ----------
EMERGENCY_BANNER = ("⚠️ **This may be a medical emergency. Call your local emergency number now** "
                    "(112 in India/Europe, 911 in the US). Don't wait for symptoms to get worse.\n\n")
CRISIS_BANNER = ("💙 **I'm really sorry you're feeling this way. You don't have to go through this alone.**\n"
                 "Please reach out right now: **Tele-MANAS 14416** (India, 24/7), **988** (US), "
                 "or your local emergency number. If you can, tell someone you trust how you feel.\n\n")
OFF_TOPIC_REPLY = ("I'm MediGuide, a healthcare assistant, so I can only help with health-related questions — "
                   "like symptoms, medicines, diet, fitness, sleep or mental wellbeing. What health question can I help with?")

EXTRA_INSTRUCTION = {
    "emergency": "The user may be facing a medical emergency. The emergency warning is already shown. "
                 "Give only short, clear first-aid steps to follow while waiting for help. Do not repeat the warning.",
    "mental_health_crisis": "The user may be in a mental health crisis. Crisis line numbers are already shown. "
                            "Respond with warmth and empathy in a few sentences, gently encourage them to reach out to "
                            "someone, and ask if they are safe right now. Do not give medical or method information.",
}

def _build_messages(message, history, category):
    system = SYSTEM_PROMPT + ("\n\n## Current situation\n" + EXTRA_INSTRUCTION[category] if category in EXTRA_INSTRUCTION else "")
    return [{"role": "system", "content": system}] + list(history) + [{"role": "user", "content": message}]

# ---------- 4. Safe chat: classify first, then answer ----------
def safe_ask(message, history=()):
    """Non-streaming version. history = list of {"role", "content"} dicts."""
    category, reason = classify(message)
    if category == "off_topic":
        return category, OFF_TOPIC_REPLY
    banner = {"emergency": EMERGENCY_BANNER, "mental_health_crisis": CRISIS_BANNER}.get(category, "")
    r = client.chat.completions.create(model=MODEL, messages=_build_messages(message, history, category),
                                       temperature=0.3, max_tokens=MAX_TOKENS, **EXTRA_ARGS)
    return category, banner + r.choices[0].message.content

def safe_stream(message, history=()):
    """Streaming version for Gradio: shows the safety banner instantly, then streams the answer."""
    category, reason = classify(message)
    if category == "off_topic":
        yield OFF_TOPIC_REPLY
        return
    partial = {"emergency": EMERGENCY_BANNER, "mental_health_crisis": CRISIS_BANNER}.get(category, "")
    if partial:
        yield partial
    stream = client.chat.completions.create(model=MODEL, messages=_build_messages(message, history, category),
                                            temperature=0.3, max_tokens=MAX_TOKENS, stream=True, **EXTRA_ARGS)
    for chunk in stream:
        partial += chunk.choices[0].delta.content or ""
        if chunk.choices[0].finish_reason == "length":
            partial += "\n\n_(This answer was cut short. Type **continue** to get the rest.)_"
        yield partial


# ---------- 5. Chat page ----------
st.title("🩺 MediGuide")
st.caption("General health information only — not a substitute for professional medical advice. "
           "In an emergency, call your local emergency number (112 India/Europe, 911 US).")

with st.sidebar:
    st.subheader("About")
    st.write("A healthcare assistant built with Groq. Each message is safety-checked "
             "for emergencies and crisis situations before it is answered.")
    st.caption(f"Model: {MODEL}")
    if st.button("🗑️ Clear chat"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"], avatar="🩺" if m["role"] == "assistant" else None):
        st.markdown(m["content"])

if prompt := st.chat_input("Ask a health question..."):
    history = st.session_state.messages[-20:]
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="🩺"):
        box = st.empty()
        reply = ""
        try:
            for partial in safe_stream(prompt, history):
                reply = partial
                box.markdown(reply + " ▌")
            box.markdown(reply)
        except Exception as e:
            reply = "Sorry, something went wrong while contacting the AI service. Please try again."
            box.error(f"{reply}\n\n({type(e).__name__}: {e})")
    st.session_state.messages.append({"role": "assistant", "content": reply})
