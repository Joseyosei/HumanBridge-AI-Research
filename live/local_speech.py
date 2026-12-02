"""Optional in-memory speech transcription for the private local demo."""
from io import BytesIO
import os
import threading


_model = None
_model_lock = threading.Lock()
_transcribe_lock = threading.Lock()


def transcribe_audio(audio: bytes) -> str:
    """Transcribe a short audio clip without writing it to disk."""
    global _model
    if not audio or len(audio) > 8 * 1024 * 1024:
        raise ValueError("Audio must be between 1 byte and 8 MB.")
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "Local speech recognition is not installed. Install requirements-local-ai.txt."
        ) from exc

    if _model is None:
        with _model_lock:
            if _model is None:
                model_name = os.getenv("HB_WHISPER_MODEL", "base.en").strip() or "base.en"
                _model = WhisperModel(model_name, device="cpu", compute_type="int8")

    # faster-whisper lazily decodes its input; serialize access to this one local model.
    with _transcribe_lock:
        segments, _ = _model.transcribe(
            BytesIO(audio),
            language="en",
            beam_size=1,
            vad_filter=True,
            without_timestamps=True,
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
    return text[:1000]
