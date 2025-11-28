# backend/app/utils.py
from typing import Dict

# Trim long user input to a safe length (characters)
MAX_INPUT_CHARS = 1000  # protects against huge pasted prompts

def truncate_input(text: str, max_chars: int = 1000) -> str:
    if not isinstance(text, str):
        return ""
    text = text.strip()
    if len(text) <= max_chars:
        return text
    head = text[:max_chars//2]
    tail = text[-(max_chars//2):]
    return head + "\n\n[...trimmed...]\n\n" + tail


def format_error_response(detail: str) -> Dict:
    return {"error": True, "detail": detail}
