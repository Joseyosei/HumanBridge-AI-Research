# HumanBridge Live: real neural conversation pilot

This mode is separate from the baseline study. It uses the released NVIDIA PersonaPlex-7B Hugging Face speech model via its native streaming server, experimental LiveKit realtime adapter, WebRTC, and the Tavus neural video avatar selected by the configured face ID via its LiveKit plugin. The UI and voice persona are named Lucy; the account-side face name has not been verified. It is not a single audiovisual foundation model; PersonaPlex is audio-only and the renderer is a separate service. The adapter and renderer can affect end-to-end interruption timing and active-listening expressiveness. No camera, emotion inference, or fabricated live video. GPU inference and vendor streams have not been validated by CI.

## Setup (private, fictional demonstration only)
1. A Linux machine with NVIDIA CUDA GPU for PersonaPlex. Start with a 24 GB+ VRAM GPU as a planning assumption; benchmark memory/latency. The browser laptop need not have a GPU. A Mac without CUDA is not the supported production inference host for this route.
2. Accept the model license at https://huggingface.co/nvidia/personaplex-7b-v1 and create a read-only HF token. In an isolated environment, follow https://github.com/NVIDIA/personaplex: install libopus-dev, clone, install moshi/, set HF_TOKEN without committing it. Launch the upstream server using its documented CLI (without SSL on loopback only, or trusted TLS on private network):
   ```sh
   python -m moshi.server --help
   python -m moshi.server
   ```
   Keep inference port private. Do not expose unauthenticated model server publicly. Test upstream voice UI first. For different hosts use a private encrypted network and configure PERSONAPLEX_URL accordingly.
3. Create a LiveKit project (https://cloud.livekit.io/) or approved self-hosted instance and a Tavus account (https://platform.tavus.io/). Select a licensed stock face or synthetic/custom face with explicit rights and consent; see https://docs.livekit.io/agents/models/avatar/plugins/tavus/. Set face ID. If using custom PAL, configure echo mode + LiveKit transport per docs. Vendor charges may apply; review terms, data processing, and caps before activation.
4. From repo root, Python 3.11 or 3.12 and Node 22:
   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r live/requirements.txt
   npm install --no-save --package-lock=false livekit-client@2.25.0
   python live/install_client.py
   cp live/.env.example .env.live
   ```
   On Windows use .venv\\Scripts\\activate and Copy-Item. Edit .env.live locally, populate values, and set HB_ENABLE_LIVE_DEMO=yes only for a supervised fictional demonstration. Users need only tick the adult and fictional-audio consent boxes; no group code is required.
   PERSONAPLEX_URL must be a ws:// or wss:// origin with no path. For a Modal *.modal.run endpoint, use its wss:// host and provide both MODAL_PROXY_KEY and MODAL_PROXY_SECRET from a Modal proxy token. Leave both blank for a private direct GPU endpoint. Partial credentials or an invalid URL keep the API disabled; proxy credentials are sent only to *.modal.run hosts.
5. Terminal A (venv active): `python -m live.agent dev` . Terminal B: `python -m uvicorn live.api:app --host 127.0.0.1 --port 8000`. Open http://127.0.0.1:8000/live. The previous static server must be stopped. On other devices use approved private access with HTTPS and authentication, not public forwarding.
6. The worker waits up to 45 seconds for Tavus to join before starting the agent session. Check the live track, audio, mute, stop and three-minute timeout. Ask a fictional hobby question, interrupt, observe responsiveness, record measured latency and visual sync. Never claim parity with Nuplex before measurements. The model has no direct recommender tool support or user transcript in this plugin; open the separate explainable baseline for recommendations.

## Private Vercel and LiveKit deployment
The repository-root Vercel project serves the static build and same-origin `/api/status` and `/api/join` functions. Store the required values from `.env.live` as server-only Vercel secrets; never prefix them with a browser-public variable name. Keep the project behind SSO for engineering validation. The local process limiter is not suitable for public participants.

The root `Dockerfile` packages the persistent LiveKit worker on Python 3.12 and connects it to the existing PersonaPlex endpoint and Tavus. Deploy the worker as an isolated LiveKit staging agent before any production route. A real call can invoke the configured GPU endpoint and Tavus service and may incur provider usage. The Tavus `face_id` is supplied by local configuration; its account-side name has not been independently checked.

## Open renderer research track
AVTR-1 https://huggingface.co/avaturn-live/avtr-1 supports two audio streams and reports 25fps on a supported GPU. Its InsightFace and streamer dependencies are noncommercial; check license and acceptable-use conditions. Follow https://github.com/avaturn-live/avtr-1 (Linux, CUDA 12, TensorRT 10, pixi install, pixi run download, pixi run build-trt-engines, pixi run interactive-demo). For full integration feed user and PersonaPlex audio on a shared timebase and stream synchronized renderer video using a custom LiveKit avatar worker. That adapter is not implemented here; the Tavus route is the implemented managed renderer path. Realtime-Venus Omni 9B https://huggingface.co/inclusionAI/Realtime-Venus is a future optional audio/video-input model with native speech output, not facial video output.

## Safety and deployment gate
No clinical support, diagnosis, emotional inference or real participant use. PersonaPlex does not provide user transcription or function calling through this adapter. Prompting alone is not safety moderation; independently evaluate, add consented STT safety and output monitoring, human escalation, access control, quotas, secure infrastructure and provider retention controls before real user access. No transcripts or recordings saved by this app; third-party providers may process/retain audio under their agreements. Current server is loopback only, one demo per 180 seconds per process, with explicit adult and fictional-use consent. The in-memory limit is not a production admission or billing control. Three-minute worker timer and client timer; not a production admission/billing control. No clinical effectiveness claim. Keep all data and secrets out of the public repo. Obtain institutional approval before enrolling people.
