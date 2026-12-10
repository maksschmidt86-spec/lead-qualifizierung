"""Prüft das Laden und die Plausibilität der Konfiguration."""

import copy

import pytest
import yaml

from src.konfig import STANDARD_PFAD, KonfigFehler, LeadKonfig, lade_konfig

BASIS = yaml.safe_load(STANDARD_PFAD.read_text(encoding="utf-8"))


def daten() -> dict:
    return copy.deepcopy(BASIS)


def test_standardkonfiguration_laedt(konfig):
    assert len(konfig.signale) == 6
    assert konfig.schwelle_warm == 40
    assert konfig.schwelle_heiss == 70
    assert konfig.crm_ziel == "hubspot"


def test_fehlender_block_wird_gemeldet():
    falsch = daten()
    del falsch["crm"]
    with pytest.raises(KonfigFehler, match="crm"):
        LeadKonfig.aus_dict(falsch)


def test_unbekanntes_crm_ziel_wird_gemeldet():
    falsch = daten()
    falsch["crm"]["ziel"] = "salesforce"
    with pytest.raises(KonfigFehler, match="crm.ziel"):
        LeadKonfig.aus_dict(falsch)


def test_schwellen_muessen_aufsteigend_sein():
    falsch = daten()
    falsch["bewertung"]["schwellen"] = {"heiss": 40, "warm": 70}
    with pytest.raises(KonfigFehler, match="schwellen"):
        LeadKonfig.aus_dict(falsch)


def test_leere_signalliste_wird_gemeldet():
    falsch = daten()
    falsch["bewertung"]["signale"] = []
    with pytest.raises(KonfigFehler, match="signale"):
        LeadKonfig.aus_dict(falsch)


def test_fehlendes_zusatzfeld_wird_gemeldet():
    falsch = daten()
    del falsch["bewertung"]["zusatz"]["telefon"]
    with pytest.raises(KonfigFehler, match="telefon"):
        LeadKonfig.aus_dict(falsch)


def test_fehlender_grund_bei_regel_wird_gemeldet():
    falsch = daten()
    del falsch["bewertung"]["signale"][0]["grund"]
    with pytest.raises(KonfigFehler, match="grund"):
        LeadKonfig.aus_dict(falsch)


def test_ungueltiges_muster_wird_gemeldet():
    falsch = daten()
    falsch["bewertung"]["signale"][0]["muster"] = "("
    with pytest.raises(KonfigFehler, match="Muster"):
        LeadKonfig.aus_dict(falsch)


def test_leere_freemail_liste_wird_gemeldet():
    falsch = daten()
    falsch["bewertung"]["freemail_domains"] = []
    with pytest.raises(KonfigFehler, match="freemail"):
        LeadKonfig.aus_dict(falsch)


def test_unzulaessige_pipedrive_sichtbarkeit_wird_gemeldet():
    falsch = daten()
    falsch["crm"]["ziel"] = "pipedrive"
    falsch["crm"]["pipedrive"]["sichtbarkeit"] = 2
    with pytest.raises(KonfigFehler, match="sichtbarkeit"):
        LeadKonfig.aus_dict(falsch)


def test_freemail_domains_sind_kleingeschrieben(konfig):
    assert "gmail.com" in konfig.freemail_domains
    assert all(d == d.lower() for d in konfig.freemail_domains)


def test_lade_konfig_aus_datei():
    assert lade_konfig().mindest_nachricht_laenge >= 1
