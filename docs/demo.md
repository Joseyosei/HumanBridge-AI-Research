# Presentation and validation guide
## Five-minute demonstration
1. Explain the difference between loneliness and social isolation, and the research hypothesis. Acknowledge evidence limitations.
2. Open the local app. Read consent and use fictional information only.
3. Condition A: browse free online catalogue. Condition B: enter "I like painting but feel shy" and inspect score/matched words. Condition C: show same recommendation engine with avatar, optionally enable read-aloud and microphone (review transcript before send). If mic unavailable, type instead.
4. Demonstrate boundary response ("You are my only friend") and safety response using fictional test text ("I want to die"). Confirm no activities returned. Explain limitations and human support.
5. Select an activity, set fictional before/after ratings and record. Load explicitly synthetic example records, show descriptive metrics and export. Never present as participant results. Clear all data.
6. After the A/B/C session is recorded, optionally use the separate real-event panel. With no Ticketmaster key, use its external search links and state that HumanBridge has not verified the listings. The optional D local AI preview is outside the study and is never included in the research metrics.
7. Describe TF-IDF, experimental conditions, risk controls, planned ethics and future evaluation. Cite literature, explain this is an original simplified prototype, not Nuplex.
## Verification checklist
- Run node --test; inspect CI Actions status.
- Browser: consent required, directory no chat, same ranking in B/C with same preferences, filters, no-match explanation, empty results, safe text rendering, no raw inputs exported, duplicate record prevention, reset, reduced motion, responsive layout, keyboard focus, microphone denial, stop speech, voice fallback.
- Verify presentation device audio before showing. Keep text-only fallback and offline localhost running.
- No actual participant recruitment or clinical claims. Document institution-approved AI assistance and contributions.
