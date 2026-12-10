"""Gemeinsame Fixtures: Regeln, Firmenverzeichnis und Beispiel-Leads."""

import json
from pathlib import Path

import pytest

from src.anreicherung import lade_verzeichnis
from src.konfig import lade_konfig

WURZEL = Path(__file__).resolve().parent.parent
BEISPIELE = WURZEL / "beispiele" / "anfragen.json"


@pytest.fixture(scope="session")
def konfig():
    return lade_konfig()


@pytest.fixture(scope="session")
def verzeichnis():
    return lade_verzeichnis()


@pytest.fixture(scope="session")
def anfragen():
    return json.loads(BEISPIELE.read_text(encoding="utf-8"))
