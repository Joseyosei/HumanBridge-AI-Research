import os
import json
import base64
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from live import api
from live.config import personaplex_proxy_headers
from api.status import handler as VercelStatusHandler
from api.join import handler as VercelJoinHandler
from io import BytesIO

ENV={"HB_ENABLE_LIVE_DEMO":"yes",
     "LIVEKIT_URL":"wss://example.invalid","LIVEKIT_API_KEY":"test-key",
     "LIVEKIT_API_SECRET":"a-test-secret-long-enough-for-signing-only",
     "PERSONAPLEX_URL":"ws://127.0.0.1:8998","TAVUS_API_KEY":"test",
     "MODAL_PROXY_KEY":"wk-test-key","MODAL_PROXY_SECRET":"ws-test-secret",
     "TAVUS_FACE_ID":"fictional"}
class GateTest(unittest.TestCase):
    def setUp(self):
        api.issued_until=0
        self.client=TestClient(api.app)
    def test_disabled(self):
        with patch.dict(os.environ,{"HB_ENABLE_LIVE_DEMO":"no"}):
            self.assertFalse(self.client.get("/api/status").json()["configured"])
            self.assertEqual(self.client.post("/api/join",json={"consent":True,"adult":True}).status_code,503)
    def test_vercel_status_handler(self):
        handler = object.__new__(VercelStatusHandler)
        handler.wfile = BytesIO()
        handler.headers_sent = []
        handler.send_response = lambda code: setattr(handler, "status", code)
        handler.send_header = lambda name, value: handler.headers_sent.append((name, value))
        handler.end_headers = lambda: None
        with patch.dict(os.environ, ENV, clear=True):
            handler.do_GET()
        self.assertEqual(handler.status, 200)
        self.assertTrue(json.loads(handler.wfile.getvalue())["configured"])
        self.assertIn(("Cache-Control", "no-store"), handler.headers_sent)
    def test_vercel_join_handler_rejects_missing_consent(self):
        handler = object.__new__(VercelJoinHandler)
        body = b'{"consent":false,"adult":true}'
        handler.rfile = BytesIO(body)
        handler.wfile = BytesIO()
        handler.headers = {"Content-Length": str(len(body))}
        handler.headers_sent = []
        handler.send_response = lambda code: setattr(handler, "status", code)
        handler.send_header = lambda name, value: handler.headers_sent.append((name, value))
        handler.end_headers = lambda: None
        with patch.dict(os.environ, ENV, clear=True):
            handler.do_POST()
        self.assertEqual(handler.status, 403)
        self.assertEqual(json.loads(handler.wfile.getvalue())["detail"], "Adult fictional-demo consent is required.")
    def test_modal_proxy_configuration(self):
        values = {**ENV, "PERSONAPLEX_URL":"wss://model.modal.run"}
        with patch.dict(os.environ, values, clear=True):
            del os.environ["MODAL_PROXY_KEY"]
            del os.environ["MODAL_PROXY_SECRET"]
            self.assertFalse(api.configured())
            os.environ["MODAL_PROXY_KEY"] = "wk-test-key"
            self.assertFalse(api.configured())
            os.environ["MODAL_PROXY_SECRET"] = "ws-test-secret"
            self.assertTrue(api.configured())
            self.assertEqual(personaplex_proxy_headers(), {
                "Modal-Key":"wk-test-key", "Modal-Secret":"ws-test-secret"
            })
    def test_direct_endpoint_does_not_receive_modal_credentials(self):
        with patch.dict(os.environ, ENV, clear=True):
            self.assertEqual(personaplex_proxy_headers(), {})
        values = dict(ENV)
        values.pop("MODAL_PROXY_KEY")
        values.pop("MODAL_PROXY_SECRET")
        with patch.dict(os.environ, values, clear=True):
            self.assertTrue(api.configured())
            self.assertEqual(personaplex_proxy_headers(), {})
    def test_personaplex_url_validation(self):
        with patch.dict(os.environ, {**ENV, "PERSONAPLEX_URL":"https://model.example"}, clear=True):
            self.assertFalse(api.configured())
        with patch.dict(os.environ, {**ENV, "PERSONAPLEX_URL":"wss://model.example/nested"}, clear=True):
            self.assertFalse(api.configured())
    @patch.dict(os.environ,ENV)
    def test_consent_and_adult_gate(self):
        for data in ({"consent":False,"adult":True},
                     {"consent":True,"adult":False}):
            self.assertEqual(self.client.post("/api/join",json=data).status_code,403)
    @patch.dict(os.environ,ENV)
    def test_issue_and_limit(self):
        data={"consent":True,"adult":True}
        result=self.client.post("/api/join",json=data)
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(result.json()["url"],ENV["LIVEKIT_URL"])
        self.assertIn("token",result.json())
        self.assertEqual(result.headers["cache-control"],"no-store")
        self.assertEqual(self.client.post("/api/join",json=data).status_code,429)
    @patch.dict(os.environ,{**ENV,"HB_LIVEKIT_AGENT_DEPLOYMENT":"staging"})
    def test_join_targets_configured_livekit_deployment(self):
        result = self.client.post("/api/join",json={"consent":True,"adult":True})
        self.assertEqual(result.status_code,200,result.text)
        payload = json.loads(base64.urlsafe_b64decode(result.json()["token"].split(".")[1] + "==="))
        agent = payload["roomConfig"]["agents"][0]
        self.assertEqual(agent["agentName"],"humanbridge-live")
        self.assertEqual(agent["deployment"],"staging")
    def test_secrets_not_served(self):
        self.assertEqual(self.client.get("/.env.live").status_code,404)
        self.assertEqual(self.client.get("/live").status_code,200)
        self.assertNotIn("TAVUS_API_KEY",self.client.get("/live").text)

