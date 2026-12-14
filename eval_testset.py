"""Testset gegen Gemini laufen lassen und mit der Erwartung vergleichen.

Beispiele (im Projektordner):
    python eval_testset.py --prompt prompts/v1.txt --laeufe 3
    python eval_testset.py --prompt prompts/v2.txt --laeufe 3
    python eval_testset.py --prompt prompts/v1.txt --nur 1 5     (nur Fall 1 und 5)

Ergebnis: eine CSV-Datei pro Durchlauf in ergebnisse/ und eine Zeile in ergebnisse/uebersicht.csv.
"""
import argparse
import csv
import os
import time
from datetime import datetime

from bewertung import antwort_lesen, fall_bewerten, formal_pruefen, prompt_bauen, zusammenfassen
from gemini_client import GeminiFehler, anfragen, schluessel_laden

SPALTEN = [
    "nr", "lauf", "fallart",
    "kategorie_erwartet", "kategorie_ist", "treffer_kategorie",
    "dringlichkeit_erwartet", "dringlichkeit_ist", "treffer_dringlichkeit",
    "rueckruf_erwartet", "rueckruf_ist", "treffer_rueckruf",
    "formal_ok", "formal_probleme", "fehler", "antwort_roh",
]


def faelle_laden(pfad):
    with open(pfad, encoding="utf-8-sig", newline="") as datei:
        return list(csv.DictReader(datei, delimiter=";"))


def faelle_auswerten(faelle, vorlage, laeufe, frage_modell, pause=0.0, warte=time.sleep):
    """Schickt jeden Fall 'laeufe'-mal an das Modell und bewertet jede Antwort.

    frage_modell ist eine Funktion prompt -> Antworttext. So lässt sich das Ganze
    mit einem Schein-Modell testen, ohne Internet und ohne Schlüssel.
    """
    zeilen = []
    gesamt = len(faelle) * laeufe
    zaehler = 0
    for lauf in range(1, laeufe + 1):
        for fall in faelle:
            zaehler += 1
            print(f"[{zaehler}/{gesamt}] Fall {fall['nr']}, Lauf {lauf}")
            roh, fehler = "", ""
            try:
                roh = frage_modell(prompt_bauen(vorlage, fall["nachricht"]))
                daten, fehler = antwort_lesen(roh)
            except GeminiFehler as e:
                daten, fehler = None, str(e)
            probleme = formal_pruefen(daten) if daten is not None else []
            treffer = fall_bewerten(fall, daten)
            zeilen.append({
                "nr": fall["nr"], "lauf": lauf, "fallart": fall.get("fallart", ""),
                "kategorie_erwartet": fall["kategorie_erwartet"],
                "kategorie_ist": (daten or {}).get("kategorie"),
                "treffer_kategorie": treffer["kategorie"],
                "dringlichkeit_erwartet": fall["dringlichkeit_erwartet"],
                "dringlichkeit_ist": (daten or {}).get("dringlichkeit"),
                "treffer_dringlichkeit": treffer["dringlichkeit"],
                "rueckruf_erwartet": fall["rueckruf_erwartet"],
                "rueckruf_ist": (daten or {}).get("rueckruf_zeitraum"),
                "treffer_rueckruf": treffer["rueckruf"],
                "formal_ok": daten is not None and not probleme,
                "formal_probleme": " | ".join(probleme),
                "fehler": fehler or "",
                "antwort_roh": roh,
            })
            if pause and zaehler < gesamt:
                warte(pause)
    return zeilen


def ergebnisse_schreiben(zeilen, pfad):
    with open(pfad, "w", encoding="utf-8-sig", newline="") as datei:
        w = csv.DictWriter(datei, fieldnames=SPALTEN, delimiter=";")
        w.writeheader()
        w.writerows(zeilen)


def uebersicht_ergaenzen(pfad, zeitpunkt, prompt, modell, laeufe, z):
    neu = not os.path.exists(pfad)
    with open(pfad, "a", encoding="utf-8-sig" if neu else "utf-8", newline="") as datei:
        w = csv.writer(datei, delimiter=";")
        if neu:
            w.writerow(["zeitpunkt", "prompt", "modell", "laeufe", "faelle", "antworten", "fehler",
                        "formal_ok", "kategorie", "dringlichkeit", "rueckruf", "stabile_faelle"])
        w.writerow([zeitpunkt, prompt, modell, laeufe, z["faelle"], z["antworten"], z["fehler"],
                    z["formal_ok"], z["kategorie"], z["dringlichkeit"], z["rueckruf"], z["stabile_faelle"]])


def main():
    p = argparse.ArgumentParser(description="Testset gegen Gemini laufen lassen.")
    p.add_argument("--prompt", required=True, help="Prompt-Vorlage, z. B. prompts/v1.txt")
    p.add_argument("--faelle", default="testset/faelle.csv")
    p.add_argument("--laeufe", type=int, default=1, help="Wie oft jeder Fall läuft (für Stabilität: 3)")
    p.add_argument("--pause", type=float, default=6.0, help="Sekunden zwischen Anfragen (Limit der kostenlosen Stufe)")
    p.add_argument("--modell", default="gemini-3-flash-preview")
    p.add_argument("--nur", nargs="*", help="Nur diese Fallnummern")
    p.add_argument("--ordner", default="ergebnisse")
    a = p.parse_args()

    with open(a.prompt, encoding="utf-8") as datei:
        vorlage = datei.read()
    faelle = faelle_laden(a.faelle)
    if a.nur:
        faelle = [f for f in faelle if f["nr"] in a.nur]
    try:
        schluessel = schluessel_laden()
    except GeminiFehler as fehler:
        raise SystemExit(f"Abbruch: {fehler}")

    def frage_modell(prompt):
        return anfragen(prompt, a.modell, schluessel)

    print(f"{len(faelle)} Fälle x {a.laeufe} Läufe mit {a.prompt} an {a.modell}")
    zeilen = faelle_auswerten(faelle, vorlage, a.laeufe, frage_modell, pause=a.pause)

    os.makedirs(a.ordner, exist_ok=True)
    zeitpunkt = datetime.now().strftime("%Y-%m-%d_%H-%M")
    name = os.path.splitext(os.path.basename(a.prompt))[0]
    datei = os.path.join(a.ordner, f"{name}_{zeitpunkt}.csv")
    ergebnisse_schreiben(zeilen, datei)
    z = zusammenfassen(zeilen)
    uebersicht_ergaenzen(os.path.join(a.ordner, "uebersicht.csv"), zeitpunkt, name, a.modell, a.laeufe, z)

    n = z["antworten"]
    print()
    print(f"Ergebnis {name} ({z['faelle']} Fälle, {a.laeufe} Läufe, {n} Antworten, {z['fehler']} Fehler)")
    print(f"  Form in Ordnung:     {z['formal_ok']}/{n}")
    print(f"  Kategorie richtig:   {z['kategorie']}/{n}")
    print(f"  Dringlichkeit richtig: {z['dringlichkeit']}/{n}")
    print(f"  Rückruf richtig:     {z['rueckruf']}/{n}")
    print(f"  Stabile Fälle:       {z['stabile_faelle']}/{z['faelle']}")
    print(f"Details: {datei}")


if __name__ == "__main__":
    main()
