# Voice-Bot (Mini Project)

Local voice chatbot using FastAPI (backend) + simple HTML/CSS/JS frontend.
Uses ChatGPT-5-nano via API key (store in backend/.env). No logs, no memory.

## Quick start
1. Open terminal in `voice-bot/backend`
2. Create & activate venv (see dev-commands.md)
3. Copy `.env.example` to `.env` and add OPENAI_API_KEY
4. Install:  pip install -r requirements.txt
5. Run backend:   uvicorn app.main:app --reload
6. Open `voice-bot/frontend/index.html` in Microsoft Edge (or run `python -m http.server 5500` and open the served page).
7. Allow microphone access. Press Space (or click mic) to speak.

## Notes
- The backend does not save any conversation history.
- Keep your `.env` secret and do not commit it.
