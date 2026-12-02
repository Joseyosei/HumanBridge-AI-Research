"""Private pilot token API; keep it behind SSO or equivalent access control."""
import asyncio
from datetime import timedelta
import hmac
import importlib.util
import ipaddress
import os
import threading
import time
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StrictBool
from livekit.api import AccessToken, VideoGrants, RoomAgentDispatch, RoomConfiguration
from live.config import personaplex_url_is_valid, proxy_auth_is_configured
from live.events import EventSourceError, search_events

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env.live")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock = threading.Lock()
issued_until = 0.0
REQUIRED = (
    "LIVEKIT_URL",
    "LIVEKIT_API_KEY",
    "LIVEKIT_API_SECRET",
    "PERSONAPLEX_URL",
    "TAVUS_API_KEY",
    "TAVUS_FACE_ID",
)

def configured():
    return (os.getenv("HB_ENABLE_LIVE_DEMO") == "yes"
            and all(os.getenv(k) for k in REQUIRED)
            and personaplex_url_is_valid()
            and proxy_auth_is_configured())

class Join(BaseModel):
    consent: StrictBool
    adult: StrictBool

class EventSearch(BaseModel):
    keyword: str
    city: str
    countryCode: str

@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(self)"
    response.headers["X-Frame-Options"] = "DENY"
    return response

@app.get("/api/status")
@app.get("/status")  # Vercel may strip the /api prefix for api/index.py.
def status():
    return {"configured": configured(), "mode": "supervised-fictional-demonstration", "maxSeconds": 180}

@app.post("/api/join")
@app.post("/join")  # Vercel may strip the /api prefix for api/index.py.
def join(data: Join):
    global issued_until
    if not configured():
        raise HTTPException(503, "Live inference is not configured.")
    if not data.consent or not data.adult:
        raise HTTPException(403, "Adult fictional-demo consent is required.")
    with lock:
        now = time.monotonic()
        if now < issued_until:
            raise HTTPException(429, "One demonstration per three-minute window. Try again after it ends.")
        room = "hb-" + uuid4().hex
        token = (AccessToken().with_identity("visitor-" + uuid4().hex)
                 .with_ttl(timedelta(minutes=2))
                 .with_grants(VideoGrants(room_join=True, room=room, can_publish=True,
                                          can_subscribe=True, can_publish_data=False,
                                          can_publish_sources=["microphone"]))
                 .with_room_config(RoomConfiguration(agents=[
                     RoomAgentDispatch(
                         agent_name="humanbridge-live",
                         metadata="fictional-demo-v1",
                         deployment=os.getenv("HB_LIVEKIT_AGENT_DEPLOYMENT") or None,
                     )
                 ])).to_jwt())
        issued_until = now + 180
    return {"url": os.environ["LIVEKIT_URL"], "token": token, "maxSeconds": 180}

@app.post("/api/events")
@app.post("/events")
def events(data: EventSearch):
    try:
        return search_events(data.keyword, data.city, data.countryCode)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except EventSourceError as exc:
        raise HTTPException(502, str(exc)) from exc

@app.post("/api/transcribe")
@app.post("/transcribe")
async def transcribe(request: Request):
    if os.getenv("HB_ENABLE_LOCAL_STT") != "yes":
        raise HTTPException(503, "Local speech recognition is not enabled on this server.")
    token = os.getenv("HB_TRANSCRIPTION_TOKEN", "").strip()
    client_host = request.client.host if request.client else ""
    try:
        is_loopback = ipaddress.ip_address(client_host).is_loopback
    except ValueError:
        is_loopback = False
    if not is_loopback and (not token or not hmac.compare_digest(
        request.headers.get("authorization", ""), "Bearer " + token
    )):
        raise HTTPException(401, "Speech recognition authorization is required.")
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip()
    if media_type not in {"audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/mpeg"}:
        raise HTTPException(415, "Unsupported audio format.")
    try:
        declared_length = int(request.headers.get("content-length", "0"))
    except ValueError as exc:
        raise HTTPException(400, "Invalid audio size.") from exc
    if declared_length > 8 * 1024 * 1024:
        raise HTTPException(413, "Audio must be no larger than 8 MB.")
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > 8 * 1024 * 1024:
            raise HTTPException(413, "Audio must be no larger than 8 MB.")
        chunks.extend(chunk)
    audio = bytes(chunks)
    if not audio:
        raise HTTPException(413, "Audio must be between 1 byte and 8 MB.")
    try:
        from live.local_speech import transcribe_audio
        text = await asyncio.to_thread(transcribe_audio, audio)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"text": text}

@app.get("/api/transcribe")
@app.get("/transcribe")
def transcribe_status():
    configured = os.getenv("HB_ENABLE_LOCAL_STT") == "yes" and importlib.util.find_spec("faster_whisper") is not None
    return {"configured": configured}

@app.get("/")
def home():
    return FileResponse(ROOT / "index.html")

@app.get("/live")
@app.get("/live/")
def live():
    return FileResponse(ROOT / "live" / "index.html")

app.mount("/src", StaticFiles(directory=ROOT/"src"), name="baseline")
@app.get("/live-assets/live.css")
def live_css():
    return FileResponse(ROOT/"live"/"live.css", media_type="text/css")

@app.get("/live-assets/live.mjs")
def live_js():
    return FileResponse(ROOT/"live"/"live.mjs", media_type="application/javascript")

@app.get("/live-assets/vendor/livekit-client.umd.js")
def live_sdk():
    path = ROOT/"live"/"vendor"/"livekit-client.umd.js"
    if not path.is_file():
        raise HTTPException(503, "Install the browser SDK first.")
    return FileResponse(path, media_type="application/javascript")
app.mount("/docs", StaticFiles(directory=ROOT/"docs"), name="docs")
