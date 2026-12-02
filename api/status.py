"""Same-origin Vercel status endpoint for the private live pilot."""
from http.server import BaseHTTPRequestHandler
import json

from live.api import configured


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({
            "configured": configured(),
            "mode": "supervised-fictional-demonstration",
            "maxSeconds": 180,
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Permissions-Policy", "camera=(), microphone=(self)")
        self.end_headers()
        self.wfile.write(body)

