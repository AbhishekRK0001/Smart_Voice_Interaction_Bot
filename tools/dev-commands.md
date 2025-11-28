# Dev commands (run from voice-bot/backend with venv active)

# 1. Activate venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Windows cmd:
.\.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 2. Install deps
pip install -r requirements.txt

# 3. Run backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# 4. Serve frontend quickly (optional) from frontend folder:
# from voice-bot/frontend
# Python 3
python -m http.server 5500
# then open http://127.0.0.1:5500 in Edge

# 5. Run tests (from backend folder)
pytest -q
