# Architecture and requirements
Browser-only research MVP; decision to replace proposed Next.js/Python API/SQLite with static modules avoids paid hosting and backend/data exposure. Future approved study may add authenticated backend and secure storage.
```mermaid
flowchart TD
 A[Consent gate] --> B{Condition}
 B --> D[Directory]
 B --> T[Text]
 B --> V[Avatar and optional speech]
 T --> S[Risk and boundary rules]
 V --> S
 S --> R[TF-IDF cosine ranking]
 D --> F[Hard filters]
 R --> F
 F --> O[Illustrative activity cards]
 O --> E[Optional fictional rating and selection]
 E --> M[In-memory descriptive dashboard and CSV]
```
## Components
index.html: semantic interface. src/style.css: responsive design and reduced motion. src/core.mjs: data, tokenisation, smoothed IDF = 1 + ln((1+N)/(1+df)), raw term counts, cosine similarity, budget/format/group size hard filtering, deterministic score/cost/ID tie-break, bounded response templates. src/app.mjs: consent, condition selection, safe DOM textContent, speech recognition/utterance cancellation, in-memory data and export.
Inputs: interests <=200 chars, messages <=500, enumerated constraints. Output: top three ranked activities or full filtered directory; matched terms and score, not calibrated probability. Out-of-vocabulary terms do not create matches. No training claims; catalogue fitted IDF, no learned labels.
State: group A/B/C, optional 1–5 pre/post rating, selection boolean, source demo-session or synthetic-example. No free-text in exported CSV. A record can only be submitted once per condition session. Reset removes all in-memory demo data. Random button is illustrative allocation only. Synthetic example generator uses identical distributions to avoid inventing treatment effects.
Nonfunctional: no API keys, no camera, responsive keyboard-operable controls, no external assets, no network calls from app logic except optional browser-managed speech services. Host locally on loopback. Test in Chrome and Edge before presentation.
