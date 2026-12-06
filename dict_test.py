import json
from normalize import normalize_phone

# Der "Brief": so käme die Anfrage per Webhook an
brief = '{"vorgangs_id": "R-1042", "name": "Bäckerei Huber", "telefon": "+49 (0) 89 123456"}'

anfrage = json.loads(brief)                                  # Brief öffnen
anfrage["telefon_original"] = anfrage["telefon"]             # Original sichern
anfrage["telefon"] = normalize_phone(anfrage["telefon"])     # ablesen, bearbeiten, zurückschreiben
antwort = json.dumps(anfrage, ensure_ascii=False)            # wieder einpacken

print(antwort)