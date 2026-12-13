"""Kleiner lokaler Dienst: normalisiert Telefonnummern für den n8n-Workflow.

Start:  python normalize_service.py
Aufruf: POST http://127.0.0.1:8765/normalize  mit JSON {"telefon": "..."}
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from normalize import normalize_phone

HOST = "127.0.0.1"  # nur dieser Rechner, nicht im Netzwerk erreichbar
PORT = 8765


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        laenge = int(self.headers.get("Content-Length", 0))
        daten = json.loads(self.rfile.read(laenge))
        original = daten.get("telefon")
        self.antworten(200, {
            "telefon_original": original,
            "telefon": normalize_phone(original),
        })

    def antworten(self, status, inhalt):
        koerper = json.dumps(inhalt, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(koerper)))
        self.end_headers()
        self.wfile.write(koerper)


if __name__ == "__main__":
    print(f"Normalisierer läuft auf http://{HOST}:{PORT}/normalize (Strg+C beendet)")
    HTTPServer((HOST, PORT), Handler).serve_forever()
