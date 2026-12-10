"""Prüft CRM-Nutzlasten und Dublettenerkennung (ohne Netzwerk)."""

import pytest

from src.anreicherung import reichere_an
from src.crm import baue_payloads, finde_dublette
from src.lead import Lead
from src.qualifizierung import qualifiziere


def aufbereiten(daten, konfig, verzeichnis):
    lead = Lead.aus_dict(daten)
    quali = qualifiziere(lead, konfig)
    anr = reichere_an(lead, konfig, verzeichnis)
    return lead, quali, anr


def test_hubspot_nutzlast_hat_score_und_firmendaten(konfig, verzeichnis, anfragen):
    lead, quali, anr = aufbereiten(anfragen[0], konfig, verzeichnis)
    nutzlast = baue_payloads(lead, quali, anr, konfig)
    props = nutzlast["properties"]
    assert props["email"] == "anna.weber@nordlicht-logistik.de"
    assert props["firstname"] == "Anna"
    assert props["lastname"] == "Weber"
    assert props["company"] == "Nordlicht Logistik GmbH"
    assert props["lead_score"] == "95"
    assert props["lead_einstufung"] == "heiss"
    assert props["lifecyclestage"] == "lead"
    assert props["industry"] == "Logistik"
    assert props["city"] == "Hamburg"
    assert props["numberofemployees"] == "240"


def test_hubspot_gruende_ohne_grundwert(konfig, verzeichnis, anfragen):
    lead, quali, anr = aufbereiten(anfragen[0], konfig, verzeichnis)
    gruende = baue_payloads(lead, quali, anr, konfig)["properties"]["lead_gruende"]
    assert "Preisanfrage" in gruende
    assert "Grundwert" not in gruende


def test_disqualifizierter_lead_bekommt_keine_nutzlast(konfig, verzeichnis, anfragen):
    lead, quali, anr = aufbereiten(anfragen[3], konfig, verzeichnis)
    assert baue_payloads(lead, quali, anr, konfig) is None


def test_leere_werte_werden_weggelassen(konfig, verzeichnis, anfragen):
    lead, quali, anr = aufbereiten(anfragen[2], konfig, verzeichnis)  # Sofia
    props = baue_payloads(lead, quali, anr, konfig)["properties"]
    assert "phone" not in props
    assert "industry" not in props
    assert props["email"] == "sofia.brandt@gmail.com"


def test_pipedrive_nutzlast(konfig, verzeichnis, anfragen):
    lead, quali, anr = aufbereiten(anfragen[0], konfig, verzeichnis)
    nutzlast = baue_payloads(lead, quali, anr, konfig, ziel="pipedrive")
    person = nutzlast["person"]["item"]
    assert person["name"] == "Anna Weber"
    assert person["visible_to"] == 3
    assert person["email"] == [
        {"value": "anna.weber@nordlicht-logistik.de", "primary": True, "label": "work"}
    ]
    assert person["phone"][0]["value"] == "+49 40 1234567"
    assert person["custom_fields"]["lead_score"] == 95
    assert nutzlast["organization"]["item"]["name"] == "Nordlicht Logistik GmbH"
    assert nutzlast["organization"]["item"]["address"] == "Hamburg"


def test_pipedrive_ohne_firma_hat_keine_organisation(konfig, verzeichnis, anfragen):
    lead, quali, anr = aufbereiten(anfragen[2], konfig, verzeichnis)  # Sofia
    nutzlast = baue_payloads(lead, quali, anr, konfig, ziel="pipedrive")
    assert nutzlast["organization"] is None


def test_unbekanntes_crm_ziel_wirft_fehler(konfig, verzeichnis, anfragen):
    lead, quali, anr = aufbereiten(anfragen[0], konfig, verzeichnis)
    with pytest.raises(ValueError, match="Unbekanntes CRM-Ziel"):
        baue_payloads(lead, quali, anr, konfig, ziel="salesforce")


def test_dublette_ueber_email_ignoriert_gross_klein(konfig):
    lead = Lead.aus_dict({"email": "Anna.Weber@Nordlicht-Logistik.de"})
    treffer = finde_dublette(
        lead, [{"email": "anna.weber@nordlicht-logistik.de", "unternehmen": "X"}]
    )
    assert treffer["grund"] == "gleiche E-Mail"


def test_dublette_ueber_unternehmen_normalisiert(konfig):
    lead = Lead.aus_dict(
        {"email": "neu@beispiel.de", "unternehmen": "Nordlicht Logistik GmbH"}
    )
    treffer = finde_dublette(
        lead, [{"email": "alt@beispiel.de", "unternehmen": "nordlicht logistik gmbh"}]
    )
    assert treffer["grund"] == "gleiches Unternehmen"


def test_keine_dublette_bei_neuem_lead(konfig, anfragen):
    lead = Lead.aus_dict(anfragen[1])
    assert finde_dublette(lead, [{"email": "andere@firma.de"}]) is None


def test_kaputte_dublettenliste_wird_ignoriert(konfig, anfragen):
    lead = Lead.aus_dict(anfragen[1])
    assert finde_dublette(lead, None) is None  # type: ignore[arg-type]
    assert finde_dublette(lead, ["kein objekt"]) is None  # type: ignore[list-item]
