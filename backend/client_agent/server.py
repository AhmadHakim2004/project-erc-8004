# server.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from agent import run_agent

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class Message(BaseModel):
    message: str


def serialize_reply(result) -> str:
    if isinstance(result, str):
        return result

    for attr in ("message", "text", "content", "output"):
        value = getattr(result, attr, None)
        if isinstance(value, str):
            return value

    return str(result)

@app.post("/chat")
async def chat(body: Message):
    result = run_agent(body.message)
    return {"reply": serialize_reply(result)}
