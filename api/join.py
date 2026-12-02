"""Same-origin Vercel token endpoint for the private live pilot."""
from http.server import BaseHTTPRequestHandler
import json

from fastapi import HTTPException
from pydantic import ValidationError

from live.api import Join, join as create_join


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._respond(400, {"detail": "Invalid request."})
            return
        if length <= 0 or length > 4096:
            self._respond(413, {"detail": "Invalid request size."})
            return
        try:
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object.")
            data = Join(**payload)
        except (ValueError, ValidationError, TypeError):
            self._respond(422, {"detail": "Adult and fictional-use consent are required."})
            return
        try:
            result = create_join(data)
        except HTTPException as exc:
            self._respond(exc.status_code, {"detail": exc.detail})
            return
        self._respond(200, result)

    def _respond(self, status, value):
        body = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Permissions-Policy", "camera=(), microphone=(self)")
        self.end_headers()
        self.wfile.write(body)

