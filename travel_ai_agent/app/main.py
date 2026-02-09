"""
FastAPI entry point for the AI Travel Planner.
Serves a simple chat UI and /api/chat for the orchestrator.
Run with: python -m app.main  or  python app/main.py
"""
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.ui.ui import get_html
from app.agents.orchestrator import process_message


app = FastAPI(
    title="AI Travel Planner",
    description="Multi-agent travel recommendation system",
    version="1.0.0",
)


class ChatRequest(BaseModel):
    """Request body for /api/chat."""

    message: str
    session_id: str = "default"


class ChatResponse(BaseModel):
    """Response from /api/chat."""

    response: str
    ready: bool
    recommendations: list[dict]
    summary: str | None


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    """Serve the chat UI (HTML + Tailwind)."""
    return get_html()


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    """
    Process a user message through the multi-agent pipeline.
    Returns assistant response and, when ready, structured recommendations.
    """
    try:
        result = process_message(req.message, session_id=req.session_id)
        return ChatResponse(
            response=result["response"],
            ready=result["ready"],
            recommendations=result.get("recommendations") or [],
            summary=result.get("summary"),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def main() -> None:
    """Run the server. Use: python -m app.main"""
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    main()
