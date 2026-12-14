# Entscheidungsvorlage: Pilot für das automatische Einordnen von Kundenanfragen

**Für:** Geschäftsführung eines Heizungsbauers (fiktiv, ca. 300 Mitarbeitende)
**Stand:** 14.12.2026 · **Hinweis:** Einschätzung aus Projektsicht, keine Rechtsberatung.

## Empfehlung

Den Workflow drei Monate als Pilot parallel zum bisherigen Ablauf betreiben. Das Modell macht Vorschläge, ein Mensch entscheidet weiterhin, wer wann zurückgerufen wird. Vor dem Einsatz mit echten Kundendaten sind vier Punkte Pflicht: bezahlte Gemini-Stufe, Verträge zur Auftragsverarbeitung, gehostete Instanz mit geschütztem Webhook, Fehlerpfad mit Prüfliste.

## Was der Prototyp zeigt (Tests vom 14.12.2026, fiktive Daten)

- **Kategorie:** im Testset 69/69 richtig (23 Fälle × 3 Läufe, Prompt v2).
- **Dringlichkeit:** 54/69 (78 %, vorher 51 %). Die Fehler liegen dort, wo Betriebswissen fehlt, z. B. eine Krankmeldung mit Kundenterminen am selben Tag. Deshalb Vorschlag statt Entscheidung.
- **Versteckte Anweisungen** in Nachrichten wurden in keinem Lauf befolgt. Kleine Stichprobe, kein Sicherheitsnachweis.
- **Keine Dubletten:** Wiederholte Zustellung derselben Anfrage erzeugt keinen zweiten Datensatz.
- **Stiller Fehler:** Fällt ein Baustein aus (getestet mit dem Normalisierungsdienst), bricht der Lauf ab und die Anfrage geht verloren, ohne dass der Absender es merkt. Das muss vor dem Betrieb behoben sein.
- **Notfälle:** Gasgeruch gehört nicht in einen Rückruf-Workflow. Gegenmaßnahme: Hinweis auf die Notrufnummer im Formular, solche Fälle sofort an einen Menschen.

## Rechtlicher Rahmen

**Unterschied in einem Satz:** Die DSGVO regelt den Umgang mit personenbezogenen Daten, egal ob KI im Spiel ist; der AI Act regelt KI-Systeme nach ihrem Risiko, egal ob personenbezogene Daten verarbeitet werden. Beide gelten nebeneinander.

**DSGVO**
- Personenbezogene Daten: Name, Telefonnummer, Nachrichtentext.
- Rechtsgrundlage (Einschätzung): Bearbeitung einer Anfrage des Kunden vor einem möglichen Vertrag (Art. 6 Abs. 1 lit. b).
- Datenminimierung (Art. 5 Abs. 1 lit. c): Name und Telefonnummer gehen nicht an das Sprachmodell (umgesetzt).
- Auftragsverarbeitung (Art. 28): Verträge mit allen Dienstleistern (Modellanbieter, Airtable, Hosting).
- Drittland: Google und Airtable sind US-Anbieter, Übermittlungsgrundlage prüfen.
- Gemini: Für Anwendungen, die Nutzern im EWR bereitgestellt werden, erlauben Googles Bedingungen nur die bezahlte Stufe. In der kostenlosen Stufe sollen laut Google keine personenbezogenen Daten verarbeitet werden. Der Prototyp nutzt nur fiktive Daten.
- Keine ausschließlich automatisierte Entscheidung (Art. 22): Das Modell schlägt vor, ein Mensch entscheidet.

**AI Act** (Stand nach der Digital-Omnibus-Verordnung (EU) 2026/1744, Amtsblatt 24.07.2026, in Kraft seit 27.07.2026)
- Verbotene Praktiken: nicht betroffen.
- Hochrisiko: Einordnen von Kundenanfragen gehört nach unserer Einschätzung nicht zu den Hochrisiko-Bereichen. Die Pflichten für eigenständige Hochrisiko-Systeme (Anhang III) gelten ohnehin erst ab 02.12.2027, für Hochrisiko-KI in Produkten (Anhang I) ab 02.08.2028.
- Transparenz (Art. 50, seit 02.08.2026): gilt, wenn Menschen direkt mit einer KI sprechen oder schreiben. Hier füllen Kunden ein Formular aus und sprechen nicht mit der KI, daher nach unserer Einschätzung nicht einschlägig. Würde später eine KI Anrufe annehmen, müssten Anrufer erfahren, dass sie mit einer KI sprechen.
- KI-Kompetenz (Art. 4): Der Omnibus hat die Pflicht abgeschwächt, aber für Anbieter und Betreiber nicht gestrichen (laut Kanzlei-Zusammenfassung des Endtexts; Wortlaut vor dem Einsatz prüfen). Praktisch: Mitarbeitende, die mit den Vorschlägen arbeiten, sollen wissen, was das System kann und wo es sich irrt.

## Nächste Schritte

1. Testset mit echten, anonymisierten Anfragen des Betriebs aufbauen, Zielwerte festlegen und einen Teil der Fälle bis zur Abnahme zurückhalten.
2. Dringlichkeitsregeln mit den Disponenten schärfen (Betriebswissen wie Krankmeldungen, Beschwerden, Fachkräftebedarf), als neue Prompt-Version gegen dieses Testset messen und nur übernehmen, wenn sie auch bei den zurückgehaltenen Fällen besser ist.
3. Pilot drei Monate parallel zum bisherigen Ablauf, Abweichungen zwischen Modellvorschlag und menschlicher Entscheidung messen.

## Quellen

- Gemini API Additional Terms (gültig ab 23.03.2026): https://ai.google.dev/gemini-api/terms
- Verordnung (EU) 2026/1744 (Digital Omnibus on AI), EUR-Lex: https://eur-lex.europa.eu/eli/reg/2026/1744/oj (Datum, Inkrafttreten und Fristen am 14.12.2026 geprüft; Fristen zusätzlich über Rat der EU und Kanzlei-Zusammenfassungen abgeglichen)
