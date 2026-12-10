"""Prüft die Benachrichtigung an den Vertrieb."""

from src.anreicherung import reichere_an
from src.lead import Lead
from src.qualifizierung import pruefbedarf, qualifiziere
from src.vertrieb import benachrichtigung


def baue(daten, konfig, verzeichnis, dublette=None):
    lead = Lead.aus_dict(daten)
    quali = qualifiziere(lead, konfig)
    anr = reichere_an(lead, konfig, verzeichnis)
    hinweise = pruefbedarf(lead, quali, anr, konfig)
    return benachrichtigung(lead, quali, anr, hinweise, dublette=dublette)


def test_betreff_nennt_einstufung_firma_und_score(konfig, verzeichnis, anfragen):
    nachricht = baue(anfragen[0], konfig, verzeichnis)
    assert nachricht["betreff"] == "[HEISS] Nordlicht Logistik GmbH – 95 Punkte"


def test_text_enthaelt_gruende_und_naechsten_schritt(konfig, verzeichnis, anfragen):
    text = baue(anfragen[0], konfig, verzeichnis)["text"]
    assert "Einstufung: heiss (95 Punkte)" in text
    assert "Preisanfrage (+15)" in text
    assert "Nächster Schritt: Vertrieb ruft innerhalb von 24 Stunden an." in text


def test_text_warnt_vor_dublette(konfig, verzeichnis, anfragen):
    text = baue(
        anfragen[0],
        konfig,
        verzeichnis,
        dublette={"grund": "gleiche E-Mail", "treffer": "anna.weber@x.de"},
    )["text"]
    assert "Achtung Dublette (gleiche E-Mail): anna.weber@x.de" in text


def test_text_listet_pruefbedarf(konfig, verzeichnis, anfragen):
    text = baue(anfragen[2], konfig, verzeichnis)["text"]
    assert "Vor dem Anlegen klären:" in text
    assert "Unternehmen fehlt" in text


def test_text_nennt_verneinte_signale(konfig, verzeichnis):
    text = baue(
        {
            "email": "a@beispiel-firma.de",
            "nachricht": "Wir brauchen kein Angebot und keine Demo.",
        },
        konfig,
        verzeichnis,
    )["text"]
    assert "verneint: Preisanfrage (0)" in text


def test_nachricht_wird_auf_300_zeichen_gekuerzt(konfig, verzeichnis):
    lang = "x" * 500
    text = baue({"email": "a@beispiel-firma.de", "nachricht": lang}, konfig, verzeichnis)[
        "text"
    ]
    assert "x" * 300 in text
    assert "x" * 301 not in text


def test_ohne_firma_steht_unbekanntes_unternehmen(konfig, verzeichnis, anfragen):
    nachricht = baue(anfragen[2], konfig, verzeichnis)
    assert "Unbekanntes Unternehmen" in nachricht["betreff"]
    assert "Unternehmen: Unbekanntes Unternehmen" in nachricht["text"]
