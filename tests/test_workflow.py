"""Prüft das n8n-Gerüst auf strukturelle Fehler (ohne n8n-Installation)."""

import json
from pathlib import Path

WEG = (
    Path(__file__).resolve().parent.parent
    / "n8n-workflows"
    / "lead-qualifizierung.json"
)


def workflow() -> dict:
    return json.loads(WEG.read_text(encoding="utf-8"))


def test_workflow_ist_json_mit_knoten():
    daten = workflow()
    assert daten["name"]
    assert len(daten["nodes"]) >= 6


def test_knotennamen_sind_eindeutig():
    namen = [n["name"] for n in workflow()["nodes"]]
    assert len(namen) == len(set(namen))


def test_alle_verbindungen_zeigen_auf_vorhandene_knoten():
    daten = workflow()
    namen = {n["name"] for n in daten["nodes"]}
    for quelle, zweige in daten["connections"].items():
        assert quelle in namen, f"unbekannte Quelle: {quelle}"
        for ausgang in zweige["main"]:
            for ziel in ausgang:
                assert ziel["node"] in namen, f"unbekanntes Ziel: {ziel['node']}"


def test_jeder_knoten_ausser_trigger_und_notiz_hat_einen_eingang():
    daten = workflow()
    namen = {n["name"] for n in daten["nodes"]}
    ausnahmen = {
        n["name"]
        for n in daten["nodes"]
        if n["type"].endswith(("webhook", "stickyNote"))
    }
    ziele = {
        ziel["node"]
        for zweige in daten["connections"].values()
        for ausgang in zweige["main"]
        for ziel in ausgang
    }
    assert namen - ziele - ausnahmen == set()


def test_switch_hat_zwei_ausgaenge_und_fallback():
    regeln = [
        n for n in workflow()["nodes"] if n["type"].endswith("switch")
    ][0]["parameters"]["rules"]
    schluessel = [
        w["conditions"]["conditions"][0]["rightValue"] for w in regeln["values"]
    ]
    assert schluessel == ["ja", "nein"]
    assert regeln["options"]["fallbackOutput"] == "extra"


def test_dienst_wird_lokal_aufgerufen():
    knoten = [n for n in workflow()["nodes"] if n["name"] == "Lead bewerten"][0]
    assert knoten["parameters"]["url"] == "http://localhost:8020/lead"
    assert knoten["parameters"]["method"] == "POST"


def test_hubspot_knoten_zeigt_auf_kontakte_api():
    knoten = [n for n in workflow()["nodes"] if n["name"] == "HubSpot: Kontakt anlegen"][
        0
    ]
    assert knoten["type"] == "n8n-nodes-base.httpRequest"
    assert knoten["parameters"]["url"] == (
        "https://api.hubapi.com/crm/v3/objects/contacts"
    )
    assert knoten["parameters"]["authentication"] == "genericCredentialType"


def test_vertrieb_wird_ueber_slack_informiert():
    knoten = [n for n in workflow()["nodes"] if n["name"] == "Vertrieb informieren"]
    assert len(knoten) == 1
    assert knoten[0]["type"] == "n8n-nodes-base.slack"
    assert "benachrichtigung" in knoten[0]["parameters"]["text"]


def test_keine_echten_secrets_im_workflow():
    text = WEG.read_text(encoding="utf-8")
    for muster in ("sk-", "xoxb-", "ghp_", "github_pat_", "pat-"):
        assert muster not in text
