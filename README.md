# HumanBridge AI Research
**Small steps. Real connections.** A local-first MSc AI research demonstration for adults aged 18–40. Inspired by audiovisual assistants, not an implementation of Nuplex or Emma.

## New: live neural avatar pilot
See [HumanBridge Live setup](docs/live.md). Run the configured private LiveKit/PersonaPlex/Tavus worker and API, then visit `/live`. This requires GPU inference and provider credentials; no live model is bundled or deployed.

## Run the demonstration
Requirements: Python 3 and a modern browser. Node.js 20+ for tests. No API keys, paid services, npm install, or database.
```sh
git clone https://github.com/Joseyosei/HumanBridge-AI-Research.git
cd HumanBridge-AI-Research
python3 -m http.server 8000 --bind 127.0.0.1
```
Open http://localhost:8000 (Windows: use `py -3` if needed). Do not open index.html directly. Chrome or Edge recommended for optional speech recognition; speech support varies and can require internet. Text works without speech. Stop server with Ctrl+C.
```sh
node --test
```
## Eight-stage scope
1. Research: see [protocol](docs/research.md).
2. Architecture and requirements: [system design](docs/architecture.md).
3. Explainable TF-IDF + cosine recommender with synthetic catalogue.
4. Constrained rule-based conversational interface with optional browser speech (not an LLM).
5. Stylised animated SVG avatar, blink and approximate speaking motion (not real lip sync or photorealism).
6. Consent gate, boundary and risk rules, no camera, no persistence, clear controls.
7. Three demonstration conditions, fictional rating, descriptive dashboard and CSV.
8. Node tests, CI workflow and [presentation checklist](docs/demo.md).

## Important limitations
Only fictional inputs and records; no actual study data, clinical diagnosis, proven outcome, live events or booking. The app is not a therapist or crisis detector. Keyword safety rules can miss or overflag cases. Browser speech recognition may send audio to browser providers; never dictate personal information. No real participant testing without university ethics approval. No personal data in GitHub. Public deployment not required; use localhost during the presentation. No claim of production security or zero defects.
