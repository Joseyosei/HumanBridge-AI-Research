"""Same-origin, server-side event search. API keys stay in server env."""
from http.server import BaseHTTPRequestHandler
import json

from live.events import EventSourceError, search_events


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
                raise ValueError
            keyword = payload.get("keyword", "")
            city = payload.get("city", "")
            country_code = payload.get("countryCode", "")
            if not all(isinstance(value, str) for value in (keyword, city, country_code)):
                raise ValueError
            result = search_events(keyword, city, country_code)
        except (ValueError, TypeError, json.JSONDecodeError):
            self._respond(422, {"detail": "Enter an interest, city and country."})
            return
        except EventSourceError as exc:
            self._respond(502, {"detail": str(exc)})
            return
        self._respond(200, result)

    def _respond(self, status, value):
        body = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

