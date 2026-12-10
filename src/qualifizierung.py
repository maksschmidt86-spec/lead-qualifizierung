"""Bewertet Leads nach nachvollziehbaren Regeln.

Kein Modell, keine Schätzung: Jeder Punkt stammt aus einer Regel. Fehlende
Angaben senken den Score, sie werden nicht ergänzt.
"""

from __future__ import annotations

import re

from .konfig import LeadKonfig, kompiliere_muster
from .lead import Lead

NAECHSTER_SCHRITT = {
    "heiss": "Vertrieb ruft innerhalb von 24 Stunden an.",
    "warm": "Inside Sales qualifiziert per E-Mail und vereinbart einen Termin.",
    "kalt": "In Nurturing aufnehmen, kein Anruf.",
    "disqualifiziert": "Nicht anlegen. Absender freundlich ablehnen.",
}

_NEGATION = re.compile(
    r"\b(?:kein|keine|keinen|keinem|keiner|nicht|ohne)\s+(?:\w+\s+){0,2}$",
    flags=re.IGNORECASE,
)


def qualifiziere(lead: Lead, konfig: LeadKonfig) -> dict:
    """Liefert Score, Einstufung, Begründung und nächsten Schritt."""
    text = lead.nachricht

    for regel in konfig.ausschluss:
        treffer = kompiliere_muster(regel.muster).search(text)
        if treffer and not _ist_verneint(text, treffer.start()):
            return {
                "score": 0,
                "roh": 0,
                "einstufung": "disqualifiziert",
                "ausgeschlossen": True,
                "gruende": [{"punkte": 0, "grund": regel.grund}],
                "verneinte_signale": [],
                "naechster_schritt": NAECHSTER_SCHRITT["disqualifiziert"],
            }

    gruende = [{"punkte": konfig.basis, "grund": "Grundwert"}]
    verneint: list[str] = []

    for signal in konfig.signale:
        treffer = kompiliere_muster(signal.muster).search(text)
        if not treffer:
            continue
        if _ist_verneint(text, treffer.start()):
            verneint.append(signal.grund)
            continue
        gruende.append({"punkte": signal.punkte, "grund": signal.grund})

    if lead.email:
        if lead.domain in konfig.freemail_domains:
            gruende.append(
                {"punkte": konfig.freemail_punkte, "grund": "Freemail-Adresse"}
            )
        else:
            gruende.append(
                {
                    "punkte": konfig.zusatz["geschaeftliche_mail"],
                    "grund": "Geschäftliche E-Mail-Domain",
                }
            )
    if lead.unternehmen:
        gruende.append(
            {"punkte": konfig.zusatz["firmenname"], "grund": "Firmenname genannt"}
        )
    if lead.telefon:
        gruende.append({"punkte": konfig.zusatz["telefon"], "grund": "Telefon genannt"})
    if len(lead.nachricht.strip()) >= konfig.mindest_nachricht_laenge:
        gruende.append(
            {
                "punkte": konfig.zusatz["ausfuehrliche_nachricht"],
                "grund": "Ausführliche Nachricht",
            }
        )

    roh = sum(eintrag["punkte"] for eintrag in gruende)
    score = max(0, min(100, roh))
    stufe = einstufung(score, konfig)

    return {
        "score": score,
        "roh": roh,
        "einstufung": stufe,
        "ausgeschlossen": False,
        "gruende": gruende,
        "verneinte_signale": verneint,
        "naechster_schritt": NAECHSTER_SCHRITT[stufe],
    }


def einstufung(score: int, konfig: LeadKonfig) -> str:
    """Heiß, warm oder kalt — nach den Schwellen aus der Konfiguration."""
    if score >= konfig.schwelle_heiss:
        return "heiss"
    if score >= konfig.schwelle_warm:
        return "warm"
    return "kalt"


def pruefbedarf(
    lead: Lead, quali: dict, anreicherung: dict, konfig: LeadKonfig
) -> list[str]:
    """Sammelt Datenlücken, die ein Mensch vor dem Anlegen klären sollte."""
    hinweise: list[str] = []
    firma = lead.unternehmen or (anreicherung.get("firma") or {}).get("name")
    if not firma:
        hinweise.append("Unternehmen fehlt")
    if anreicherung.get("status") == "unbekannt":
        hinweise.append("Firmendaten nicht angereichert (Domain unbekannt)")
    if lead.email and lead.domain in konfig.freemail_domains:
        hinweise.append("Keine geschäftliche E-Mail-Adresse")
    if not lead.nachricht:
        hinweise.append("Keine Nachricht")
    if quali["einstufung"] == "heiss" and not any(
        eintrag["grund"] == "Budget genannt" for eintrag in quali["gruende"]
    ):
        hinweise.append("Budget nicht genannt")
    return hinweise


def _ist_verneint(text: str, start: int) -> bool:
    """Erkennt „kein Angebot“ oder „nicht diese Woche“ vor dem Treffer."""
    vorher = text[max(0, start - 40) : start]
    return bool(_NEGATION.search(vorher))
