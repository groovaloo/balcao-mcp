"""Real portal, real MCP server over stdio, real headless browser; only the model is scripted."""
import asyncio
import json
import os
import tempfile
import threading
import unittest
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.parse import urlencode

from cryptography.fernet import Fernet

from assistant.__main__ import ask
from portal.server import create_server
from tools import vault


class EndToEndTest(unittest.TestCase):
    def setUp(self):
        self.server = create_server(0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.tmp = tempfile.TemporaryDirectory()
        url = f"http://127.0.0.1:{self.server.server_port}"
        os.environ.update(BALCAO_URL=url, BALCAO_DATA=self.tmp.name,
                          BALCAO_KEY=Fernet.generate_key().decode())
        # The test plays the person signing in.
        jar = CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        opener.open(f"{url}/login", urlencode({"user": "demo", "password": "demo"}).encode())
        vault.save("default", [{"name": c.name, "value": c.value, "domain": "127.0.0.1", "path": "/"}
                               for c in jar])

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def ask(self, approve):
        replies = iter([
            {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "type": "function", "function": {
                "name": "classify_invoice",
                "arguments": json.dumps({"invoice_id": "F-102", "category": "education"})}}]},
            {"role": "assistant", "content": "Done."},
        ])
        return asyncio.run(ask("classify F-102", confirm=lambda n, a: approve,
                               llm=lambda m, t: next(replies)))

    def categories(self):
        return [i["category"] for i in self.server.data["invoices"].values()]

    def test_approved_change_reaches_the_portal(self):
        self.ask(approve=True)
        self.assertEqual(self.categories(), ["", "education"])

    def test_refused_change_does_not(self):
        self.ask(approve=False)
        self.assertEqual(self.categories(), ["", ""])

    def test_session_is_not_stored_in_clear(self):
        stored = Path(self.tmp.name, "default.session").read_bytes()
        self.assertNotIn(b"session", stored)
        with self.assertRaises(ValueError):
            vault.load("../etc")


if __name__ == "__main__":
    unittest.main()
