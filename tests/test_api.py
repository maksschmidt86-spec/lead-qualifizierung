"""Prüft den HTTP-Dienst mit dem Flask-Testclient."""

import pytest

from src.api import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_health(client):
    antwort = client.get("/health")
    assert antwort.status_code == 200
    daten = antwort.get_json()
    assert daten["status"] == "ok"
    assert daten["firmen"] == 3
    assert daten["crm"] == "hubspot"


def test_fehlender_lead_ergibt_400(client):
    antwort = client.post("/lead", json={})
    assert antwort.status_code == 400
    assert "E-Mail oder Telefon" in antwort.get_json()["fehler"]


def test_ungueltige_email_ergibt_400(client):
    antwort = client.post("/lead", json={"email": "kaputt"})
    assert antwort.status_code == 400


def test_lead_liefert_alle_teile(client, anfragen):
    antwort = client.post("/lead", json=anfragen[0])
    assert antwort.status_code == 200
    daten = antwort.get_json()
    assert daten["qualifizierung"]["score"] == 95
    assert daten["qualifizierung"]["einstufung"] == "heiss"
    assert daten["anreicherung"]["status"] == "gefunden"
    assert daten["crm"]["properties"]["lead_score"] == "95"
    assert daten["benachrichtigung"]["betreff"].startswith("[HEISS]")


def test_disqualifizierter_lead_hat_kein_crm(client, anfragen):
    antwort = client.post("/lead", json=anfragen[3])
    assert antwort.status_code == 200
    daten = antwort.get_json()
    assert daten["qualifizierung"]["einstufung"] == "disqualifiziert"
    assert daten["crm"] is None


def test_dublette_wird_gemeldet(client, anfragen):
    daten = dict(anfragen[0])
    daten["bestehende"] = [
        {"email": "anna.weber@nordlicht-logistik.de", "unternehmen": "X"}
    ]
    antwort = client.post("/lead", json=daten)
    assert antwort.status_code == 200
    assert antwort.get_json()["dublette"]["grund"] == "gleiche E-Mail"


def test_pipedrive_ziel_aus_anfrage(client, anfragen):
    daten = dict(anfragen[0])
    daten["ziel"] = "pipedrive"
    antwort = client.post("/lead", json=daten)
    assert antwort.status_code == 200
    assert "person" in antwort.get_json()["crm"]


def test_unbekanntes_ziel_ergibt_400(client, anfragen):
    daten = dict(anfragen[0])
    daten["ziel"] = "salesforce"
    antwort = client.post("/lead", json=daten)
    assert antwort.status_code == 400


def test_bestehende_muss_liste_sein(client, anfragen):
    daten = dict(anfragen[0])
    daten["bestehende"] = "keine liste"
    antwort = client.post("/lead", json=daten)
    assert antwort.status_code == 400
    assert "bestehende" in antwort.get_json()["fehler"]
