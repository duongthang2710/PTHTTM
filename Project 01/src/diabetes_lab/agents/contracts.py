"""Versioned messages exchanged by the hybrid MAS agents."""

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

MAS_VERSION = "3.0.0"


def new_request_id():
    return "req_" + uuid4().hex


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class AgentMessage(BaseModel):
    request_id: str
    agent: str
    status: Literal["ok", "error", "skipped", "degraded"] = "ok"
    payload: dict = Field(default_factory=dict)
    evidence: list[dict] = Field(default_factory=list)
    version: str = MAS_VERSION
    model_version: str | None = None
    error: dict | None = None
    elapsed_ms: float = 0.0

    def wire(self):
        return self.model_dump(exclude_none=True)
