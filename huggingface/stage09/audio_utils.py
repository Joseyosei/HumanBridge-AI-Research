"""Input validation and audio preparation, independent of GPU inference."""
import numpy as np

RATE = 24000
MAX_SECONDS = 15
TAIL_SECONDS = 10

def validate_audio(audio):
    if audio is None:
        raise ValueError("Record or upload a fictional example first.")
    sr, samples = audio
    if not isinstance(sr, (int, np.integer)) or not 8000 <= sr <= 192000:
        raise ValueError("Unsupported sample rate.")
    x = np.asarray(samples)
    if x.ndim not in (1, 2) or not x.size or (x.ndim == 2 and not 1 <= x.shape[1] <= 8):
        raise ValueError("Use a mono or multichannel audio recording.")
    if not 0.25 <= x.shape[0] / sr <= MAX_SECONDS:
        raise ValueError("Audio must be between 0.25 and 15 seconds.")
    if x.dtype.kind not in "iuf":
        raise ValueError("Unsupported audio data.")
    if np.issubdtype(x.dtype, np.integer):
        info = np.iinfo(x.dtype)
        if x.dtype.kind == "u":
            midpoint = (info.max + 1) / 2
            x = (x.astype(np.float32) - midpoint) / midpoint
        else:
            x = x.astype(np.float32) / max(abs(info.min), info.max)
    else:
        x = x.astype(np.float32)
    if not np.isfinite(x).all():
        raise ValueError("Invalid audio samples.")
    if x.ndim == 2:
        x = x.mean(axis=1)
    x = np.clip(x, -1, 1)
    if np.max(np.abs(x)) < 1e-5:
        raise ValueError("The recording is silent.")
    return int(sr), x

def prepare_audio(audio, resample):
    sr, mono = validate_audio(audio)
    if sr != RATE:
        mono = resample(mono[None, :], src_sample_rate=sr, dst_sample_rate=RATE)[0]
    return np.concatenate((mono, np.zeros(TAIL_SECONDS * RATE, dtype=np.float32)))[None, :].astype(np.float32)

def fit_output(frames, count):
    if not frames:
        raise ValueError("Model returned no audio frames.")
    out = np.concatenate(frames).astype(np.float32)[:count]
    if not np.isfinite(out).all():
        raise ValueError("Model returned invalid audio samples.")
    return np.pad(out, (0, max(0, count - len(out))))
