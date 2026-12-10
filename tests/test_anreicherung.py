"""Prüft das lokale Firmenverzeichnis und die Anreicherung."""

import yaml
import pytest

from src.anreicherung import (
    VerzeichnisFehler,
    lade_verzeichnis,
    reichere_an,
)
from src.lead import Lead


def test_verzeichnis_laedt_alle_firmen(verzeichnis):
    assert len(verzeichnis) == 3
    assert "nordlicht-logistik.de" in verzeichnis


def test_bekannte_domain_wird_angereichert(konfig, verzeichnis):
    lead = Lead.aus_dict({"email": "a@nordlicht-logistik.de"})
    anr = reichere_an(lead, konfig, verzeichnis)
    assert anr["status"] == "gefunden"
    assert anr["firma"]["name"] == "Nordlicht Logistik GmbH"
    assert anr["firma"]["mitarbeiter"] == 240
    assert anr["firma"]["ort"] == "Hamburg"


def test_unbekannte_domain_bleibt_leer(konfig, verzeichnis):
    lead = Lead.aus_dict({"email": "a@unbekannte-firma.de"})
    anr = reichere_an(lead, konfig, verzeichnis)
    assert anr["status"] == "unbekannt"
    assert anr["firma"] is None


def test_freemail_wird_nicht_angereichert(konfig, verzeichnis):
    lead = Lead.aus_dict({"email": "a@gmail.com"})
    anr = reichere_an(lead, konfig, verzeichnis)
    assert anr["status"] == "nicht_moeglich"
    assert "Freemail" in anr["grund"]


def test_ohne_email_keine_anreicherung(konfig, verzeichnis):
    lead = Lead.aus_dict({"telefon": "+49 40 1"})
    anr = reichere_an(lead, konfig, verzeichnis)
    assert anr["status"] == "nicht_moeglich"
    assert anr["domain"] == ""


def test_domain_wird_kleingeschrieben_verglichen(konfig, verzeichnis):
    lead = Lead.aus_dict({"email": "a@Nordlicht-Logistik.DE"})
    anr = reichere_an(lead, konfig, verzeichnis)
    assert anr["status"] == "gefunden"


def test_fehlender_block_wird_gemeldet(tmp_path):
    pfad = tmp_path / "firmen.yaml"
    pfad.write_text(yaml.safe_dump({"anderes": []}), encoding="utf-8")
    with pytest.raises(VerzeichnisFehler, match="firmen"):
        lade_verzeichnis(pfad)


def test_leeres_verzeichnis_wird_gemeldet(tmp_path):
    pfad = tmp_path / "firmen.yaml"
    pfad.write_text(yaml.safe_dump({"firmen": []}), encoding="utf-8")
    with pytest.raises(VerzeichnisFehler, match="leer"):
        lade_verzeichnis(pfad)


def test_doppelte_domain_wird_gemeldet(tmp_path):
    pfad = tmp_path / "firmen.yaml"
    eintrag = {"domain": "a.de", "name": "A GmbH"}
    pfad.write_text(
        yaml.safe_dump({"firmen": [eintrag, eintrag]}), encoding="utf-8"
    )
    with pytest.raises(VerzeichnisFehler, match="doppelt"):
        lade_verzeichnis(pfad)


def test_fehlender_name_wird_gemeldet(tmp_path):
    pfad = tmp_path / "firmen.yaml"
    pfad.write_text(
        yaml.safe_dump({"firmen": [{"domain": "a.de"}]}), encoding="utf-8"
    )
    with pytest.raises(VerzeichnisFehler, match="domain und name"):
        lade_verzeichnis(pfad)


def test_optionale_felder_bleiben_leer(tmp_path):
    pfad = tmp_path / "firmen.yaml"
    pfad.write_text(
        yaml.safe_dump({"firmen": [{"domain": "a.de", "name": "A GmbH"}]}),
        encoding="utf-8",
    )
    firma = lade_verzeichnis(pfad)["a.de"]
    assert firma.branche == ""
    assert firma.mitarbeiter is None
    assert firma.ort == ""
