"""Lädt Bewertungsregeln und CRM-Einstellungen aus ``config/qualifizierung.yaml``."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

STANDARD_PFAD = (
    Path(__file__).resolve().parent.parent / "config" / "qualifizierung.yaml"
)

CRM_ZIELE = ("hubspot", "pipedrive")
ZUSATZ_FELDER = (
    "geschaeftliche_mail",
    "firmenname",
    "telefon",
    "ausfuehrliche_nachricht",
)


class KonfigFehler(ValueError):
    """Die Konfiguration ist inhaltlich unbrauchbar."""


@lru_cache(maxsize=None)
def kompiliere_muster(muster: str) -> re.Pattern:
    """Ganzes Wort, aber mit Platz für Wortendungen (``angebot\\w*``)."""
    return re.compile(rf"(?<!\w)(?:{muster})(?!\w)", flags=re.IGNORECASE)


@dataclass(frozen=True)
class Signal:
    grund: str
    punkte: int
    muster: str


@dataclass(frozen=True)
class LeadKonfig:
    basis: int
    mindest_nachricht_laenge: int
    signale: tuple[Signal, ...]
    ausschluss: tuple[Signal, ...]
    zusatz: dict
    freemail_punkte: int
    freemail_domains: frozenset[str]
    schwelle_heiss: int
    schwelle_warm: int
    crm_ziel: str
    pipedrive: dict

    @classmethod
    def aus_dict(cls, daten: dict) -> "LeadKonfig":
        if not isinstance(daten, dict):
            raise KonfigFehler("Konfiguration muss ein YAML-Objekt sein")
        for block in ("bewertung", "crm"):
            if block not in daten:
                raise KonfigFehler(f"Fehlender Block: {block}")

        bewertung = daten["bewertung"]
        crm = daten["crm"]
        schwellen = bewertung["schwellen"]

        konfig = cls(
            basis=int(bewertung["basis"]),
            mindest_nachricht_laenge=int(bewertung["mindest_nachricht_laenge"]),
            signale=_regeln(bewertung, "signale"),
            ausschluss=_regeln(bewertung, "ausschluss"),
            zusatz={k: int(v) for k, v in bewertung["zusatz"].items()},
            freemail_punkte=int(bewertung["freemail_punkte"]),
            freemail_domains=frozenset(
                str(d).strip().lower() for d in bewertung["freemail_domains"]
            ),
            schwelle_heiss=int(schwellen["heiss"]),
            schwelle_warm=int(schwellen["warm"]),
            crm_ziel=str(crm["ziel"]),
            pipedrive=dict(crm.get("pipedrive") or {}),
        )
        konfig.pruefe_plausibilitaet()
        return konfig

    def pruefe_plausibilitaet(self) -> None:
        if not self.signale:
            raise KonfigFehler("bewertung.signale darf nicht leer sein")
        if not self.ausschluss:
            raise KonfigFehler("bewertung.ausschluss darf nicht leer sein")

        for feld in ZUSATZ_FELDER:
            if feld not in self.zusatz:
                raise KonfigFehler(f"bewertung.zusatz.{feld} fehlt")

        if not 0 <= self.basis <= 100:
            raise KonfigFehler("bewertung.basis muss zwischen 0 und 100 liegen")
        if self.mindest_nachricht_laenge < 1:
            raise KonfigFehler("mindest_nachricht_laenge muss mindestens 1 sein")
        if not 0 <= self.schwelle_warm < self.schwelle_heiss <= 100:
            raise KonfigFehler(
                "schwellen müssen 0 <= warm < heiss <= 100 erfüllen"
            )

        if not self.freemail_domains:
            raise KonfigFehler("freemail_domains darf nicht leer sein")

        if self.crm_ziel not in CRM_ZIELE:
            raise KonfigFehler(
                f"crm.ziel muss eines von {', '.join(CRM_ZIELE)} sein"
            )
        if self.crm_ziel == "pipedrive":
            sichtbarkeit = int(self.pipedrive.get("sichtbarkeit", 3))
            if sichtbarkeit not in (1, 3, 5, 7):
                raise KonfigFehler(
                    "crm.pipedrive.sichtbarkeit muss 1, 3, 5 oder 7 sein"
                )


def _regeln(block: dict, schluessel: str) -> tuple[Signal, ...]:
    eintraege = block.get(schluessel)
    if not isinstance(eintraege, list) or not eintraege:
        raise KonfigFehler(f"bewertung.{schluessel} muss eine nichtleere Liste sein")
    regeln = []
    for eintrag in eintraege:
        if not isinstance(eintrag, dict):
            raise KonfigFehler(f"bewertung.{schluessel}: Eintrag muss ein Objekt sein")
        for feld in ("grund", "punkte", "muster"):
            if feld not in eintrag:
                raise KonfigFehler(f"bewertung.{schluessel}: {feld} fehlt")
        muster = str(eintrag["muster"])
        try:
            kompiliere_muster(muster)
        except re.error as fehler:
            raise KonfigFehler(
                f"bewertung.{schluessel}: ungültiges Muster „{muster}“ ({fehler})"
            ) from fehler
        regeln.append(
            Signal(
                grund=str(eintrag["grund"]),
                punkte=int(eintrag["punkte"]),
                muster=muster,
            )
        )
    return tuple(regeln)


def lade_konfig(pfad: str | Path = STANDARD_PFAD) -> LeadKonfig:
    pfad = Path(pfad)
    with pfad.open(encoding="utf-8") as datei:
        return LeadKonfig.aus_dict(yaml.safe_load(datei))
