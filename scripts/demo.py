#!/usr/bin/env python3
"""Vorführung ohne Netzwerk: Anfragen bewerten, anreichern, CRM-Nutzlast bauen."""

from __future__ import annotations

import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from src.anreicherung import lade_verzeichnis, reichere_an  # noqa: E402
from src.crm import baue_payloads, finde_dublette  # noqa: E402
from src.konfig import lade_konfig  # noqa: E402
from src.lead import Lead  # noqa: E402
from src.qualifizierung import pruefbedarf, qualifiziere  # noqa: E402
from src.vertrieb import benachrichtigung  # noqa: E402

BEISPIELE = WURZEL / "beispiele" / "anfragen.json"
BESTEHENDE = [
    {"email": "anna.weber@nordlicht-logistik.de", "unternehmen": "Nordlicht Logistik GmbH"},
    {"email": "einkauf@kunde-ag.de", "unternehmen": "Kunde AG"},
]


def main() -> int:
    konfig = lade_konfig()
    verzeichnis = lade_verzeichnis()
    anfragen = json.loads(BEISPIELE.read_text(encoding="utf-8"))

    print(
        f"Regeln: {len(konfig.signale)} Signale, Schwellen "
        f"warm {konfig.schwelle_warm} / heiß {konfig.schwelle_heiss}, "
        f"CRM {konfig.crm_ziel}\n"
    )
    print(f"{'Lead':18} {'Score':>5}  {'Einstufung':15} {'Unternehmen':30} Hinweis")
    print("-" * 100)

    ergebnis = []
    for daten in anfragen:
        lead = Lead.aus_dict(daten)
        quali = qualifiziere(lead, konfig)
        anr = reichere_an(lead, konfig, verzeichnis)
        dub = finde_dublette(lead, BESTEHENDE)
        hinweise = pruefbedarf(lead, quali, anr, konfig)
        ergebnis.append((lead, quali, anr, dub, hinweise))

        firma = lead.unternehmen or (anr["firma"] or {}).get("name") or "—"
        if quali["ausgeschlossen"]:
            marker = "kein CRM-Eintrag"
        elif dub:
            marker = f"Dublette ({dub['grund']})"
        elif hinweise:
            marker = hinweise[0]
        else:
            marker = ""
        print(
            f"{lead.anzeigename:18} {quali['score']:5}  {quali['einstufung']:15} "
            f"{firma:30} {marker}"
        )

    lead, quali, anr, dub, hinweise = ergebnis[0]
    crm = baue_payloads(lead, quali, anr, konfig)
    nachricht = benachrichtigung(lead, quali, anr, hinweise, dublette=dub)
    print("\nErster Lead im Detail (Trockenlauf, kein CRM-Aufruf):")
    print(
        json.dumps(
            {
                "qualifizierung": quali,
                "anreicherung": anr,
                "dublette": dub,
                "pruefbedarf": hinweise,
                "crm": crm,
                "benachrichtigung": nachricht,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
