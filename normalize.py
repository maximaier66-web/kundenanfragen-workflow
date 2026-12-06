import re


def normalize_phone(nummer):
    # None oder leerer Text: nichts zu tun
    if not nummer:
        return None

    # 1. Nur Ziffern und + behalten
    nummer = re.sub(r"[^0-9+]", "", nummer)

    # 2. 00 am Anfang wird zu +
    if nummer.startswith("00"):
        nummer = "+" + nummer[2:]

    # 3. Eine 0 direkt nach +49 löschen
    if nummer.startswith("+490"):
           nummer = "+49" + nummer[4:]

    # 4. Führende 0 durch +49 ersetzen
    if nummer.startswith("0"):
        nummer = "+49" + nummer[1:]

    # Andere Ländervorwahl als +49: nicht unsere Nummer
    if not nummer.startswith("+49"):
        return None

    # Mehr als 15 Ziffern (inklusive 49) ist keine gültige Nummer
    if len(nummer) - 1 > 15:
        return None

    # 5. Gültig nur als +49 mit mindestens 6 Ziffern danach
    if re.fullmatch(r"\+49\d{6,}", nummer):
        return nummer
    return None
