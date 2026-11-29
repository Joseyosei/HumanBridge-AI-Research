---
title: HumanBridge PersonaPlex Research
emoji: 🎙️
colorFrom: green
colorTo: blue
sdk: gradio
sdk_version: 6.29.0
app_file: app.py
python_version: "3.12"
short_description: Private PersonaPlex speech inference experiment
startup_duration_timeout: 1h
models:
  - nvidia/personaplex-7b-v1
---
# HumanBridge AI
**Designing Ethical, Human-Centred AI Interventions to Reduce Loneliness and Social Isolation among Young Adults**

Private fictional demonstration, recorded audio replay only. No live call. Do not upload participant data.
Add a read-access HF_TOKEN secret from an account that accepted the model license. ZeroGPU must be selected. If a model load or GPU allocation fails, check logs and quota; do not purchase hardware automatically.
Code uses NVIDIA PersonaPlex, pinned source revision 16419a2ef7b98611f58c9df07477d00e5ad61d5f. Upstream license files accompany the vendored package. Model weights are governed separately by https://huggingface.co/nvidia/personaplex-7b-v1. No weights or credentials are included in this repository.
