#!/usr/bin/env python3
"""Prüft Konfiguration, Firmenverzeichnis und Beispiel-Leads für die CI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from src.anreicherung import VerzeichnisFehler, lade_verzeichnis, reichere_an  # noqa: E402
from src.crm import baue_payloads  # noqa: E402
from src.konfig import KonfigFehler, lade_konfig  # noqa: E402
from src.lead import Lead, LeadFehler  # noqa: E402
from src.qualifizierung import qualifiziere  # noqa: E402


def main() -> int:
    try:
        konfig = lade_konfig()
        verzeichnis = lade_verzeichnis()
    except (KonfigFehler, VerzeichnisFehler) as fehler:
        print(f"✗ Konfiguration ungültig: {fehler}")
        return 1

    print(
        f"✓ Konfiguration gültig: {len(konfig.signale)} Signale, "
        f"Schwellen {konfig.schwelle_warm}/{konfig.schwelle_heiss}, "
        f"CRM {konfig.crm_ziel}"
    )
    print(
        f"✓ Firmenverzeichnis gültig: {len(verzeichnis)} Firmen "
        f"({', '.join(sorted(verzeichnis))})"
    )

    anfragen = json.loads(
        (WURZEL / "beispiele" / "anfragen.json").read_text(encoding="utf-8")
    )
    stufen: dict[str, int] = {}
    for daten in anfragen:
        try:
            lead = Lead.aus_dict(daten)
        except LeadFehler as fehler:
            print(f"✗ Beispiel-Lead ungültig: {fehler}")
            return 1
        quali = qualifiziere(lead, konfig)
        stufen[quali["einstufung"]] = stufen.get(quali["einstufung"], 0) + 1
        baue_payloads(lead, quali, reichere_an(lead, konfig, verzeichnis), konfig)

    verteilung = ", ".join(f"{stufe} {anzahl}" for stufe, anzahl in sorted(stufen.items()))
    print(f"✓ Beispiel-Leads verarbeitet: {len(anfragen)} ({verteilung})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
