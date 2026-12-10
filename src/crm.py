"""Baut CRM-Nutzlasten für HubSpot und Pipedrive und erkennt Dubletten.

Es wird nur JSON erzeugt. Kein Aufruf, keine Änderung im CRM.
"""

from __future__ import annotations

import re

from .konfig import CRM_ZIELE, LeadKonfig
from .lead import Lead


def finde_dublette(lead: Lead, bestehende: list[dict]) -> dict | None:
    """Vergleicht E-Mail und Firmenname gegen bereits bekannte Leads."""
    if not isinstance(bestehende, list):
        return None
    for eintrag in bestehende:
        if not isinstance(eintrag, dict):
            continue
        alt_email = str(eintrag.get("email") or "").strip().lower()
        if lead.email and alt_email and alt_email == lead.email:
            return {"grund": "gleiche E-Mail", "treffer": alt_email}

    firma = _normalisiere(lead.unternehmen)
    if firma:
        for eintrag in bestehende:
            if not isinstance(eintrag, dict):
                continue
            if _normalisiere(str(eintrag.get("unternehmen") or "")) == firma:
                return {
                    "grund": "gleiches Unternehmen",
                    "treffer": str(eintrag.get("unternehmen")).strip(),
                }
    return None


def baue_payloads(
    lead: Lead,
    quali: dict,
    anreicherung: dict,
    konfig: LeadKonfig,
    ziel: str | None = None,
) -> dict | None:
    """Liefert die Nutzlast für das gewählte CRM — oder ``None`` bei Ausschluss."""
    if quali["ausgeschlossen"]:
        return None

    gewaehlt = (ziel or konfig.crm_ziel).lower()
    if gewaehlt not in CRM_ZIELE:
        raise ValueError(f"Unbekanntes CRM-Ziel: {ziel}")

    if gewaehlt == "hubspot":
        return _hubspot(lead, quali, anreicherung)
    return _pipedrive(lead, quali, anreicherung, konfig)


def _hubspot(lead: Lead, quali: dict, anreicherung: dict) -> dict:
    firma = _firma(anreicherung)
    firmenname = lead.unternehmen or (firma["name"] if firma else "")
    eigenschaften: dict = {
        "email": lead.email,
        "firstname": lead.vorname,
        "lastname": lead.nachname,
        "company": firmenname,
        "phone": lead.telefon,
        "lifecyclestage": "lead",
        "hs_lead_status": "NEW",
        "lead_score": str(quali["score"]),
        "lead_einstufung": quali["einstufung"],
        "lead_gruende": _gruende_text(quali),
        "lead_quelle": lead.quelle,
    }
    if firma:
        eigenschaften["industry"] = firma.get("branche", "")
        eigenschaften["city"] = firma.get("ort", "")
        if firma.get("mitarbeiter") is not None:
            eigenschaften["numberofemployees"] = str(firma["mitarbeiter"])

    return {
        "properties": {
            schluessel: wert
            for schluessel, wert in eigenschaften.items()
            if wert not in (None, "")
        }
    }


def _pipedrive(
    lead: Lead, quali: dict, anreicherung: dict, konfig: LeadKonfig
) -> dict:
    firma = _firma(anreicherung)
    sichtbarkeit = int(konfig.pipedrive.get("sichtbarkeit", 3))
    person: dict = {
        "name": lead.anzeigename,
        "visible_to": sichtbarkeit,
        # Platzhalter: Pipedrive erwartet Feld-Hashes, siehe README.
        "custom_fields": {
            "lead_score": quali["score"],
            "lead_einstufung": quali["einstufung"],
            "lead_gruende": _gruende_text(quali),
        },
    }
    if lead.email:
        person["email"] = [
            {"value": lead.email, "primary": True, "label": "work"}
        ]
    if lead.telefon:
        person["phone"] = [
            {"value": lead.telefon, "primary": True, "label": "work"}
        ]

    organisation = None
    if lead.unternehmen or firma:
        organisation = {
            "item": {
                "name": lead.unternehmen or firma["name"],
            }
        }
        if firma and firma.get("ort"):
            organisation["item"]["address"] = firma["ort"]

    return {"person": {"item": person}, "organization": organisation}


def _firma(anreicherung: dict) -> dict | None:
    daten = anreicherung.get("firma")
    return dict(daten) if daten else None


def _gruende_text(quali: dict) -> str:
    return "; ".join(
        eintrag["grund"]
        for eintrag in quali["gruende"]
        if eintrag["punkte"] and eintrag["grund"] != "Grundwert"
    )


def _normalisiere(text: str) -> str:
    return re.sub(r"[^\wäöüß]+", " ", text.lower()).strip()
