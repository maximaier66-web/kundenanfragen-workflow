import pytest

from normalize import normalize_phone


# Eingabe und erwartetes Ergebnis
FAELLE = [
    ("089 123456", "+4989123456"),
    ("+49 (0) 89 123456", "+4989123456"),
    ("0049 89 123456", "+4989123456"),
    ("+4989123456", "+4989123456"),
    ("0176 555 12", "+4917655512"),
    ("49 2323423", None),
    ("089/123456", "+4989123456"),
    ("089-123456", "+4989123456"),
    ("", None),
    ("abc", None),
    ("089.123456", "+4989123456")
]

# Neue Regeln
FAELLE += [
    (None, None),                  # Regel 1: None stürzt nicht ab
    ("+43 1 234567", None),        # Regel 2: andere Ländervorwahl
    ("0891234567890123", None),    # Regel 3: mehr als 15 Ziffern
]


@pytest.mark.parametrize("eingabe, erwartet", FAELLE)
def test_normalize_phone(eingabe, erwartet):
    assert normalize_phone(eingabe) == erwartet
