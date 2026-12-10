"""Prüft Bewertung, Einstufung und Prüfbedarf."""

from dataclasses import replace

from src.konfig import Signal
from src.lead import Lead
from src.qualifizierung import einstufung, pruefbedarf, qualifiziere


def lead(**daten) -> Lead:
    daten.setdefault("email", "test@beispiel-firma.de")
    return Lead.aus_dict(daten)


def test_beispiel_leads_haben_erwartete_scores(konfig, anfragen):
    erwartet = {
        "Anna Weber": (95, "heiss"),
        "Jonas Berg": (45, "warm"),
        "Sofia Brandt": (5, "kalt"),
        "Mert Yilmaz": (0, "disqualifiziert"),
        "Klara Hoffmann": (50, "warm"),
        "A. Weber": (45, "warm"),
    }
    for eintrag in anfragen:
        lead_obj = Lead.aus_dict(eintrag)
        quali = qualifiziere(lead_obj, konfig)
        score, stufe = erwartet[lead_obj.name]
        assert (quali["score"], quali["einstufung"]) == (score, stufe)


def test_jeder_punkt_geht_auf_einen_grund_zurueck(konfig, anfragen):
    lead_obj = Lead.aus_dict(anfragen[0])
    quali = qualifiziere(lead_obj, konfig)
    assert sum(g["punkte"] for g in quali["gruende"]) == quali["score"] == quali["roh"]


def test_heisser_lead_hat_alle_signale(konfig, anfragen):
    quali = qualifiziere(Lead.aus_dict(anfragen[0]), konfig)
    gruende = {g["grund"] for g in quali["gruende"]}
    assert {
        "Preisanfrage",
        "Demo- oder Terminwunsch",
        "Budget genannt",
        "Entscheidungsbefugnis signalisiert",
        "Dringlichkeit",
        "Volumen genannt",
        "Geschäftliche E-Mail-Domain",
        "Firmenname genannt",
        "Telefon genannt",
        "Ausführliche Nachricht",
    } <= gruende


def test_bewerbung_wird_disqualifiziert(konfig, anfragen):
    quali = qualifiziere(Lead.aus_dict(anfragen[3]), konfig)
    assert quali["ausgeschlossen"] is True
    assert quali["score"] == 0
    assert quali["einstufung"] == "disqualifiziert"
    assert "Bewerbung" in quali["gruende"][0]["grund"]


def test_newsletter_wird_disqualifiziert(konfig):
    quali = qualifiziere(
        lead(nachricht="Bitte Newsletter abbestellen, danke."), konfig
    )
    assert quali["ausgeschlossen"] is True


def test_verneinter_ausschluss_greift_nicht(konfig):
    quali = qualifiziere(
        lead(nachricht="Das ist keine Bewerbung, wir brauchen ein Angebot."),
        konfig,
    )
    assert quali["ausgeschlossen"] is False
    assert "Preisanfrage" in {g["grund"] for g in quali["gruende"]}


def test_verneintes_signal_zaehlt_nicht(konfig):
    quali = qualifiziere(
        lead(nachricht="Wir brauchen kein Angebot und keine Demo."), konfig
    )
    gruende = {g["grund"] for g in quali["gruende"]}
    assert "Preisanfrage" not in gruende
    assert "Demo- oder Terminwunsch" not in gruende
    assert set(quali["verneinte_signale"]) == {
        "Preisanfrage",
        "Demo- oder Terminwunsch",
    }


def test_freemail_kostet_punkte(konfig):
    geschaeftlich = qualifiziere(lead(email="a@beispiel-firma.de"), konfig)
    privat = qualifiziere(lead(email="a@gmail.com"), konfig)
    assert "Freemail-Adresse" in {g["grund"] for g in privat["gruende"]}
    assert privat["score"] == geschaeftlich["score"] - 15


def test_kurze_nachricht_bekommt_keinen_bonus(konfig):
    quali = qualifiziere(lead(nachricht="Kurz."), konfig)
    assert "Ausführliche Nachricht" not in {g["grund"] for g in quali["gruende"]}


def test_ausfuehrliche_nachricht_bekommt_bonus(konfig):
    quali = qualifiziere(lead(nachricht="x" * 40), konfig)
    assert "Ausführliche Nachricht" in {g["grund"] for g in quali["gruende"]}


def test_score_wird_bei_100_gedeckelt(konfig):
    konfig_hoch = replace(
        konfig,
        signale=konfig.signale + (Signal("Extrapunkte", 60, "extrapunkte"),),
    )
    nachricht = (
        "extrapunkte Angebot Demo Budget dringend 40 Arbeitsplätze "
        "Geschäftsführung"
    )
    quali = qualifiziere(lead(nachricht=nachricht), konfig_hoch)
    assert quali["score"] == 100
    assert quali["roh"] == 145


def test_score_wird_nicht_negativ(konfig):
    konfig_streng = replace(konfig, freemail_punkte=-50, basis=0)
    quali = qualifiziere(lead(email="a@gmail.com", nachricht="Kurz."), konfig_streng)
    assert quali["score"] == 0


def test_einstufung_an_den_schwellen(konfig):
    assert einstufung(70, konfig) == "heiss"
    assert einstufung(69, konfig) == "warm"
    assert einstufung(40, konfig) == "warm"
    assert einstufung(39, konfig) == "kalt"


def test_naechster_schritt_passt_zur_einstufung(konfig, anfragen):
    for eintrag in anfragen:
        quali = qualifiziere(Lead.aus_dict(eintrag), konfig)
        assert quali["naechster_schritt"]


def test_pruefbedarf_meldet_fehlendes_unternehmen(konfig, anfragen):
    lead_obj = Lead.aus_dict(anfragen[2])  # Sofia, Freemail, kein Unternehmen
    quali = qualifiziere(lead_obj, konfig)
    hinweise = pruefbedarf(lead_obj, quali, {"status": "nicht_moeglich"}, konfig)
    assert "Unternehmen fehlt" in hinweise
    assert "Keine geschäftliche E-Mail-Adresse" in hinweise


def test_pruefbedarf_meldet_unbekannte_domain(konfig, anfragen):
    lead_obj = Lead.aus_dict(anfragen[4])  # Klara, Domain unbekannt
    quali = qualifiziere(lead_obj, konfig)
    hinweise = pruefbedarf(lead_obj, quali, {"status": "unbekannt"}, konfig)
    assert "Firmendaten nicht angereichert (Domain unbekannt)" in hinweise


def test_pruefbedarf_meldet_fehlendes_budget_bei_heiss(konfig):
    lead_obj = lead(
        unternehmen="Beispiel GmbH",
        telefon="+49 40 1",
        nachricht=(
            "Dringend Angebot für 40 Arbeitsplätze, bitte Demo, "
            "die Geschäftsführung entscheidet."
        ),
    )
    quali = qualifiziere(lead_obj, konfig)
    assert quali["einstufung"] == "heiss"
    hinweise = pruefbedarf(lead_obj, quali, {"status": "gefunden"}, konfig)
    assert "Budget nicht genannt" in hinweise


def test_pruefbedarf_ist_leer_bei_vollstaendigem_lead(konfig, anfragen):
    lead_obj = Lead.aus_dict(anfragen[0])
    quali = qualifiziere(lead_obj, konfig)
    anr = {"status": "gefunden", "firma": {"name": "Nordlicht Logistik GmbH"}}
    assert pruefbedarf(lead_obj, quali, anr, konfig) == []
