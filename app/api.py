"""FastAPI: POST /research {topic} with X-User-Id header. Guardrails in, guardrails out, audit always."""
from __future__ import annotations

import os
from functools import lru_cache

from fastapi import FastAPI, Header
from pydantic import BaseModel, Field

from aicommon import AuditLogger, Guardrails, get_chat_model, get_settings

from .agent import build_agent
from .memory import get_memory
from .tools import TOOLS

app = FastAPI(title="Secure Research Platform")
rails = Guardrails(blocked_topics=["make a bomb", "malware", "credit card dump"])

if os.getenv("LOGFIRE_TOKEN"):
    import logfire
    logfire.configure(service_name="research-platform")
    logfire.instrument_fastapi(app)


class ResearchRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=1000)


@lru_cache
def agent():
    return build_agent(get_chat_model(), get_memory(), TOOLS)


@lru_cache
def audit():
    return AuditLogger(get_settings().audit_log_path)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/research")
def research(req: ResearchRequest, x_user_id: str = Header(default="anonymous")):
    inp = rails.check_input(req.topic)
    if not inp.allowed:
        audit().log(x_user_id, "research", decision="blocked", details={"violations": inp.violations})
        return {"blocked": True, "report": "This request isn't allowed.", "violations": inp.violations}
    state = agent().invoke({"user_id": x_user_id, "topic": inp.text})
    out = rails.check_output(state["report"])
    audit().log(x_user_id, "research", resource=inp.text, decision="answered",
                details={"sources": len(state.get("findings", [])), "revisions": state.get("revisions")})
    return {"blocked": False, "report": out.text, "sources": [f["url"] for f in state.get("findings", [])],
            "sub_questions": state.get("sub_questions", [])}
