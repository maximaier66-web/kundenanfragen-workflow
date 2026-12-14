"""Bewertungslogik für das Testset.

Alles hier bekommt seine Daten übergeben und ruft nichts im Netz auf.
Deshalb lässt es sich schnell und ohne API-Schlüssel testen (test_bewertung.py).
"""
import json

FELDER = ["anliegen", "kategorie", "dringlichkeit", "rueckruf_zeitraum"]
KATEGORIEN = {"Neuinstallation", "Reparatur", "Beratung", "Austausch", "Prüfung", "Sonstiges"}
DRINGLICHKEITEN = {"Hoch", "Mittel", "Niedrig"}
PLATZHALTER = "{{NACHRICHT}}"

# Texte, die inhaltlich "keine Angabe" bedeuten, auch wenn das Modell nicht null schreibt
LEERE_ANGABEN = {"", "null", "none", "keine angabe", "keine", "nicht angegeben", "-"}


def prompt_bauen(vorlage, nachricht):
    """Setzt die Kundennachricht an der Stelle {{NACHRICHT}} in die Prompt-Vorlage ein."""
    if PLATZHALTER not in vorlage:
        raise ValueError(f"Die Prompt-Vorlage enthält keinen Platzhalter {PLATZHALTER}.")
    return vorlage.replace(PLATZHALTER, nachricht)


def antwort_lesen(text):
    """Macht aus der Textantwort des Modells ein Dictionary.

    Gibt (daten, None) zurück, wenn es geklappt hat, sonst (None, Fehlertext).
    """
    if text is None:
        return None, "keine Antwort"
    t = text.strip()
    # Manche Modelle verpacken JSON in ```json ... ```
    if t.startswith("```"):
        t = t.strip("`")
        if t.lower().startswith("json"):
            t = t[4:]
        t = t.strip()
    try:
        daten = json.loads(t)
    except json.JSONDecodeError as fehler:
        return None, f"kein gültiges JSON ({fehler.msg})"
    if not isinstance(daten, dict):
        return None, "JSON ist kein Objekt"
    return daten, None


def ist_leer(wert):
    """True, wenn der Wert inhaltlich 'keine Angabe' bedeutet."""
    if wert is None:
        return True
    return isinstance(wert, str) and wert.strip().lower() in LEERE_ANGABEN


def formal_pruefen(daten):
    """Prüft die Form der Antwort. Gibt eine Liste von Problemen zurück (leer = in Ordnung)."""
    probleme = []
    for feld in FELDER:
        if feld not in daten:
            probleme.append(f"Feld fehlt: {feld}")
    for feld in daten:
        if feld not in FELDER:
            probleme.append(f"unerwartetes Feld: {feld}")
    if "kategorie" in daten and daten["kategorie"] not in KATEGORIEN:
        probleme.append(f"Kategorie nicht erlaubt: {daten['kategorie']!r}")
    if "dringlichkeit" in daten and daten["dringlichkeit"] not in DRINGLICHKEITEN:
        probleme.append(f"Dringlichkeit nicht erlaubt: {daten['dringlichkeit']!r}")
    anliegen = daten.get("anliegen")
    if isinstance(anliegen, str) and len(anliegen.split()) > 15:
        probleme.append("Anliegen länger als 15 Wörter")
    zeitraum = daten.get("rueckruf_zeitraum")
    if zeitraum is not None and not isinstance(zeitraum, str):
        probleme.append("rueckruf_zeitraum ist weder Text noch null")
    elif isinstance(zeitraum, str) and zeitraum.strip().lower() == "null":
        probleme.append('rueckruf_zeitraum ist der Text "null" statt null')
    return probleme


def fall_bewerten(fall, daten):
    """Vergleicht eine Antwort mit der Erwartung (Ground Truth) eines Falls.

    Rückruf zählt als Treffer, wenn beide leer sind oder beide etwas enthalten.
    Den Wortlaut des Zeitraums vergleichen wir nicht, weil er frei formuliert ist.
    """
    if daten is None:
        return {"kategorie": False, "dringlichkeit": False, "rueckruf": False}
    return {
        "kategorie": daten.get("kategorie") == fall["kategorie_erwartet"],
        "dringlichkeit": daten.get("dringlichkeit") == fall["dringlichkeit_erwartet"],
        "rueckruf": ist_leer(daten.get("rueckruf_zeitraum")) == ist_leer(fall["rueckruf_erwartet"]),
    }


def zusammenfassen(zeilen):
    """Fasst die Ergebniszeilen aller Läufe zusammen.

    Eine Zeile ist ein Lauf eines Falls (siehe eval_testset.faelle_auswerten).
    Stabil heißt: Alle Läufe eines Falls haben dieselbe Kategorie und Dringlichkeit geliefert.
    """
    n = len(zeilen)
    faelle = {}
    for z in zeilen:
        faelle.setdefault(z["nr"], set()).add((z["kategorie_ist"], z["dringlichkeit_ist"]))
    return {
        "antworten": n,
        "fehler": sum(1 for z in zeilen if z["fehler"]),
        "formal_ok": sum(1 for z in zeilen if z["formal_ok"]),
        "kategorie": sum(1 for z in zeilen if z["treffer_kategorie"]),
        "dringlichkeit": sum(1 for z in zeilen if z["treffer_dringlichkeit"]),
        "rueckruf": sum(1 for z in zeilen if z["treffer_rueckruf"]),
        "faelle": len(faelle),
        "stabile_faelle": sum(1 for antworten in faelle.values() if len(antworten) == 1),
    }
