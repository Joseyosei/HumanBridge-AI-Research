# Stage 01 â€” Full system audit and repair

**Audit date:** 1 December 2026  
**Scope:** tracked repository plus the pre-existing workspace-only files `modal_personaplex.py` and `HumanBridge-AI-Research/`.  
**Outcome:** foundational configuration and avatar-startup repairs are complete. The live model and provider path remains unverified because this machine cannot load the LiveKit native extension and its GPU is below the repository's stated planning assumption for PersonaPlex.

## System status

The static research demonstration remains the primary, local-first application. Its three conditions, TF-IDF/cosine ranking, fictional catalogue, consent gate, rule-based support and boundary responses, in-memory descriptive metrics, and non-identifying CSV export were preserved. The static Vercel build intentionally omits the FastAPI API and worker; it presents the live route as unavailable. The private live API is a separate local service, not a Vercel API deployment.

No model was deployed, no provider was contacted, no real-world activities or research outcomes were created, and no API key or secret value was printed or added to the repository.

## Follow-up deployment check

The canonical Vercel project `live` remains SSO protected. The duplicate project `live-zmd3` also retains SSO protection. The authorized test branch `codex/private-live-test-2026-12-01` has a READY Preview deployment for commit `f431911070e62e4dde1a0548918dc8fef74dbffe`. A protected `/api/status` request returned HTTP 200 and `configured:true` before the worker was provisioned. Ten values from local `.env.live` were stored as sensitive Preview-only variables; none were printed. The Preview activation flag was subsequently set to `no` so an unprovisioned call cannot be started. The fail-closed Preview deployment for commit `78648b09963ae73c328df9e6210979158cf69f5f` is READY: authenticated `/api/status` returned HTTP 200 with `configured:false`, and `/live/` returned the Lucy page without the removed group-code field.

The failed `live-zmd3` deployment logs showed `Skipping "install" command`, followed by `ENOENT` copying `node_modules/livekit-client/dist/livekit-client.umd.js`. The project was rooted at `live/`, where `live/vercel.json` explicitly sets an empty install command; this also excluded the repository-root Python API and explains its 404. I moved `live-zmd3` to the repository root, aligned its framework/build/output settings, and pinned the project and package engine to Node 22.x, matching CI. SSO and project domains were verified and retained. The source build script also runs `npm ci` only when the pinned SDK file is missing. Preview commit `389371e5e919eca9fabbe91f25c040daed2afeb9` is READY: logs show npm installation, Python 3.12 function setup and a successful static build. Authenticated `/api/status` now returns HTTP 200 with `configured:false`; `/live/` returns HTTP 200 and the Lucy page. The live-call activation gate remains closed until a worker is authorized and provisioned.

The API now includes an explicit `HB_LIVEKIT_AGENT_DEPLOYMENT` setting and emits the selected deployment in the room token. A unit test verifies that `staging` is present in the token. LiveKit Cloud's read-only agent list returned no existing agents. Provisioning was blocked by automatic approval review: the first `lk agent create` operation also creates a reserved production deployment, uploads worker secrets to that agent, and may incur ongoing charges. No agent or worker was created and no provider secrets were sent to LiveKit. The approval covered a staging test, not that production-side prerequisite. LiveKit staging, PersonaPlex, Tavus video, and an end-to-end call therefore remain unverified.

Follow-up checks passed: `node tests/core.test.mjs` (10/10), `python -m unittest live.test_api -v` (10/10), `python -m unittest discover -s tests -p "test_*.py" -v` (6/6), static build, JavaScript syntax checks, Python compilation, offline npm lock check, and `git diff --check`. The worker image build could not run because the local Docker daemon is not running. The hosted API status route was verified; the hosted join path and provider chain were not exercised with a call.

## Findings and repairs

| Area | Finding | Action / status |
| --- | --- | --- |
| Live API readiness | The API checked that a PersonaPlex URL existed but did not validate its WebSocket origin or whether a protected Modal endpoint had both proxy credentials. It could issue a room token for a worker that would fail on its first model connection. | Added shared URL and proxy-credential validation. A `.modal.run` host now requires both credentials; direct private GPU endpoints can omit them. Credentials are only sent to `.modal.run` hosts. |
| Environment loading | Both Python services loaded `.env.live` relative to the shell's current directory. Starting either service from another working directory silently skipped the file. | Both services now resolve `.env.live` from the repository path. |
| Modal environment template | The tracked `live/.env.example` did not document the proxy-token variables used by the workspace's Modal inference script. | Added `MODAL_PROXY_KEY` and `MODAL_PROXY_SECRET`, with guidance for direct private endpoints. The actual `.env.live` remains ignored. |
| Live worker dependency | `live/agent.py` imports `aiohttp` directly, but `live/requirements.txt` only relied on LiveKit to install it transitively. | Declared the compatible `aiohttp` range directly. |
| Tavus PAL selection | A pre-existing local edit removed `TAVUS_PAL_ID` from `AvatarSession`, although the setup documents it as an optional custom PAL. | Preserved the local Modal-auth edit and restored optional PAL configuration. |
| Avatar startup | The worker started the agent session as soon as Tavus accepted the conversation request; it did not wait for the avatar participant and video track to join. | Added a bounded wait for Tavus to join before starting agent audio. This follows the [LiveKit Tavus integration guidance](https://docs.livekit.io/agents/models/avatar/plugins/tavus/). It does not constitute a live provider test. |
| Modal authentication | The workspace-only Modal script enables proxy authentication. The NVIDIA adapter supports a caller-owned `aiohttp` session, and Modal documents the `Modal-Key` / `Modal-Secret` headers for proxy tokens. | Kept the user's authenticated WebSocket session. The shared validator prevents incomplete tokens and prevents those headers from being sent to direct GPU hosts. See [Modal proxy authentication](https://modal.com/docs/guide/webhook-proxy-auth). |
| Static deployment | Vercel builds only static assets and writes an explicit disabled live status. It does not deploy `live/api.py`, `live/agent.py`, GPU inference, or provider credentials. | Confirmed as intentional in `docs/deployment.md` and the build script, not a broken API route. Live calls require the private API and worker. |
| LiveKit worker runtime | The installed package versions satisfy the repository's `<1.9` range, but importing the worker on this Windows host fails because Application Control blocks `livekit.local_inference._native`. The host is Python 3.14; the live setup specifies Python 3.11 or 3.12. | Environment blocker. The worker import, dispatch, model WebSocket and Tavus stream must be checked on a supported Linux/Python runtime. |
| PersonaPlex inference | The utility tests cover validation, resampling and waveform shaping. This host has no installed `torch`, Gradio or `spaces` runtime. It detects an 8 GB RTX 5060 Laptop GPU, below the live setup's 24 GB+ planning assumption. | Inference, gated model access, cold start, streaming latency and generated output remain untested. Do not treat the offline Hugging Face lab as a live endpoint. |
| Browser demo | The local `live/vendor/livekit-client.umd.js` exists, but the Playwright package needed by `scripts/browser-smoke.mjs` is not installed. | Browser smoke test could not start. The CI workflow installs Playwright and Chromium; run it in CI or a browser-test environment. |
| Local Node runner | `node --test` failed with Windows `spawn EPERM`; it also discovered tests inside the pre-existing untracked nested project copy. | Running the tracked test file directly with `node tests/core.test.mjs` passed all 10 assertions. The nested copy was left untouched. A clean CI checkout does not contain that workspace-only duplicate. |
| Hugging Face packaging | `.hf-stage09/` already exists, and `scripts/prepare_hf_space.py` deliberately refuses to overwrite it. | The packaging command was attempted and safely stopped before mutation. Preserved the existing generated folder. Rebuild only after the owner moves/removes that specific output. The existing folder contains the expected app, upstream model source and license files. |
| Research data and prediction | The repository contains fictional/demo records only; there is no suitable validated dataset for a loneliness prediction model. | No regression model or outcome claim was added. Prediction remains deferred until an approved, suitable dataset and analysis protocol exist. |

## Checks run

| Check | Result |
| --- | --- |
| `node --test` | **Blocked in this shell:** runner subprocess creation returned `spawn EPERM`. |
| `node tests/core.test.mjs` | **Passed:** 10/10 tests. |
| `node --check` for app, core, live client and build/smoke scripts | **Passed.** |
| `node scripts/build-web.mjs` | **Passed:** static preview generated with `configured:false` and no worker/API code. |
| `python -m unittest discover -s tests -p "test_*.py" -v` | **Passed:** 6/6 PersonaPlex audio utility tests. |
| `python -m unittest live.test_api -v` | **Passed:** 10/10 API tests, including Vercel handlers and explicit staging dispatch in the token. |
| `python -m compileall -q api live scripts modal_personaplex.py` | **Passed:** Python syntax compilation. |
| `node scripts/browser-smoke.mjs` | **Could not start:** `playwright` is missing from local Node modules. |
| Live worker import | **Blocked:** OS Application Control rejected the installed native extension; the Python 3.14 host is also outside the documented live runtime. |
| Full PersonaPlex inference / LiveKit call / Tavus video | **Not run:** local model dependencies are absent, the available GPU is below the documented planning assumption, and no external provider session was started. |
| Hugging Face packaging rebuild | **Safely stopped:** the helper refused to overwrite the existing `.hf-stage09/` output. |

`pytest` is not installed, but the repository's Python tests use `unittest` and were run with the standard library. The stage 09 utility tests ran against the host's NumPy 2.5.5, while the Space requirements cap NumPy below 2.3; a clean Python 3.12 environment is still needed to verify the declared deployment environment.

## Implementation roadmap

| Stage | Work | Completion evidence |
| --- | --- | --- |
| 01 â€” Full system audit | Record architecture, configuration, dependencies, verified failures, foundational fixes and outstanding limits. | This report; config/API tests and static build pass. |
| 02 â€” Backend and deployment | Keep the live API private; verify token grants, room dispatch, CORS/host boundaries, secret handling and static/live deployment separation. Replace process-local admission limits before any shared deployment. | Supported-runtime API checks and an explicit deployment review; no public live endpoint without authentication and quota controls. |
| 03 â€” PersonaPlex | Build from the pinned upstream revision; verify model license/token, Modal or private GPU startup, authenticated WebSocket handshake, cold start, audio framing, interruption and measured latency. | Recorded fictional-only engineering run with provider logs redacted; no claim based on configuration presence alone. |
| 04 â€” LiveKit | Verify worker registration, room dispatch, client SDK loading, microphone publication, returned audio, mute/end behavior, reconnect and three-minute shutdown. | Successful end-to-end test room using synthetic scenarios, plus failure-path checks. |
| 05 â€” Avatar | Verify licensed face/PAL configuration, join timeout, real video/audio tracks, teardown and audiovisual timing under interruption. | Real Tavus stream observed and timing documented; unavailable or simulated video must remain clearly labelled. |
| 06 â€” Human connection engine | Preserve the explainable baseline. If adding real opportunities, use verified, accessible sources and clear cost, location, availability and organiser provenance. | Relevance/accessibility review and human verification path; never present the existing synthetic catalogue as live listings. |
| 07 â€” ELSEA safeguards | Review consent, privacy, retention, age gating, dependence prevention, output safety, human oversight and escalation with qualified institutional reviewers. Add independent safeguards before any participant access. | Documented threat/safety review and approved operating procedure; prompting alone is not moderation. |
| 08 â€” Loneliness prediction | Defer logistic regression until data collection is approved and an appropriate, documented dataset is available. Predefine target, splits, calibration, bias checks and evaluation. | Reproducible validation with uncertainty and limitations; no synthetic or invented research results. |
| 09 â€” Testing and deployment | Run Node and Python suites, browser checks, clean Space packaging, dependency/security review and supported-environment integration checks. | Green CI and a reproducible presentation/demo checklist; production readiness requires separate approval. |

## Remaining verification gates

Stage 01 audit and foundational source repairs are complete. The authorized staging test is blocked pending approval for LiveKit's reserved initial production deployment. Do not proceed to a live call or describe the provider chain as functional. The live provider chain is not proven functional: a supported Python/Linux worker environment, a real PersonaPlex GPU endpoint, LiveKit dispatch and browser session, and a licensed Tavus stream are still required to validate it. The local browser smoke test also needs Playwright. Do not describe the live avatar as working or use it with research participants until those checks succeed.

