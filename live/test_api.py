import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from live import api

ENV={"HB_ENABLE_LIVE_DEMO":"yes","HB_DEMO_CODE":"fictional-code-for-test",
     "LIVEKIT_URL":"wss://example.invalid","LIVEKIT_API_KEY":"test-key",
     "LIVEKIT_API_SECRET":"a-test-secret-long-enough-for-signing-only",
     "PERSONAPLEX_URL":"ws://127.0.0.1:8998","TAVUS_API_KEY":"test",
     "TAVUS_FACE_ID":"fictional"}
class GateTest(unittest.TestCase):
    def setUp(self):
        api.issued_until=0
        self.client=TestClient(api.app)
    def test_disabled(self):
        with patch.dict(os.environ,{"HB_ENABLE_LIVE_DEMO":"no"}):
            self.assertFalse(self.client.get("/api/status").json()["configured"])
            self.assertEqual(self.client.post("/api/join",json={"consent":True,"adult":True,"code":"x"}).status_code,503)
    @patch.dict(os.environ,ENV)
    def test_consent_and_code(self):
        for data in ({"consent":False,"adult":True,"code":ENV["HB_DEMO_CODE"]},
                     {"consent":True,"adult":False,"code":ENV["HB_DEMO_CODE"]},
                     {"consent":True,"adult":True,"code":"bad"}):
            self.assertEqual(self.client.post("/api/join",json=data).status_code,403)
    @patch.dict(os.environ,ENV)
    def test_issue_and_limit(self):
        data={"consent":True,"adult":True,"code":ENV["HB_DEMO_CODE"]}
        result=self.client.post("/api/join",json=data)
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(result.json()["url"],ENV["LIVEKIT_URL"])
        self.assertIn("token",result.json())
        self.assertEqual(result.headers["cache-control"],"no-store")
        self.assertEqual(self.client.post("/api/join",json=data).status_code,429)
    def test_secrets_not_served(self):
        self.assertEqual(self.client.get("/.env.live").status_code,404)
        self.assertEqual(self.client.get("/live").status_code,200)
        self.assertNotIn("TAVUS_API_KEY",self.client.get("/live").text)
