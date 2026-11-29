# Stage 09 — Hugging Face PersonaPlex research lab
Exact topic: Designing Ethical, Human-Centred AI Interventions to Reduce Loneliness and Social Isolation among Young Adults.

This package adapts the NVIDIA upstream offline frame-by-frame inference path for a Gradio ZeroGPU task. It is not a WebSocket server. The fixed Bridge role and bundled voices are not trained on loneliness data. Source pinned at 16419a2ef7b98611f58c9df07477d00e5ad61d5f; no unlicensed weight redistribution. ZeroGPU docs: https://huggingface.co/docs/hub/spaces-zerogpu. Model source: https://github.com/NVIDIA/personaplex. Community feasibility references: https://huggingface.co/spaces/Crawl54/personaplex and https://huggingface.co/spaces/strbvks/limi-personaplex. No guarantee their or our hosted environment works.

## Deploy (no paid GPU)
Keep Space Job24/HumanBridge-PersonaPlex private, Gradio, ZeroGPU. In HF settings create a secret HF_TOKEN using a fine-grained read token allowed to read the gated model; do not use the public Variables field. Accept model license first.

From the existing GitHub clone on Windows PowerShell (Mac use python3 instead of py):
```powershell
git pull origin main
py -m pip install --upgrade huggingface_hub
py scripts/prepare_hf_space.py
hf auth login
hf upload Job24/HumanBridge-PersonaPlex .hf-stage09 . --repo-type space
```
Log in using a token scoped to write the Space; do not paste tokens into chat or git. If hf is not on PATH, use an activated Python virtual environment and install huggingface_hub there. The upload is an explicit user action; it preserves discussions and does not delete existing files. Do not change hardware. The helper only stages source; it does not download weights or authenticate. To regenerate, remove only the generated .hf-stage09 folder and rerun. No participant data or model weights should be uploaded.

## Tests
First run GPU diagnostic. It reports real allocated CUDA hardware and a tiny tensor operation. Then check model status and generate from a fictional recording of 0.25–15 seconds; 10 seconds of silence appended for response. Use the stock voice. Compare output waveform, generated text and stereo mix; no reply audio is synthesized by a fallback. Time is offline processing, not real-time conversational latency. Repeat with one short fictional hobbies scenario. No actual participant data. Model may return unsafe or inaccurate text; prompts are not independent moderation. The fixed seed does not ensure bitwise reproducibility. Cache deletion is periodic, not a promise of provider deletion.

If startup fails, inspect Space Logs (redact secrets). If quota expires, stop or retry when quota resets. If model initialization exceeds host RAM/VRAM or incompatible runtime, do not switch to paid hardware without approval. Grant or university dedicated GPU is needed to validate persistent full-duplex inference. Subsequent stage will connect the private GPU endpoint and LiveKit/Tavus worker; no live inference from this offline demo.

## Research framing
For initial engineering validation only, not a participant trial. Retain bridging rather than substitution, bounded use, no manipulation, privacy and human oversight, co-design. Document what the model actually does and distinguish speech generation from clinical or social outcome claims.

## ZeroGPU startup remediation (stage09-fix-02)
A reported AcceleratorError during eager loading is consistent with NVIDIA's direct CUDA checkpoint loading not working under startup emulation. The revised app downloads model files at startup without constructing CUDA models. GPU model initialization takes place inside replay's allocated GPU task, an intentionally slower workaround. This requires testing on the actual Space; the 120-second task budget may still be insufficient. Startup and GPU diagnostics report phase, exception class and limited stack locations without printing exception messages or tokens. Re-upload just the updated app.py after pulling main (all other Space assets already uploaded). GPU time is now measured including model initialization. Do not interpret a successful download as successful inference.
