"""Ruft die Gemini-API direkt auf (ohne n8n), nur mit der Python-Standardbibliothek.

Der Schlüssel kommt aus der Umgebungsvariable GEMINI_API_KEY oder aus der Datei .env.
Er wird nie ausgegeben.
"""
import json
import os
import time
import urllib.error
import urllib.request

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{modell}:generateContent"

# Bei diesen Statuscodes lohnt sich ein neuer Versuch: zu viele Anfragen (429)
# oder vorübergehende Probleme beim Anbieter (500, 502, 503, 504).
# Bei 400 (Anfrage falsch) oder 401/403 (Schlüssel falsch) hilft Wiederholen nicht.
WIEDERHOLBAR = {429, 500, 502, 503, 504}


class GeminiFehler(Exception):
    def __init__(self, nachricht, status=None):
        super().__init__(nachricht)
        self.status = status


def schluessel_laden(env_pfad=".env"):
    """Liest GEMINI_API_KEY aus der Umgebung oder aus .env, ohne ihn auszugeben."""
    schluessel = os.environ.get("GEMINI_API_KEY")
    if schluessel:
        return schluessel
    if os.path.exists(env_pfad):
        with open(env_pfad, encoding="utf-8-sig") as datei:
            for zeile in datei:
                name, _, wert = zeile.strip().partition("=")
                if name.strip() == "GEMINI_API_KEY" and wert.strip():
                    return wert.strip().strip('"').strip("'")
    raise GeminiFehler("Kein GEMINI_API_KEY gefunden (weder Umgebungsvariable noch .env).")


def _wartezeit(fehlertext, versuch):
    """Nimmt die Wartezeit, die Google im Fehler vorschlägt (z. B. "30s"), sonst wächst sie."""
    try:
        details = json.loads(fehlertext)["error"].get("details", [])
        for d in details:
            if "retryDelay" in d:
                return float(d["retryDelay"].rstrip("s")) + 1
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return 5 * 2 ** versuch  # 5, 10, 20, 40 Sekunden


def text_aus_antwort(antwort):
    """Holt den Antworttext aus der JSON-Antwort der API."""
    kandidaten = antwort.get("candidates") or []
    if not kandidaten:
        grund = antwort.get("promptFeedback", {}).get("blockReason", "unbekannt")
        raise GeminiFehler(f"Keine Antwort vom Modell (Grund: {grund}).")
    teile = kandidaten[0].get("content", {}).get("parts", [])
    text = "".join(t.get("text", "") for t in teile if not t.get("thought"))
    if not text:
        raise GeminiFehler("Antwort enthält keinen Text.")
    return text


def anfragen(prompt, modell, schluessel, json_modus=True, max_versuche=4, timeout=60, warte=time.sleep):
    """Schickt einen Prompt an Gemini und gibt den Antworttext zurück.

    Wiederholt bei 429 und 5xx bis zu max_versuche-mal, sonst GeminiFehler mit Statuscode.
    """
    koerper = {"contents": [{"parts": [{"text": prompt}]}]}
    if json_modus:
        koerper["generationConfig"] = {"responseMimeType": "application/json"}
    daten = json.dumps(koerper).encode("utf-8")
    url = API_URL.format(modell=modell)

    for versuch in range(max_versuche):
        anfrage = urllib.request.Request(
            url,
            data=daten,
            method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": schluessel},
        )
        try:
            with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
                return text_aus_antwort(json.loads(antwort.read().decode("utf-8")))
        except urllib.error.HTTPError as fehler:
            fehlertext = fehler.read().decode("utf-8", errors="replace")
            if fehler.code in WIEDERHOLBAR and versuch < max_versuche - 1:
                sekunden = _wartezeit(fehlertext, versuch)
                print(f"  Status {fehler.code}, neuer Versuch in {sekunden:.0f} s …")
                warte(sekunden)
                continue
            try:
                kurz = json.loads(fehlertext)["error"]["message"]
            except (ValueError, KeyError, TypeError):
                kurz = fehlertext[:200]
            raise GeminiFehler(f"HTTP {fehler.code}: {kurz}", status=fehler.code) from None
        except urllib.error.URLError as fehler:
            if versuch < max_versuche - 1:
                print(f"  Keine Verbindung ({fehler.reason}), neuer Versuch …")
                warte(5 * 2 ** versuch)
                continue
            raise GeminiFehler(f"Keine Verbindung: {fehler.reason}") from None
    raise GeminiFehler("Zu viele Versuche.")
