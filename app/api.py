import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from .contracts import Confirmation, Strict
from .graph import Reply, graph
from .rag import model
from .speech import router, voice_ready

app = FastAPI(title="Helpdesk Agent AI")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


class Chat(Strict):
    text: str = Field(min_length=1, max_length=320, pattern=r"\S")


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {
            "status": "refused",
            "answer": "Check the request format and length.",
            "citations": [],
        },
        422,
    )


@app.get("/")
def home():
    return FileResponse("web/index.html")


@app.get("/health")
def health():
    return {"mode": model(), "status": "running", "local_voice": voice_ready()}


async def run(payload):
    try:
        return (await graph.ainvoke(payload))["reply"]
    except Exception as exc:
        logging.getLogger(__name__).warning("Helpdesk failed (%s)", type(exc).__name__)
        return JSONResponse(
            {
                "status": "error",
                "answer": (
                    "Confirmation failed or expired. Check with IT before retrying a ticket."
                    if "token" in payload
                    else "The helpdesk service is temporarily unavailable. Please try again shortly."
                ),
                "citations": [],
            },
            503,
        )


@app.post("/chat", response_model=Reply)
async def chat(request: Chat):
    return await run({"text": request.text})


@app.post("/confirm", response_model=Reply)
async def confirm(request: Confirmation):
    return await run({"token": request.token})


app.mount("/static", StaticFiles(directory="web"), name="static")

app.include_router(router)
