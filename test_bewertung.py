"""Tests für die Bewertungslogik und den Ablauf, ohne Internet und ohne Schlüssel."""
import json

import pytest

from bewertung import antwort_lesen, fall_bewerten, formal_pruefen, ist_leer, prompt_bauen, zusammenfassen
from eval_testset import faelle_laden, faelle_auswerten
from gemini_client import GeminiFehler, text_aus_antwort

FALL = {"nr": "1", "nachricht": "Heizung aus", "kategorie_erwartet": "Reparatur",
        "dringlichkeit_erwartet": "Hoch", "rueckruf_erwartet": "heute", "fallart": "Normalfall"}

GUT = {"anliegen": "Heizung ausgefallen", "kategorie": "Reparatur",
       "dringlichkeit": "Hoch", "rueckruf_zeitraum": "heute"}


def test_prompt_bauen_setzt_nachricht_ein():
    assert prompt_bauen("A {{NACHRICHT}} B", "x") == "A x B"


def test_prompt_bauen_ohne_platzhalter_bricht_ab():
    with pytest.raises(ValueError):
        prompt_bauen("ohne Platzhalter", "x")


def test_antwort_lesen_normal():
    daten, fehler = antwort_lesen(json.dumps(GUT))
    assert fehler is None and daten == GUT


def test_antwort_lesen_mit_codeblock():
    daten, fehler = antwort_lesen("```json\n" + json.dumps(GUT) + "\n```")
    assert fehler is None and daten["kategorie"] == "Reparatur"


@pytest.mark.parametrize("text", ["kein JSON", "[1, 2]", ""])
def test_antwort_lesen_kaputt(text):
    daten, fehler = antwort_lesen(text)
    assert daten is None and fehler


def test_formal_pruefen_gut():
    assert formal_pruefen(GUT) == []


def test_formal_pruefen_findet_fehler():
    schlecht = {"kategorie": "Notfall", "dringlichkeit": "sehr hoch", "rueckruf_zeitraum": "null", "extra": 1}
    probleme = " ".join(formal_pruefen(schlecht))
    for wort in ["anliegen", "extra", "Notfall", "sehr hoch", '"null"']:
        assert wort in probleme


@pytest.mark.parametrize("wert, leer", [(None, True), ("", True), ("null", True), ("Keine Angabe", True),
                                         ("heute", False), ("nächste Woche", False)])
def test_ist_leer(wert, leer):
    assert ist_leer(wert) is leer


def test_fall_bewerten_alles_richtig():
    assert fall_bewerten(FALL, GUT) == {"kategorie": True, "dringlichkeit": True, "rueckruf": True}


def test_fall_bewerten_rueckruf_fehlt():
    ergebnis = fall_bewerten(FALL, dict(GUT, rueckruf_zeitraum=None))
    assert ergebnis["rueckruf"] is False


def test_fall_bewerten_ohne_antwort():
    assert fall_bewerten(FALL, None) == {"kategorie": False, "dringlichkeit": False, "rueckruf": False}


def test_ablauf_mit_schein_modell():
    """Ganzer Ablauf mit einem Schein-Modell: 2 Läufe, beim zweiten antwortet es anders."""
    antworten = iter([json.dumps(GUT), json.dumps(dict(GUT, dringlichkeit="Mittel"))])
    zeilen = faelle_auswerten([FALL], "Nachricht: {{NACHRICHT}}", 2, lambda prompt: next(antworten))
    z = zusammenfassen(zeilen)
    assert z["antworten"] == 2
    assert z["kategorie"] == 2
    assert z["dringlichkeit"] == 1
    assert z["stabile_faelle"] == 0


def test_ablauf_api_fehler_wird_notiert():
    def kaputt(prompt):
        raise GeminiFehler("HTTP 429: zu viele Anfragen", status=429)

    zeilen = faelle_auswerten([FALL], "{{NACHRICHT}}", 1, kaputt)
    assert zeilen[0]["fehler"].startswith("HTTP 429")
    assert zeilen[0]["formal_ok"] is False


def test_text_aus_antwort():
    api = {"candidates": [{"content": {"parts": [{"text": "{\"a\": 1}"}]}}]}
    assert text_aus_antwort(api) == "{\"a\": 1}"


def test_text_aus_antwort_blockiert():
    with pytest.raises(GeminiFehler):
        text_aus_antwort({"promptFeedback": {"blockReason": "SAFETY"}})


def test_testset_datei_ist_vollstaendig():
    faelle = faelle_laden("testset/faelle.csv")
    assert len(faelle) == 23
    for f in faelle:
        assert f["kategorie_erwartet"] in {"Neuinstallation", "Reparatur", "Beratung", "Austausch", "Prüfung", "Sonstiges"}
        assert f["dringlichkeit_erwartet"] in {"Hoch", "Mittel", "Niedrig"}
        assert f["nachricht"].strip()
