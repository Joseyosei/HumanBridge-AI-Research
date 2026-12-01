"""Private pilot token API; keep it behind SSO or equivalent access control."""
from datetime import timedelta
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

