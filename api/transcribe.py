"""Authenticated relay to a privately hosted speech-to-text endpoint."""
from http.server import BaseHTTPRequestHandler
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


MAX_AUDIO_BYTES = 8 * 1024 * 1024


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        enabled = bool(
            os.getenv("HB_TRANSCRIPTION_URL", "").strip()
            and os.getenv("HB_TRANSCRIPTION_TOKEN", "").strip()
        )
        self._respond(200, {"configured": enabled})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._respond(400, {"detail": "Invalid audio request."})
            return
        if length <= 0 or length > MAX_AUDIO_BYTES:
            self._respond(413, {"detail": "Audio must be no larger than 8 MB."})
            return

        target = os.getenv("HB_TRANSCRIPTION_URL", "").strip()
        token = os.getenv("HB_TRANSCRIPTION_TOKEN", "").strip()
        try:
            parsed = urlsplit(target)
            if (parsed.scheme != "https" or not parsed.hostname or not token
                    or parsed.username or parsed.password or parsed.fragment):
                raise ValueError
        except ValueError:
            self._respond(503, {"detail": "A private speech transcription service is not configured."})
            return

        content_type = self.headers.get("Content-Type", "")
        if content_type.split(";", 1)[0].strip() not in {
            "audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/mpeg"
        }:
            self._respond(415, {"detail": "Unsupported audio format."})
            return

        request = Request(
            target,
            data=self.rfile.read(length),
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": content_type,
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=25) as response:
                body = response.read(16_385)
                status = response.status
            if len(body) > 16_384:
                self._respond(502, {"detail": "Transcription service returned an invalid response."})
                return
            payload = json.loads(body)
            transcript = payload.get("text") if isinstance(payload, dict) else None
            if not isinstance(transcript, str) or len(transcript) > 1000:
                self._respond(502, {"detail": "Transcription service returned an invalid response."})
                return
            self._respond(status, {"text": transcript})
        except HTTPError as exc:
            self._respond(502, {"detail": "Speech transcription is temporarily unavailable."})
        except (URLError, TimeoutError, OSError, json.JSONDecodeError):
            self._respond(503, {"detail": "Speech transcription is temporarily unavailable."})

    def _respond(self, status, value):
        body = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(self)")
        self.end_headers()
        self.wfile.write(body)

