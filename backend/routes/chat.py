from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from pathlib import Path
from typing import Optional

from llm.engine import engine
from memory.store import memory_store
from memory.context import build_context

router = APIRouter()

SYSTEM_PROMPT = (
    Path(__file__).resolve().parent.parent / "prompts/system.txt"
).read_text(encoding="utf-8")


class ChatRequest(BaseModel):
    session_id: str
    message: str
    chat_id: Optional[str] = "default"


class ChatListRequest(BaseModel):
    session_id: str


@router.post("/chat")
def chat(req: ChatRequest):
    session_id = req.session_id
    chat_id = req.chat_id or "default"

    memory_store.add(session_id, chat_id, "user", req.message)

    messages = memory_store.get(session_id, chat_id)

    prompt = build_context(
        tokenizer=engine.tokenizer,
        system_prompt=SYSTEM_PROMPT,
        messages=messages
    )

    reply = ""
    for chunk in engine.stream_generate(prompt):
        reply += chunk

    if reply.strip():
        memory_store.add(session_id, chat_id, "assistant", reply.strip())

    return {"reply": reply.strip()}


@router.post("/chat/stream")
def chat_stream(req: ChatRequest):
    session_id = req.session_id
    chat_id = req.chat_id or "default"

    memory_store.add(session_id, chat_id, "user", req.message)

    messages = memory_store.get(session_id, chat_id)

    prompt = build_context(
        tokenizer=engine.tokenizer,
        system_prompt=SYSTEM_PROMPT,
        messages=messages
    )

    def event_stream():
        collected = ""
        completed = False

        try:
            for chunk in engine.stream_generate(prompt):
                collected += chunk
                yield chunk

            # If loop exits normally → generation finished
            completed = True

        except GeneratorExit:
            # client aborted connection
            completed = False
            raise

        finally:
            # Save ONLY if generation completed normally
            if completed and collected.strip():
                memory_store.add(session_id, chat_id, "assistant", collected.strip())

            yield "[[END]]"

    return StreamingResponse(event_stream(), media_type="text/plain")


@router.post("/chats")
def list_chats(req: ChatListRequest):
    return {"chats": memory_store.list_chats(req.session_id)}
