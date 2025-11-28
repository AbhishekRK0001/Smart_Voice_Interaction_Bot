# backend/app/config.py
import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("Missing OPENAI_API_KEY in backend/.env")

# Controls & defaults
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-5-nano")
try:
    MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", 120))
except ValueError:
    MAX_OUTPUT_TOKENS = 120

try:
    TIMEOUT_SECONDS = int(os.getenv("TIMEOUT_SECONDS", 15))
except ValueError:
    TIMEOUT_SECONDS = 15

# Server run config (used in README run command)
HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
PORT = int(os.getenv("BACKEND_PORT", 8000))
