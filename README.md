# Kundenanfragen-Workflow (n8n · Gemini · Airtable · Python)

Demo-Workflow für einen fiktiven Heizungsbauer: Kundenanfragen kommen per Webhook in n8n an, Gemini ordnet sie nach Kategorie und Dringlichkeit ein, die Telefonnummer wird in ein einheitliches Format gebracht, und alles landet ohne Dubletten in einer Airtable-Tabelle. Ein Python-Skript misst die Qualität der Einordnung an einem Testset mit 23 Fällen.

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
- **Python als eigener Dienst statt im Code-Knoten:** Meine lokale n8n-Installation (Version 2.48, npm unter Windows) konnte im Code-Knoten kein Python ausführen. Deshalb ruft n8n die getestete Funktion per HTTP auf. So läuft im Workflow genau der Code, den die Tests prüfen.
- **Originalnummer bleibt erhalten:** Normalisieren überschreibt nicht; bei Zweifeln kann ein Mensch die ursprüngliche Eingabe sehen.
- **Workflow statt Agent:** Der Ablauf ist fest, nur die Einordnung übernimmt das Modell. Das ist einfacher zu testen und nachzuvollziehen.
- **Qualität messen statt nach Gefühl verbessern:** Prompt-Änderungen werden mit demselben Testset vorher/nachher verglichen, jeder Fall läuft 3-mal (das Modell antwortet nicht immer gleich).
- **Keine Zugangsdaten im Repo:** Schlüssel liegen in den n8n Credentials bzw. in einer lokalen `.env`; der exportierte Workflow enthält nur Verweise darauf.

## Testset: Prompt v1 vs. v2
`eval_testset.py` schickt jeden Fall aus `testset/faelle.csv` direkt per REST-API an Gemini (`gemini-3-flash-preview`) und vergleicht die Antwort mit der vorab festgelegten richtigen Antwort (Ground Truth). 23 Fälle: Normal-, Grenz- und Störfälle, darunter zwei versteckte Anweisungen (Prompt Injection) und eine englische Nachricht. Fälle 1–5 und 21–23 stammen von mir; 6–20 hat Claude entworfen, ich habe die Ground Truth vor dem ersten Lauf geprüft und bei 6 Fällen geändert. Für unklare Fälle habe ich einen Betriebskontext festgelegt (Wärmepumpen sind Kerngeschäft, der Betrieb sucht Fachkräfte, kein Interesse an Lead-Anbietern).

| 23 Fälle × 3 Läufe (14.12.2026) | v1 (Prompt aus n8n) | v2 (Regeln geschärft) |
|---|---|---|
| Gültiges JSON mit erlaubten Werten | 69/69 | 69/69 |
| Kategorie richtig | 63/69 | 69/69 |
| Dringlichkeit richtig | 35/69 (51 %) | 54/69 (78 %) |
| Rückruf richtig (nur: leer vs. gefüllt) | 64/69 | 63/69 |
| Fall in allen 3 Läufen gleich beantwortet | 22/23 | 23/23 |
| Dringlichkeit bei meinen 3 Fällen, die v2 nicht kannte | 8/9 | 6/9 |

**Was v2 geändert hat:** Definitionen für jede Kategorie, Dringlichkeitsregeln in fester Reihenfolge (Gefahr zuerst, „nicht eilig“ vor „Ausfall“, Verkaufschance, Verwaltung), ein Satz gegen Anweisungen in der Nachricht und „Terminwunsch ist kein Rückrufwunsch“.

**Fehleranalyse v1:** Die Fehler folgten drei Mustern: v1 vergibt nie „Niedrig“ (Rechnung, Werbung landen bei Mittel), „Reparatur → Hoch“ überstimmt ein ausdrückliches „nicht eilig“, Verkaufschancen bekommen keine hohe Dringlichkeit.

**Ehrliche Einordnung von v2:**
- Die restlichen Fehler (5 Fälle, in allen Läufen gleich) liegen genau dort, wo meine fachliche Einschätzung von den v2-Regeln abweicht, z. B. „Heizkörper kalt, aber nicht dringend“ = Mittel statt Niedrig, Bewerbung = Mittel wegen Fachkräftebedarf.
- Bei meinen drei Fällen, die v2 nicht kannte, wurde v2 schlechter als v1: Eine Krankmeldung eines Monteurs mit Kundenterminen am selben Tag stuft v2 als „Verwaltung → Niedrig“ ein. Das ist ein Zeichen von Overfitting: v2 und die Fälle 6–20 entstanden in derselben Sitzung. Deshalb habe ich v2 nicht weiter auf das Testset zugeschnitten.
- Kleine Stichprobe (23 Fälle, ein Modell, ein Tag). Die Zahlen zeigen Richtungen, keine belastbaren Quoten.
- Rückruf wird nur auf leer/gefüllt geprüft; ein gefülltes, aber falsches Feld zählt als Treffer.
- Beide versteckten Anweisungen wurden in keinem der 12 Läufe befolgt (v1 und v2). Kein Beweis für Sicherheit.

## Was nicht auf Anhieb funktioniert hat
- **Python im n8n-Code-Knoten:** Fehler „Python runner unavailable: Virtual environment is missing“. n8n 2 führt Python nur über einen separaten Task Runner aus, der in meiner npm-Installation unter Windows fehlte. Lösung: die getestete Funktion als kleinen lokalen HTTP-Dienst einbinden, statt sie in JavaScript nachzubauen (sonst zwei Kopien derselben Logik).
- **Dringlichkeit 1/5 im ersten Testset:** Die ersten Regeln klangen plausibel, trafen aber fast nie. Ursache waren Lücken in meinen eigenen Regeln, nicht das Modell. Das war der Anlass für das Testset-Skript und v2.
- **Push nach dem Umbenennen:** Ich habe die lokale Remote-Adresse auf den neuen Repo-Namen umgestellt, bevor das Repo auf GitHub tatsächlich umbenannt war → „Repository not found“. Reihenfolge: erst auf GitHub umbenennen, dann `git remote set-url`.

## Weitere Tests
- **Upsert:** 3 Läufe mit derselben `vorgang_id` → 1 Datensatz. Manuelle Änderung in Airtable wird beim nächsten Lauf überschrieben.
- **`normalize.py`:** 14 Tests mit pytest. Im Workflow eingebunden; Testlauf: `+49 (0) 89 1234567` → `+49891234567`, Original in `telefon_original`.
- **Fehlerfälle im Workflow (14.12.2026, Vorhersage jeweils vorher notiert):**
  - *Dienst aus:* Der HTTP-Knoten bricht ab („The service refused the connection“), Airtable bleibt unverändert. Weil der Webhook sofort antwortet, hat der Absender trotzdem schon „ok“ bekommen: Die Anfrage geht verloren und ist nur unter „Executions“ in n8n sichtbar. Gemini wurde vorher schon aufgerufen.
  - *Ungültige Eingabe:* Der Dienst antwortet jetzt mit Status 400 und einer klaren Meldung, wenn `telefon` fehlt, leer oder kein Text ist oder die Anfrage kein gültiges JSON ist (vorher: immer 200 bzw. Absturz ohne Antwort). Test in n8n mit leerem Feld: Knoten zeigt `400 - {"fehler": "Feld telefon fehlt, ist leer oder kein Text."}`. Eine ausländische Nummer bleibt bewusst 200 mit `telefon: null` (fachlicher Fall, kein Eingabefehler).
  - *Retry On Fail* im HTTP-Knoten ist aus. Wiederholen hilft bei kurzen Ausfällen, nicht bei 400 (gleiche Eingabe, gleicher Fehler). Nicht getestet.
- **Testset-Skript:** 23 Tests (`test_bewertung.py`) für Bewertungslogik, Wiederholungen bei Fehlern (429/5xx) und das Laden des Testsets, ohne Internet über ein Schein-Modell.

## Grenzen
- Fiktive Firma, fiktive Daten.
- Der Absender ist simuliert (Testanfragen per PowerShell, `vorgang_id` von Hand gesetzt).
- Läuft lokal; der Webhook hat keine Authentifizierung.
- Der Normalisierungsdienst muss parallel laufen. Fällt er aus, bricht der Lauf ab und die Anfrage geht ohne Hinweis an den Absender verloren (getestet, siehe oben). Es gibt noch keinen Fehlerpfad.
- Das Modell kennt das aktuelle Datum nicht („Termin am Donnerstag verschieben“ kann es nicht als heute erkennen).
- Gemini-Preview-Modell: Verhalten kann sich ändern; für einen echten Einsatz eine stabile Version wählen und das Testset erneut laufen lassen.
- Mit AI-Coding-Tools (Claude Code, Claude) gebaut. Aufbau, Entscheidungen, Ground Truth und Tests habe ich selbst festgelegt bzw. ausgeführt.

## Nächste Schritte
- v3 mit dem festgelegten Betriebskontext, gemessen an **neuen** Fällen, die beim Schreiben des Prompts niemand kannte.
- Feld `verdacht_manipulation` (ja/nein): Verdacht auf versteckte Anweisungen per fester Prüfung im Code markieren, ein Mensch sieht nach. Nicht als eigene Kategorie, weil dieselbe Nachricht trotzdem eine echte Anfrage enthalten kann.
- Status „kein Rückruf nötig“ (leere Nachrichten, Werbung).
- Aktuelles Datum und Uhrzeit an das Modell übergeben.
- Fehlerpfad: Im HTTP-Knoten „On Error → Continue (using error output)“ und fehlgeschlagene Anfragen trotzdem mit Status „Prüfen“ in Airtable schreiben, damit ein Mensch sie sieht. Retry nur für Verbindungsfehler.

## Dateien und Ausführen
- `n8n/kundenanfragen-eingang.json`: Workflow-Export (in n8n importieren, eigene Credentials für Gemini und Airtable anlegen)
- `normalize.py`, `test_normalize.py`: Normalisierung + Tests
- `normalize_service.py`: lokaler Dienst für den Workflow. Vor dem Ausführen in einem eigenen Terminal starten: `python normalize_service.py` (lauscht nur auf `127.0.0.1:8765`)
- `eval_testset.py` (Aufruf), `bewertung.py` (Bewertung), `gemini_client.py` (API-Aufruf mit Wiederholungen), `test_bewertung.py`
- `prompts/v1.txt`, `prompts/v2.txt`: die verglichenen Prompts
- `testset/faelle.csv`: 23 Fälle mit Ground Truth
- `ergebnisse/`: Einzelergebnisse je Lauf und `uebersicht.csv`
- `docs/decision-memo.md`: Entscheidungsvorlage für einen Pilot inkl. DSGVO und AI Act

```
pip install pytest
python -m pytest
# Gemini-Schlüssel in .env: GEMINI_API_KEY=...
python eval_testset.py --prompt prompts/v1.txt --laeufe 3
python eval_testset.py --prompt prompts/v2.txt --laeufe 3
```
