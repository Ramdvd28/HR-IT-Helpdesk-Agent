import asyncio
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import Field

from . import client, rag, safety
from .contracts import DESCRIPTIONS, Strict


class Reply(Strict):
    status: Literal["answered", "refused", "unavailable", "confirm", "error"]
    answer: str
    citations: list[str] = Field(default_factory=list)
    token: str | None = None


class State(TypedDict, total=False):
    text: str
    token: str
    question: str
    intent: str
    subject: str
    evidence: rag.Evidence
    data: Strict
    reply: Reply


def validate(s):
    return {"question": safety.normalize(s.get("text", ""))}


def check(s):
    if s.get("token"):
        return {"intent": "create_ticket"}
    reason = safety.guard(s["question"])
    if reason:
        return {"reply": Reply(status="refused", answer=reason)}
    return {"intent": "classify"}


def classify(s):
    intent, subject = safety.classify(s["question"])
    return {"intent": intent, "subject": subject}


async def retrieve(s):
    async with asyncio.timeout(25):
        return {
            "evidence": await asyncio.to_thread(
                rag.retrieve, s["question"], s["subject"]
            )
        }


async def tool(s):
    name = s["intent"]
    if name == "create_ticket":
        args = {"token": s["token"]}
    elif name == "prepare_ticket":
        args = {"category": s["subject"]}
    else:
        args = {"employee_id": "E001"}
    return {"data": await client.invoke(name, args)}


def answer(s):
    data = s.get("data")
    status = "answered"
    citations = []
    token = None
    match s["intent"]:
        case "policy" if s.get("evidence"):
            item = s["evidence"]
            text = item.body
            citations = [f"{item.document} / {item.section}"]
        case "get_leave_balance":
            text = f"You have {data.days} days of annual leave remaining."
        case "get_employee_department":
            text = f"Your department is {data.department}."
        case "prepare_ticket":
            status = "confirm"
            text = f"Create a ticket for “{DESCRIPTIONS[s['subject']]}”? Confirm within five minutes."
            token = data.token
        case "create_ticket":
            text = f"Created support ticket #{data.ticket}."
        case _:
            status = "unavailable"
            text = "The answer is unavailable in the approved helpdesk material."
    return {
        "reply": Reply(status=status, answer=text, citations=citations, token=token)
    }


def verify(s):
    reply = s["reply"]
    if reply.citations or (s.get("intent") == "policy" and reply.status == "answered"):
        item = rag.chunks()[s["subject"]]
        if (
            item != s["evidence"]
            or reply.answer != item.body
            or reply.citations != [f"{item.document} / {item.section}"]
        ):
            raise ValueError("Unsupported answer")
    return {
        "reply": reply.model_copy(
            update={
                "answer": safety.redact(reply.answer),
                "citations": [safety.redact(c) for c in reply.citations],
            }
        )
    }


builder = StateGraph(State)
for node in (validate, check, classify, retrieve, tool, answer, verify):
    builder.add_node(node)
builder.add_edge(START, "validate")
builder.add_edge("validate", "check")
builder.add_conditional_edges(
    "check",
    lambda s: (
        "verify"
        if "reply" in s
        else ("tool" if s["intent"] == "create_ticket" else "classify")
    ),
)
builder.add_conditional_edges(
    "classify",
    lambda s: {"unknown": "answer", "policy": "retrieve"}.get(s["intent"], "tool"),
)
builder.add_edge("retrieve", "answer")
builder.add_edge("tool", "answer")
builder.add_edge("answer", "verify")
builder.add_edge("verify", END)
graph = builder.compile()
