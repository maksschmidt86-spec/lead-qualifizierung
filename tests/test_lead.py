"""Prüft das Einlesen und Normalisieren von Leads."""

import pytest

from src.lead import Lead, LeadFehler


def test_lead_wird_normalisiert():
    lead = Lead.aus_dict(
        {
            "email": "  Anna.Weber@Example.DE ",
            "name": "Anna Weber",
            "unternehmen": " Beispiel GmbH ",
            "nachricht": "  Hallo  ",
        }
    )
    assert lead.email == "anna.weber@example.de"
    assert lead.unternehmen == "Beispiel GmbH"
    assert lead.nachricht == "Hallo"


def test_ohne_email_und_telefon_wird_abgelehnt():
    with pytest.raises(LeadFehler, match="E-Mail oder Telefon"):
        Lead.aus_dict({"name": "Nur ein Name"})


def test_ungueltige_email_wird_abgelehnt():
    with pytest.raises(LeadFehler, match="ungültig"):
        Lead.aus_dict({"email": "keine-adresse"})


def test_telefon_allein_reicht():
    lead = Lead.aus_dict({"telefon": "+49 30 123456"})
    assert lead.email == ""
    assert lead.domain == ""
    assert lead.telefon == "+49 30 123456"


def test_domain_wird_abgeleitet():
    lead = Lead.aus_dict({"email": "a@nordlicht-logistik.de"})
    assert lead.domain == "nordlicht-logistik.de"


def test_vor_und_nachname():
    lead = Lead.aus_dict({"email": "a@b.de", "name": "Anna Maria Weber"})
    assert lead.vorname == "Anna Maria"
    assert lead.nachname == "Weber"


def test_einzelner_name_hat_keinen_nachnamen():
    lead = Lead.aus_dict({"email": "a@b.de", "name": "Anna"})
    assert lead.vorname == "Anna"
    assert lead.nachname == ""


def test_anzeigename_faellt_auf_email_zurueck():
    assert Lead.aus_dict({"email": "a@b.de"}).anzeigename == "a@b.de"


def test_anzeigename_faellt_auf_telefon_zurueck():
    assert Lead.aus_dict({"telefon": "+49 30 1"}).anzeigename == "+49 30 1"


def test_als_dict_enthaelt_alle_felder():
    lead = Lead.aus_dict({"email": "a@b.de", "quelle": "Messe"})
    daten = lead.als_dict()
    assert set(daten) == {
        "name",
        "email",
        "unternehmen",
        "telefon",
        "quelle",
        "nachricht",
    }
    assert daten["quelle"] == "Messe"


def test_nicht_objekt_wird_abgelehnt():
    with pytest.raises(LeadFehler, match="JSON-Objekt"):
        Lead.aus_dict(["keine", "liste"])  # type: ignore[arg-type]
