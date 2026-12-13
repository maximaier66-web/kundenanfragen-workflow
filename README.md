# Kundenanfragen-Workflow (n8n · Gemini · Airtable)

Demo-Workflow für einen fiktiven Heizungsbauer: Kundenanfragen kommen per Webhook in n8n an, Gemini ordnet sie nach Kategorie und Dringlichkeit ein, die Telefonnummer wird in ein einheitliches Format gebracht, und alles landet ohne Dubletten in einer Airtable-Tabelle.

## Problem
Ein Heizungsbauer (fiktiv, ca. 300 Mitarbeitende) bekommt Anfragen über mehrere Kanäle. Jemand muss jede Nachricht lesen, einordnen und entscheiden, wer wann zurückruft. Dieser Workflow übernimmt das Einordnen. Die Entscheidung bleibt beim Menschen.

## Ablauf
1. **Webhook (n8n, Pfad `kundenanfrage`):** empfängt die Anfrage als JSON (`vorgang_id`, `quelle`, `name`, `telefon`, `nachricht`).
2. **Google Gemini:** liest nur die Nachricht und gibt JSON zurück: Anliegen, Kategorie (6 feste Werte), Dringlichkeit (Hoch/Mittel/Niedrig), Rückrufzeitraum.
3. **Telefon normalisieren (HTTP Request):** schickt die Telefonnummer an einen kleinen lokalen Python-Dienst (`normalize_service.py`). Er antwortet mit der normalisierten Nummer (z. B. `+49891234567`) und der unveränderten Originalnummer.
4. **Edit Fields:** Gemini antwortet mit Text; `JSON.parse` macht daraus einzelne Felder, die Airtable den Spalten zuordnen kann. Der Name kommt direkt aus dem Webhook, die Telefonnummer aus Schritt 3; die Originalnummer bleibt in `telefon_original` erhalten.
5. **Airtable:** „Create or update“ über `vorgang_id`.

## Designentscheidungen
- **Name und Telefon gehen nicht an Gemini.** Datenminimierung (weniger personenbezogene Daten beim Modellanbieter) und kein Risiko, dass das Modell Ziffern verändert.
- **Feste Werteliste statt freier Kategorien.** Erlaubte Werte stehen im Prompt und als Auswahlfeld in Airtable. Unklare Fälle landen bei „Sonstiges“ statt geraten zu werden.
- **Keine Dubletten:** Die `vorgang_id` vergibt der Absender, Airtable aktualisiert statt neu anzulegen (Upsert).
- **Python als eigener Dienst statt im Code-Knoten:** Meine lokale n8n-Installation (Version 2.48, npm unter Windows) konnte im Code-Knoten kein Python ausführen (Fehler „Python runner unavailable“). Deshalb ruft n8n die getestete Funktion per HTTP auf. So läuft im Workflow genau der Code, den die Tests prüfen.
- **Originalnummer bleibt erhalten:** Normalisieren überschreibt nicht; bei Zweifeln kann ein Mensch die ursprüngliche Eingabe sehen.
- **Workflow statt Agent:** Der Ablauf ist fest, nur die Einordnung übernimmt das Modell. Das ist einfacher zu testen und nachzuvollziehen.
- **Keine Zugangsdaten im Repo:** Schlüssel liegen in den n8n Credentials; der exportierte Workflow enthält nur Verweise darauf.

## Tests und Ergebnisse
- **Upsert:** 3 Läufe mit derselben `vorgang_id` → 1 Datensatz. Manuelle Änderung in Airtable wird beim nächsten Lauf überschrieben.
- **Testset (5 Fälle, richtige Antwort vorab festgelegt):** Kategorie 4/5, Dringlichkeit 1/5. Die Fehleranalyse zeigte Lücken in den Regeln (z. B. wird jede Reparatur als „Hoch“ eingestuft, auch ohne Eile). Nächster Schritt: Regeln schärfen und mit 20 Fällen vorher/nachher messen.
- **Versteckte Anweisung in der Nachricht** (Prompt Injection) wurde in 2 Läufen nicht befolgt. Kleine Stichprobe, kein Beweis.
- **`normalize.py`:** Normalisierung von Telefonnummern, 14 Tests mit pytest. Im Workflow eingebunden; Testlauf: `+49 (0) 89 1234567` → `+49891234567`, Original in `telefon_original`.

## Grenzen
- Fiktive Firma, fiktive Daten.
- Der Absender ist simuliert (Testanfragen per PowerShell, `vorgang_id` von Hand gesetzt).
- Läuft lokal; der Webhook hat keine Authentifizierung.
- Der Normalisierungsdienst muss parallel laufen. Was bei seinem Ausfall passiert, ist noch nicht getestet.
- Mit AI-Coding-Tools (Claude Code) gebaut. Aufbau, Entscheidungen und Tests habe ich selbst festgelegt und durchgeführt.

## Nächste Schritte
- Fehlerfall: Statuscodes, Wiederholungen, Prüfliste.
- Testset auf 20 Fälle erweitern.
- Ausbaustufe: Agent zur Rückrufvorbereitung, nur wenn der feste Ablauf nicht reicht.

## Dateien und Ausführen
- `n8n/kundenanfragen-eingang.json`: Workflow-Export (in n8n importieren, eigene Credentials für Gemini und Airtable anlegen)
- `normalize.py`, `test_normalize.py`: Normalisierung + Tests (`pytest`)
- `normalize_service.py`: lokaler Dienst für den Workflow. Vor dem Ausführen in einem eigenen Terminal starten: `python normalize_service.py` (lauscht nur auf `127.0.0.1:8765`)