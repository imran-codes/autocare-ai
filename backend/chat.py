"""Server-side proxy from the web UI to the CX Agent Studio (CES) runSession API."""
import os
import re
from typing import Annotated
import google.auth
import httpx
from google.auth.transport.requests import Request as AuthRequest
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

SESSION_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")

class ChatIn(BaseModel):
    session_id: Annotated[str, Field(pattern=SESSION_ID.pattern)]
    message: str = Field(min_length=1, max_length=1000)

def _settings():
    project = os.environ["CES_PROJECT"]
    location = os.getenv("CES_LOCATION", "us")
    app_id = os.environ["CES_APP_ID"]
    host = "ces.googleapis.com" if location == "global" else f"ces.{location}.rep.googleapis.com"
    return host, f"projects/{project}/locations/{location}/apps/{app_id}"

_credentials = None

def _token():
    global _credentials
    if _credentials is None:
        _credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    if not _credentials.valid:
        _credentials.refresh(AuthRequest())
    return _credentials.token

def create_router(client_factory=httpx.Client):
    router = APIRouter()

    @router.post("/chat")
    def chat(body: ChatIn):
        try:
            host, app_name = _settings()
        except KeyError as exc:
            raise HTTPException(503, f"Missing setting {exc.args[0]}")
        session = f"{app_name}/sessions/{body.session_id}"
        payload = {"config": {"session": session, "timeZone": "Europe/London",
                              "excludeDiagnosticInfo": True},
                   "inputs": [{"text": body.message}]}
        try:
            with client_factory(timeout=60) as client:
                resp = client.post(f"https://{host}/v1beta/{session}:runSession", json=payload,
                                   headers={"Authorization": f"Bearer {_token()}"})
        except httpx.HTTPError:
            raise HTTPException(502, "Agent service unreachable")
        if resp.status_code != 200:
            raise HTTPException(502, f"Agent service error ({resp.status_code})")
        outputs = resp.json().get("outputs", [])
        reply = " ".join(o["text"].strip() for o in outputs if o.get("text")).strip()
        ended = any("endSession" in o for o in outputs)
        return {"reply": reply or "Sorry, I didn't catch that.", "ended": ended}

    return router
