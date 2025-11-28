# backend/app/main.py
import asyncio
from fastapi import FastAPI
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .llm_client import call_llm_once
from .config import HOST, PORT, TIMEOUT_SECONDS
from . import utils

app = FastAPI(title="VoiceBot Backend - FastAPI")

origins = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AskRequest(BaseModel):
    message: str

@app.post("/ask")
async def ask(req: AskRequest):
    user_text = utils.truncate_input(req.message)
    if not user_text:
        return JSONResponse(status_code=400, content=utils.format_error_response("Empty input"))

    try:
        reply = await asyncio.get_event_loop().run_in_executor(None, call_llm_once, user_text)
        if len(reply) > 2000:
            reply = reply[:2000] + "..."
        return {"reply": reply}
    except Exception as e:
        print("ASK HANDLER ERROR:", str(e))
        return JSONResponse(status_code=502, content=utils.format_error_response(str(e)))

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/stream")
async def stream(message: str):
    msg = utils.truncate_input(message)
    if not msg:
        return JSONResponse(status_code=400, content=utils.format_error_response("Empty message"))

    def event_generator(text: str):
        for i in range(0, len(text), 16):
            chunk = text[i:i+16]
            yield f"data: {chunk}\n\n"
            import time; time.sleep(0.02)
        yield "data: [DONE]\n\n"

    try:
        reply = await asyncio.get_event_loop().run_in_executor(None, call_llm_once, msg)
    except Exception as e:
        print("STREAM HANDLER ERROR:", str(e))
        async def err_gen():
            yield f"data: ERROR: {str(e)}\n\n"
        return StreamingResponse(err_gen(), media_type="text/event-stream")

    return StreamingResponse(event_generator(reply), media_type="text/event-stream")
