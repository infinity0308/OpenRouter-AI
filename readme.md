# AI Chat — Django + OpenRouter

A clean, self-hosted chat interface built with Django that connects to **any AI model on OpenRouter** — including Claude Opus, GPT-4o, Llama, DeepSeek, and hundreds of free-tier models.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![Django](https://img.shields.io/badge/Django-4.2%2B-green?logo=django)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ✨ Features

- **Any OpenRouter model** — switch between paid and free models from the settings page, no code changes needed
- **Free tier support** — works with `:free` models like `openrouter/free`, `openai/gpt-oss-120b:free`, `nvidia/nemotron-3-super-120b-a12b:free`
- **Persistent chat history** — all conversations saved to a local SQLite database
- **Markdown rendering** — full markdown with syntax-highlighted code blocks and one-click copy buttons
- **Extended reasoning** — collapsible reasoning traces for models that support chain-of-thought (Claude, DeepSeek R1, etc.), preserved across turns
- **System prompt** — set a global system prompt from settings, applied to every conversation
- **Model library** — add, manage, and switch AI models entirely from the UI
- **ChatGPT-style UI** — clean light-mode interface with a conversation sidebar
- **Rename & delete conversations** — click the title to rename, hover to delete

---

## 🚀 Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/ai-chat-django.git
cd OpenRouter-AI
```

### 2. Create a virtual environment

```bash
python -m venv env

# Windows
env\Scripts\activate

# macOS / Linux
source env/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run migrations

```bash
python manage.py migrate
```

This creates `db.sqlite3` with all tables and seeds a default set of AI models.

### 5. Start the server

```bash
python manage.py runserver
```

Open **http://127.0.0.1:8000** in your browser.

### 6. Add your API key

1. Click **Settings & API Key** in the sidebar
2. Paste your OpenRouter key — get one free at [openrouter.ai/keys](https://openrouter.ai/keys)
3. Select an active model
4. Click **Save settings**

---

## 🔑 Getting an OpenRouter API Key

1. Sign up at [openrouter.ai](https://openrouter.ai)
2. Go to [openrouter.ai/keys](https://openrouter.ai/keys) and create a key
3. For free models, go to [openrouter.ai/settings/privacy](https://openrouter.ai/settings/privacy) and enable:
   - ✅ Enable free endpoints that may train on inputs
   - ✅ Enable free endpoints that may publish prompts
   - ❌ ZDR Endpoints Only → must be **OFF**

> **Best free option:** Use `openrouter/free` as your model — it auto-routes to whichever free model has capacity, so you never hit a 404 or rate limit.

---

## 🤖 Recommended Models

### Free (no credits needed)

| Display Name | Model String |
|---|---|
| OpenRouter Auto ⭐ | `openrouter/free` |
| NVIDIA Nemotron 3 Super | `nvidia/nemotron-3-super-120b-a12b:free` |
| GPT-OSS 120B | `openai/gpt-oss-120b:free` |
| Llama 3.3 70B | `meta-llama/llama-3.3-70b-instruct:free` |
| StepFun Step 3.5 Flash | `stepfun/step-3.5-flash:free` |
| Arcee Trinity Large | `arcee-ai/trinity-large-preview:free` |

> Free model availability changes often. If a model returns a 404, switch to `openrouter/free` or check [openrouter.ai/collections/free-models](https://openrouter.ai/collections/free-models) for the current list.

### Paid (requires OpenRouter credits)

| Display Name | Model String |
|---|---|
| Claude Opus 4.6 | `anthropic/claude-opus-4.6` |
| Claude Sonnet 4.5 | `anthropic/claude-sonnet-4-5` |
| GPT-4o | `openai/gpt-4o` |
| DeepSeek R1 | `deepseek/deepseek-r1` |

Browse all 200+ models at [openrouter.ai/models](https://openrouter.ai/models).

---

## 🗂 Project Structure

```
ai-chat-django/
├── manage.py
├── requirements.txt
├── db.sqlite3               # created on first migrate (gitignore this)
│
├── opus_chat/               # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
└── chat/                    # Main Django app
    ├── models.py            # AIModel, APISettings, Conversation, Message
    ├── views.py             # All views + OpenRouter API integration
    ├── urls.py
    ├── migrations/
    └── templates/chat/
        ├── chat.html        # Chat UI — markdown, syntax highlighting, reasoning traces
        └── settings.html    # Settings — API key, model library, system prompt
```

---

## ⚙️ Settings

All configuration lives in the **Settings UI** at `/settings/` — no `.env` file needed.

| Setting | Description |
|---|---|
| **API Key** | Your OpenRouter secret key, stored in the local DB |
| **Active Model** | The model used for all new messages |
| **System Prompt** | Instructions prepended as a system message to every conversation |
| **Extended Reasoning** | Toggle chain-of-thought; auto-disabled for models that don't support it |
| **Model Library** | Add any OpenRouter model string, set notes, mark default |

---

## 🏗 How It Works

1. User sends a message → saved to `Message` table in SQLite
2. Full conversation history is fetched, with `reasoning_details` preserved for supported models
3. System prompt (if set) is prepended as `{"role": "system", ...}`
4. Request sent to OpenRouter at `https://openrouter.ai/api/v1/chat/completions` with required `HTTP-Referer` and `X-Title` headers
5. Response + reasoning trace saved to DB, returned to the frontend as JSON
6. Frontend renders markdown via `marked.js` with syntax highlighting from `highlight.js`

---

## 🔧 Development Tips

**Reset the database:**
```bash
rm db.sqlite3 && python manage.py migrate
```

**Run on a different port:**
```bash
python manage.py runserver 8080
```

**Django shell:**
```bash
python manage.py shell
```

---

## 🚢 Production Deployment

For a public deployment, update `opus_chat/settings.py`:

```python
SECRET_KEY = 'your-strong-random-secret-key'
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com']

# Recommended: switch to PostgreSQL
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'aichat',
        'USER': 'postgres',
        'PASSWORD': 'yourpassword',
        'HOST': 'localhost',
    }
}
```

Then collect static files and serve with gunicorn + nginx:

```bash
pip install gunicorn
python manage.py collectstatic
gunicorn opus_chat.wsgi:application --bind 0.0.0.0:8000
```

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-feature`
3. Make your changes and commit: `git commit -m 'Add your feature'`
4. Push and open a Pull Request

Please keep PRs focused. Bug fixes, new model defaults, and UI improvements are all appreciated.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

You're free to use, modify, and distribute this project commercially or personally.

---

## 🙏 Acknowledgements

- [OpenRouter](https://openrouter.ai) — unified API for 200+ AI models, with a generous free tier
- [marked.js](https://marked.js.org) — fast markdown parsing in the browser
- [highlight.js](https://highlightjs.org) — syntax highlighting for 190+ languages
- [Django](https://djangoproject.com) — the web framework for perfectionists with deadlines
