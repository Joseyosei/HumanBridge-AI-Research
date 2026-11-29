"""HumanBridge PersonaPlex: private offline replay experiment (not a live call)."""
import os
os.environ.setdefault("NO_TORCH_COMPILE", "1")
import spaces
import time
import tarfile
import tempfile
import re
import traceback
from pathlib import Path

import gradio as gr
import numpy as np
import torch
import sentencepiece
import sphn
from huggingface_hub import hf_hub_download

from audio_utils import validate_audio, prepare_audio, fit_output, RATE, MAX_SECONDS

MODEL = "nvidia/personaplex-7b-v1"
ROLE = (
    "You are Bridge, an AI research assistant, not a person or therapist. "
    "Keep replies brief. Help adults find real human connections, clubs, volunteering and shared hobbies. "
    "Do not invent events, diagnose, ask for personal data or encourage attachment. "
    "Respect a wish to stop. In immediate UK danger advise calling 999; Samaritans 116 123."
)
VOICES = ("NATF2", "NATF0", "NATM1")
ASSETS = None
LOAD_STATUS = "Add a read-access HF_TOKEN secret to load the gated model."
BUILD = "stage09-fix-02"
DOWNLOAD_STAGE = "token validation"

def safe_failure(stage, exc):
    # Never print exception messages: network errors can contain authorization headers.
    frames = traceback.extract_tb(exc.__traceback__)
    locations = " > ".join(f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in frames[-5:])
    message = f"{stage} failed ({type(exc).__name__})"
    print(f"[{BUILD}] {message}; trace: {locations}", flush=True)
    return message

def load_assets():
    global DOWNLOAD_STAGE
    token = os.environ.get("HF_TOKEN", "").strip()
    if not re.fullmatch(r"hf_[A-Za-z0-9]+", token):
        raise ValueError("HF_TOKEN format invalid")
    def download(name):
        global DOWNLOAD_STAGE
        DOWNLOAD_STAGE = "download " + name
        print(f"[{BUILD}] {DOWNLOAD_STAGE}", flush=True)
        return hf_hub_download(MODEL, name, token=token)
    download("config.json")
    tokenizer_path = download("tokenizer_spm_32k_3.model")
    archive = download("voices.tgz")
    DOWNLOAD_STAGE = "voice archive extraction"
    root = Path(tempfile.mkdtemp(prefix="hb-voices-"))
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(root, filter="data")
    voices = {p.stem: str(p) for p in root.rglob("*.pt") if p.stem in VOICES}
    if any(v not in voices for v in VOICES):
        raise RuntimeError("Bundled voice assets are missing")
    codec_path = download("tokenizer-e351c8d8-checkpoint125.safetensors")
    model_path = download("model.safetensors")
    # Store file paths only. NVIDIA's direct safetensors CUDA loading can
    # bypass ZeroGPU's startup emulation. Allocate real CUDA inside replay.
    return codec_path, model_path, tokenizer_path, voices

if os.environ.get("HF_TOKEN"):
    try:
        ASSETS = load_assets()
        LOAD_STATUS = "Model files downloaded. Ready to attempt GPU model loading."
    except Exception as exc:
        LOAD_STATUS = safe_failure(DOWNLOAD_STAGE, exc) + ". Check Space logs and model access."

@spaces.GPU(duration=15)
def gpu_check():
    try:
        if not torch.cuda.is_available():
            return "No CUDA GPU allocated."
        x = torch.ones(8, device="cuda")
        torch.cuda.synchronize()
        return f"{torch.cuda.get_device_name(0)} | CUDA tensor check: {int(x.sum().item()) == 8}"
    except Exception as exc:
        return safe_failure("GPU diagnostic", exc)

@spaces.GPU(duration=120)
@torch.inference_mode()
def replay(audio, voice, consent):
    if not consent:
        raise gr.Error("Confirm fictional demonstration use before running.")
    if ASSETS is None:
        raise gr.Error(LOAD_STATUS)
    if voice not in VOICES:
        raise gr.Error("Choose a bundled voice.")
    try:
        user = prepare_audio(audio, sphn.resample)
    except ValueError as e:
        raise gr.Error(str(e)) from None
    if not torch.cuda.is_available():
        raise gr.Error("CUDA is not allocated.")
    from moshi.models import LMGen, loaders
    from moshi.models.lm import _iterate_audio, encode_from_sphn
    from moshi.offline import warmup, decode_tokens_to_pcm, wrap_with_system_tags
    codec_path, model_path, tokenizer_path, voices = ASSETS
    started = time.perf_counter()
    stage = "GPU codec load"
    try:
        print(f"[{BUILD}] {stage}", flush=True)
        mimi = loaders.get_mimi(codec_path, device="cuda")
        aux = loaders.get_mimi(codec_path, device="cuda")
        stage = "GPU PersonaPlex weights load"
        print(f"[{BUILD}] {stage}", flush=True)
        model = loaders.get_moshi_lm(model_path, device="cuda").eval()
        tokenizer = sentencepiece.SentencePieceProcessor(model_file=tokenizer_path)
    except Exception as exc:
        raise gr.Error(safe_failure(stage, exc) + ". See Space logs.") from None
    print(f"[{BUILD}] GPU model loaded", flush=True)
    stage = "voice prompt and inference"
    try:
        torch.manual_seed(424242)
        generator = LMGen(model, device="cuda", sample_rate=mimi.sample_rate,
                          frame_rate=mimi.frame_rate,
                          audio_silence_frame_cnt=int(0.5 * mimi.frame_rate),
                          temp=0.8, temp_text=0.7, top_k=250, top_k_text=25,
                          prefill_system_prompt=True, pin_system_prompt=True)
        generator.load_voice_prompt_embeddings(str(voices[voice]))
        generator.text_prompt_tokens = tokenizer.encode(wrap_with_system_tags(ROLE))
        frames, text = [], []
        with mimi.streaming(1), aux.streaming(1), generator.streaming(1):
            warmup(mimi, aux, generator, "cuda", int(mimi.sample_rate / mimi.frame_rate))
            mimi.reset_streaming()
            aux.reset_streaming()
            generator.reset_streaming()
            generator.step_system_prompts(mimi)
            mimi.reset_streaming()
            for codes in encode_from_sphn(mimi, _iterate_audio(user, sample_interval_size=generator._frame_size, pad=True), max_batch=1):
                for i in range(codes.shape[-1]):
                    tokens = generator.step(codes[:, :, i:i+1])
                    if tokens is None:
                        continue
                    frames.append(decode_tokens_to_pcm(mimi, aux, generator, tokens))
                    token = int(tokens[0, 0, 0].item())
                    if token not in (0, 1, 2, 3):
                        text.append(tokenizer.id_to_piece(token).replace("▁", " "))
        try:
            output = fit_output(frames, user.shape[-1])
        except ValueError as e:
            raise gr.Error(str(e)) from None
    except Exception as exc:
        raise gr.Error(safe_failure(stage, exc) + ". See Space logs.") from None
    elapsed = time.perf_counter() - started
    # This is wall-clock offline processing including model loading, not latency to first spoken token.
    mix = np.column_stack((user[0], output))
    return (RATE, output), (RATE, mix), "".join(text).strip(), (
        f"GPU: {torch.cuda.get_device_name(0)} | loading + processing: {elapsed:.2f} s | "
        f"audio timeline: {user.shape[-1]/RATE:.2f} s. Not end-to-end call latency."
    )

def run_checked(audio, voice, consent):
    if not consent:
        raise gr.Error("Confirm fictional demonstration use before running.")
    if ASSETS is None:
        raise gr.Error(LOAD_STATUS)
    try:
        validate_audio(audio)
    except ValueError as e:
        raise gr.Error(str(e)) from None
    try:
        return replay(audio, voice, consent)
    except gr.Error:
        raise
    except Exception as exc:
        raise gr.Error(safe_failure("GPU allocation or replay", exc) + ". See Space logs.") from None

with gr.Blocks(title="HumanBridge AI | PersonaPlex research lab", delete_cache=(600, 600)) as demo:
    gr.Markdown("# HumanBridge AI · PersonaPlex research lab\n"
                "**Designing Ethical, Human-Centred AI Interventions to Reduce Loneliness and Social Isolation among Young Adults**\n\n"
                "Private, supervised model experiment. Record first, then generate; no live video or persistent conversation. "
                "Use fictional scenarios only. Do not share personal, health or identifying information. "
                "Generated responses are unverified and not clinical guidance.")
    gr.Markdown("**Build:** " + BUILD + " | **Model status:** " + LOAD_STATUS)
    check = gr.Button("Check GPU allocation")
    gpu = gr.Textbox(label="GPU diagnostic", interactive=False)
    check.click(gpu_check, outputs=gpu, api_name=False, concurrency_limit=1, concurrency_id="gpu")
    with gr.Row():
        with gr.Column():
            consent = gr.Checkbox(label="I am an adult and will use fictional examples only.")
            voice = gr.Dropdown(list(VOICES), value="NATF2", label="Bundled model voice")
            audio = gr.Audio(sources=["microphone", "upload"], type="numpy", label="Fictional audio (maximum 15 seconds)")
            gr.Markdown('Example: "I enjoy painting. What kind of small group activity might I try?"')
            run = gr.Button("Generate PersonaPlex response", variant="primary", interactive=ASSETS is not None)
        with gr.Column():
            answer = gr.Audio(label="Generated model voice", interactive=False)
            mixed = gr.Audio(label="Offline stereo mix: input left, model right", interactive=False)
            transcript = gr.Textbox(label="Model-generated text (not verified)", interactive=False)
            timing = gr.Textbox(label="Offline timing", interactive=False)
    run.click(run_checked, [audio, voice, consent], [answer, mixed, transcript, timing],
              api_name=False, concurrency_limit=1, concurrency_id="gpu")
    gr.Markdown("This lab uses the NVIDIA PersonaPlex open-weight model. "
                "It does not demonstrate clinical benefit, live interruptions or Tavus rendering. "
                "Audio may be temporarily cached by Gradio and processed by the hosting platform. "
                "No research participant data is permitted. UK immediate danger: 999; Samaritans: 116 123.")

if __name__ == "__main__":
    demo.queue(max_size=2, default_concurrency_limit=1).launch()
