# backend/app/llm_client.py
import json
import httpx
from typing import Optional
from .config import OPENAI_API_KEY, MODEL_NAME, MAX_OUTPUT_TOKENS, TIMEOUT_SECONDS
from .utils import truncate_input

# Responses endpoint (adjust if your provider differs)
OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"

SYSTEM_PROMPT = (
    "You are a concise, helpful assistant. Answer in 1–3 short sentences. Use simple language. "
    "Do not assume any previous conversation context; each request is independent."
)

HEADERS = {
    "Authorization": f"Bearer {OPENAI_API_KEY}",
    "Content-Type": "application/json",
}

def call_llm_once(user_text: str) -> str:
    """
    Robust single-turn call to the Responses endpoint.
    """
    user_text = truncate_input(user_text)

    combined_input = SYSTEM_PROMPT + "\n\nUser: " + user_text

    payload = {
        "model": MODEL_NAME,
        "input": combined_input,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
    }

    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
            resp = client.post(OPENAI_RESPONSES_URL, headers=HEADERS, json=payload)
            resp.raise_for_status()
            data = resp.json()

            if "usage" in data:
                print("\n=== TOKEN USAGE ===")
                print("Input tokens:         ", data["usage"].get("input_tokens"))
                print("Output tokens:        ", data["usage"].get("output_tokens"))
                print("Reasoning tokens:     ", data["usage"].get("output_tokens_details", {}).get("reasoning_tokens"))
                print("Total tokens:         ", data["usage"].get("total_tokens"))
                print("====================\n")

            # DEBUG: show raw provider response (truncated) so we can adapt extraction
            try:
                    print("OPENAI RAW RESPONSE (truncated):", json.dumps(data, indent=2)[:4000])
            except Exception:
                print("OPENAI RAW RESPONSE (raw):", str(data)[:4000])
                # after `data = resp.json()` and after your debug print
                # if the response is incomplete because of max_output_tokens, retry once with higher budget
                if isinstance(data, dict) and data.get("status") == "incomplete":
                    reason = data.get("incomplete_details", {}).get("reason")
                if reason == "max_output_tokens":
                # retry once with larger budget (e.g., double)
                    payload["temperature"] = 0.2
                    new_payload = dict(payload)
                    new_payload["max_output_tokens"] = min(MAX_OUTPUT_TOKENS * 2, 1024)
                    with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
                        resp2 = client.post(OPENAI_RESPONSES_URL, headers=HEADERS, json=new_payload)
            try:
                resp2.raise_for_status()
                data = resp2.json()  # replace `data` with the fuller response
                print("RETRY WITH LARGER TOKENS - success")
            except Exception as exc:
                # keep original data if retry fails; we'll fall back to extraction
                print("RETRY FAILED:", getattr(exc, "response", exc))


    except httpx.HTTPStatusError as exc:
        body_text = exc.response.text if exc.response is not None else "<no body>"
        print("OPENAI ERROR BODY:", body_text)
        raise RuntimeError(f"OpenAI API error {exc.response.status_code}: {body_text}") from exc
    except Exception as exc:
        raise RuntimeError(f"Error calling OpenAI API: {str(exc)}") from exc

    # ---------- Robust extraction (replace previous extraction logic) ----------
    text_parts = []

    # First try the common Responses API shape:
    # data["output"] -> list of items -> item["content"] -> list of { "type": "...", "text": "..." }
    out = data.get("output") or data.get("outputs") or []
    if isinstance(out, dict):
        out = [out]

    if isinstance(out, list):
        for item in out:
            if not isinstance(item, dict):
                # skip non-dict items
                continue
            # content may be under 'content' or 'contents'
            content = item.get("content") or item.get("contents") or []
            if isinstance(content, list):
                for c in content:
                    if not isinstance(c, dict):
                        if isinstance(c, str):
                            text_parts.append(c)
                        continue
                    # prefer explicit output_text blocks
                    if c.get("type") == "output_text" and isinstance(c.get("text"), str):
                        text_parts.append(c.get("text"))
                    # some shapes use 'text' directly inside this dict
                    elif isinstance(c.get("text"), str):
                        text_parts.append(c.get("text"))
                    # some shapes use 'message' or 'content' nested
                    elif isinstance(c.get("message"), str):
                        text_parts.append(c.get("message"))

            # fallback: item may have top-level text-like keys
            for k in ("text", "output_text", "message", "content"):
                v = item.get(k)
                if isinstance(v, str) and v.strip():
                    text_parts.append(v.strip())

    # If nothing found so far, try a few other common places
    if not text_parts:
        # top-level shortcut
        for k in ("output_text", "result", "message", "content"):
            v = data.get(k)
            if isinstance(v, str) and v.strip():
                text_parts.append(v.strip())
                break
            if isinstance(v, list):
                for el in v:
                    if isinstance(el, str):
                        text_parts.append(el)

    # As last attempt, recursively find first non-id string value (avoid keys named 'id')
    if not text_parts:
        def find_first_text(obj):
            if isinstance(obj, str):
                return obj
            if isinstance(obj, dict):
                for key, val in obj.items():
                    if key.lower() == "id":
                        continue
                    res = find_first_text(val)
                    if res:
                        return res
            if isinstance(obj, list):
                for el in obj:
                    res = find_first_text(el)
                    if res:
                        return res
            return None
        candidate = find_first_text(data)
        if candidate and isinstance(candidate, str):
            text_parts.append(candidate)

    # Compose final reply text
    if text_parts:
        text = " ".join([t.strip() for t in text_parts if t and isinstance(t, str)])
    else:
        # nothing found — log raw response for debugging and return a short fallback
        try:
            raw = json.dumps(data)
        except Exception:
            raw = str(data)
        print("UNABLE TO EXTRACT TEXT FROM OPENAI RESPONSE; RAW (truncated):", raw[:2000])
        text = "[no text found in response]"

    return text.strip()
