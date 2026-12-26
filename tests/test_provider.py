"""Exercise real SDK serialization against a local HTTP fixture."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from google import genai

from app import rag


def test_sdk_contract(monkeypatch):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(payload)
            if "batchEmbedContents" in self.path:
                result = {"embeddings": [{"values": [0.25] * 768}]}
            else:
                result = {
                    "candidates": [
                        {
                            "content": {
                                "parts": [{"text": json.dumps({"supported": True})}],
                                "role": "model",
                            }
                        }
                    ]
                }
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def local():
            return genai.Client(
                api_key="fixture",
                http_options={
                    "base_url": f"http://127.0.0.1:{server.server_port}",
                    "timeout": 3000,
                },
            )

        monkeypatch.setenv("MODE", "gemini")
        monkeypatch.setattr(rag, "provider", local)
        try:
            assert len(json.loads(rag.embed("VPN"))) == 768
            assert rag.supported("How do I connect to VPN?", rag.chunks()["VPN"])
            assert requests[0]["requests"][0]["outputDimensionality"] == 768
            assert (
                requests[1]["generationConfig"]["responseMimeType"]
                == "application/json"
            )
        finally:
            server.shutdown()
            thread.join()
