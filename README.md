# 🩺 MediGuide – Healthcare Chatbot (Groq)

A healthcare information chatbot built with a **system prompt + user prompt** design on [Groq](https://groq.com)'s fast LLM API, with a safety check that catches emergencies and mental-health crises before the bot answers.

> ⚠️ MediGuide gives general health information only. It is **not** a substitute for professional medical advice, diagnosis or treatment. In an emergency, call your local emergency number (112 in India/Europe, 911 in the US).

## Features

- **System prompt** that defines the bot's role, safety rules and tone
- **Multi-turn memory**, so follow-up questions make sense
- **Safety check**: a small, fast model sorts every message into one of four categories, with a keyword backup:

  | Category | What the bot does |
  |---|---|
  | 🚨 Emergency | Fixed warning to call emergency services, then short first-aid steps |
  | 💙 Mental health crisis | Fixed crisis line numbers (Tele-MANAS 14416, 988), then a supportive reply |
  | ✅ Health | Normal answer |
  | 🚫 Off-topic | Polite reply that it only handles health questions |

- **Automatic model selection** from the models your Groq API key can use
- Test suite for the safety rules
- Two web interfaces: **Gradio** (in Colab) and **Streamlit** (deployable for free)

## Files

| File | What it is |
|---|---|
| `Healthcare_Chatbot_Groq.ipynb` | Google Colab notebook: build, test and chat with the bot step by step |
| `streamlit_app.py` | Streamlit web app version for deployment |
| `requirements.txt` | Python packages for the Streamlit app |

## Run in Google Colab

1. Open `Healthcare_Chatbot_Groq.ipynb` in [Google Colab](https://colab.research.google.com) (File → Open notebook → GitHub).
2. Get a free API key at [console.groq.com/keys](https://console.groq.com/keys).
3. In Colab, click the 🔑 **Secrets** icon, add `GROQ_API_KEY`, and turn on *Notebook access*.
4. Run the cells top to bottom.

## Deploy for free on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **Create app**, choose this repository, branch `main`, main file `streamlit_app.py`.
3. Under **Advanced settings → Secrets**, add:
   ```toml
   GROQ_API_KEY = "gsk_your_key_here"
   ```
4. Click **Deploy**.

## Run locally

```bash
pip install -r requirements.txt
mkdir -p .streamlit && echo 'GROQ_API_KEY = "gsk_your_key_here"' > .streamlit/secrets.toml
streamlit run streamlit_app.py
```

Never commit your API key. `.streamlit/secrets.toml` is already listed in `.gitignore`.

## Tech stack

Python · Groq API · Streamlit · Gradio · Google Colab
