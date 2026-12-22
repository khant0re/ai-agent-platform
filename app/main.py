from pathlib import Path
import asyncio
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app import data, agent

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Atlas | AI Analytics Agent", version="1.0.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
limit = asyncio.Semaphore(4)

class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=600)
    mode: Literal["demo", "llm"] = "demo"

@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")

@app.get("/api/health")
def health():
    return {"status":"ok", "llm_enabled":agent.llm_enabled(), "data":"synthetic", "transport":"MCP stdio"}

@app.get("/api/overview")
def overview():
    return {"summary":data.summary(), "monthly":data.monthly()["rows"], "products":data.ranking("product")["rows"], "regions":data.ranking("region")["rows"]}

@app.post("/api/ask")
async def ask(body: Ask):
    question = body.question.strip()
    if not question:
        raise HTTPException(422, "Enter a question.")
    try:
        async with asyncio.timeout(70):
            async with limit:
                return await agent.analyze(question, body.mode)
    except agent.AgentError as exc:
        raise HTTPException(400, str(exc)) from None
    except TimeoutError:
        raise HTTPException(504, "Analysis timed out.") from None
