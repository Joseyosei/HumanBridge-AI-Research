# HumanBridge AI Research
**Small steps. Real connections.** A local-first MSc AI research demonstration for adults aged 18–40. Inspired by audiovisual assistants, not an implementation of Nuplex or Emma.

## New: live neural avatar pilot
See [HumanBridge Live setup](docs/live.md). Run the configured private LiveKit/PersonaPlex/Tavus worker and API, then visit `/live`. This requires GPU inference and provider credentials; no live model is bundled or deployed.

## Run the static research baseline
Requirements: Python 3 and a modern browser. Node.js 22 for tests. The static baseline needs no API key, paid service, npm install, or database.
```sh
git clone https://github.com/Joseyosei/HumanBridge-AI-Research.git
cd HumanBridge-AI-Research
python3 -m http.server 8000 --bind 127.0.0.1
```
Open http://127.0.0.1:8000 (Windows: use `py -3` if needed). This static mode keeps the explainable recommender and synthetic activity catalogue. The local model and speech API routes need the FastAPI mode below.

## Run local AI and event features
Install the root API requirements and optional speech model as described in [the setup guide](docs/live.md), run `python -m uvicorn live.api:app --host 127.0.0.1 --port 8000`, and open http://127.0.0.1:8000. Start Ollama separately and use **Connect local model**. A server-side `TICKETMASTER_API_KEY` enables direct current event listings; without it, the site links to live provider searches and labels them unverified. Keep local services on loopback.
```sh
node --test
```
## Eight-stage scope
1. Research: see [protocol](docs/research.md).
2. Architecture and requirements: [system design](docs/architecture.md).
3. Explainable TF-IDF + cosine recommender with synthetic catalogue.
4. Explainable A/B/C baseline assistant plus a separate local Ollama preview mode, excluded from study records; the model is not bundled.
5. Stylised animated SVG avatar, blink and approximate speaking motion (not real lip sync or photorealism).
6. Consent gate, boundary and risk rules, no camera, no persistence, clear controls.
7. Three demonstration conditions, fictional rating, descriptive dashboard and CSV.
8. Node tests, CI workflow and [presentation checklist](docs/demo.md).

## Important limitations
Only fictional chat and research records; no clinical diagnosis, proven outcome, event booking, or guaranteed complete event directory. Live listings come from external providers and must be checked with their organisers. The app is not a therapist or crisis detector. Local-model output and keyword safety rules can be wrong. Browser speech recognition may send audio to browser providers; local Whisper audio is sent only to the configured transcription service and is not saved by this app. No real participant testing without university ethics approval. No personal data in GitHub. Public deployment needs separate security, privacy and safety review.
