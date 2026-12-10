"""Reichert Leads aus einem lokalen Firmenverzeichnis an.

Es werden nur Daten aus ``daten/firmen.yaml`` übernommen. Unbekannte Domains
bleiben leer — kein Raten, kein Nachladen aus dem Internet.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import yaml

from .konfig import LeadKonfig
from .lead import Lead

STANDARD_VERZEICHNIS = Path(__file__).resolve().parent.parent / "daten" / "firmen.yaml"


class VerzeichnisFehler(ValueError):
    """Das Firmenverzeichnis ist unbrauchbar."""


@dataclass(frozen=True)
class Firma:
    domain: str
    name: str
    branche: str = ""
    mitarbeiter: int | None = None
    ort: str = ""
    land: str = ""


def lade_verzeichnis(pfad: str | Path = STANDARD_VERZEICHNIS) -> dict[str, Firma]:
    pfad = Path(pfad)
    daten = yaml.safe_load(pfad.read_text(encoding="utf-8"))
    if not isinstance(daten, dict) or "firmen" not in daten:
        raise VerzeichnisFehler("Block 'firmen' fehlt")

    verzeichnis: dict[str, Firma] = {}
    for eintrag in daten["firmen"]:
        if not isinstance(eintrag, dict) or not eintrag.get("domain") or not eintrag.get(
            "name"
        ):
            raise VerzeichnisFehler("Jede Firma braucht domain und name")
        domain = str(eintrag["domain"]).strip().lower()
        if domain in verzeichnis:
            raise VerzeichnisFehler(f"Domain doppelt im Verzeichnis: {domain}")
        verzeichnis[domain] = Firma(
            domain=domain,
            name=str(eintrag["name"]).strip(),
            branche=str(eintrag.get("branche") or "").strip(),
            mitarbeiter=(
                int(eintrag["mitarbeiter"])
                if eintrag.get("mitarbeiter") is not None
                else None
            ),
            ort=str(eintrag.get("ort") or "").strip(),
            land=str(eintrag.get("land") or "").strip(),
        )

    if not verzeichnis:
        raise VerzeichnisFehler("Firmenverzeichnis ist leer")
    return verzeichnis


def reichere_an(
    lead: Lead,
    konfig: LeadKonfig,
    verzeichnis: dict[str, Firma] | None = None,
) -> dict:
    """Liefert Anreicherungsstatus und — nur wenn bekannt — Firmendaten."""
    if not lead.email:
        return {
            "status": "nicht_moeglich",
            "domain": "",
            "firma": None,
            "grund": "Keine E-Mail-Adresse",
        }
    if lead.domain in konfig.freemail_domains:
        return {
            "status": "nicht_moeglich",
            "domain": lead.domain,
            "firma": None,
            "grund": "Freemail-Domain, keine Firmenzuordnung",
        }

    verzeichnis = verzeichnis if verzeichnis is not None else lade_verzeichnis()
    firma = verzeichnis.get(lead.domain)
    if firma is None:
        return {
            "status": "unbekannt",
            "domain": lead.domain,
            "firma": None,
            "grund": "Domain nicht im lokalen Verzeichnis",
        }
    return {
        "status": "gefunden",
        "domain": lead.domain,
        "firma": asdict(firma),
        "grund": "Domain im lokalen Verzeichnis",
    }
