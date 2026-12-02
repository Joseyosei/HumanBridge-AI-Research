"""Experimental full-duplex pilot. Run on a private worker; no real participant use."""
import asyncio
import os
from pathlib import Path

import aiohttp
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env.live")

from live.config import personaplex_proxy_headers, personaplex_url_is_valid
from livekit import agents
from livekit.agents import Agent, AgentServer, AgentSession, room_io
from livekit.plugins import nvidia, tavus

AGENT_NAME = "humanbridge-live"
PROMPT = (
    "You are Lucy, an AI research assistant, not a human or therapist. "
    "This is a fictional adult demonstration about finding social activities. "
    "Speak naturally, briefly and respectfully. Encourage human connections and user autonomy. "
    "Suggest general activities such as clubs, libraries, volunteering or a walk, not invented real events. "
    "Never diagnose, provide therapy, ask for identifying details, claim feelings, or encourage emotional reliance. "
    "If someone mentions immediate danger, encourage contacting local emergency services or a trusted person. "
    "Do not suggest you can monitor or contact emergency services. Do not request personal disclosures."
)
server = AgentServer()

@server.rtc_session(agent_name=AGENT_NAME)
async def bridge(ctx: agents.JobContext):
    await ctx.connect()
    if os.getenv("HB_ENABLE_LIVE_DEMO") != "yes" or ctx.job.metadata != "fictional-demo-v1":
        ctx.shutdown(reason="Pilot not enabled or invalid dispatch")
        return
    http_session = aiohttp.ClientSession(headers=personaplex_proxy_headers())
    ctx.add_shutdown_callback(http_session.close)

    model = nvidia.realtime.RealtimeModel(
        base_url=os.environ["PERSONAPLEX_URL"],
        voice="NATF2",
        text_prompt=PROMPT,
        http_session=http_session,
    )
    session = AgentSession(llm=model)
    avatar = tavus.AvatarSession(
        face_id=os.environ["TAVUS_FACE_ID"],
        pal_id=os.getenv("TAVUS_PAL_ID") or None,
    )
    async def limit():
        await asyncio.sleep(180)
        ctx.shutdown(reason="Three-minute demonstration limit")
    timer = asyncio.create_task(limit())
    async def cleanup():
        timer.cancel()
    ctx.add_shutdown_callback(cleanup)

    async def start_avatar():
        await avatar.start(session, room=ctx.room)

    try:
        # Start RoomIO immediately after Tavus creates its conversation. Waiting
        # for the remote video participant here delays mic subscription while
        # the browser is already publishing audio and counting down the call.
        await asyncio.wait_for(start_avatar(), timeout=55)
        visitor = next(
            (p for p in ctx.room.remote_participants.values()
             if p.identity.startswith("visitor-")),
            None,
        )
        input_options = room_io.AudioInputOptions(
            pre_connect_audio=True,
            pre_connect_audio_timeout=8.0,
        )
        await session.start(
            room=ctx.room,
            agent=Agent(instructions=PROMPT),
            room_options=room_io.RoomOptions(
                audio_input=input_options,
                audio_output=False,
                **({"participant_identity": visitor.identity} if visitor else {}),
            ),
        )
    except Exception:
        ctx.shutdown(reason="Live provider startup failed")
        raise

if __name__ == "__main__":
    for name in ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET",
                 "PERSONAPLEX_URL", "TAVUS_API_KEY", "TAVUS_FACE_ID"):
        if not os.getenv(name):
            raise SystemExit("Missing required configuration: " + name)
    if not personaplex_url_is_valid():
        raise SystemExit("PERSONAPLEX_URL must be a ws:// or wss:// origin without a path.")
    try:
        personaplex_proxy_headers()
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from None
    agents.cli.run_app(server)
