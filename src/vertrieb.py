"""Formuliert die Benachrichtigung an den Vertrieb."""

from __future__ import annotations

from .lead import Lead


def benachrichtigung(
    lead: Lead,
    quali: dict,
    anreicherung: dict,
    pruefbedarf: list[str],
    dublette: dict | None = None,
) -> dict:
    """Kurze Nachricht mit Score, Gründen, Lücken und nächstem Schritt."""
    firma = lead.unternehmen or (anreicherung.get("firma") or {}).get("name")
    firma = firma or "Unbekanntes Unternehmen"
    betreff = (
        f"[{quali['einstufung'].upper()}] {firma} – {quali['score']} Punkte"
    )

    zeilen = [
        f"Neuer Lead: {lead.anzeigename}",
        f"Unternehmen: {firma}",
        f"E-Mail: {lead.email or '—'}",
        f"Telefon: {lead.telefon or '—'}",
        f"Quelle: {lead.quelle or '—'}",
        "",
        f"Einstufung: {quali['einstufung']} ({quali['score']} Punkte)",
        "Gründe:",
    ]
    for eintrag in quali["gruende"]:
        if eintrag["punkte"]:
            zeilen.append(f"- {eintrag['grund']} ({eintrag['punkte']:+d})")
    for grund in quali.get("verneinte_signale", []):
        zeilen.append(f"- verneint: {grund} (0)")

    zeilen += ["", f"Nächster Schritt: {quali['naechster_schritt']}"]

    if pruefbedarf:
        zeilen.append("")
        zeilen.append("Vor dem Anlegen klären:")
        zeilen += [f"- {hinweis}" for hinweis in pruefbedarf]

    if dublette:
        zeilen.append("")
        zeilen.append(
            f"Achtung Dublette ({dublette['grund']}): {dublette['treffer']}"
        )

    if lead.nachricht:
        zeilen += ["", "Nachricht:", f"> {lead.nachricht[:300]}"]

    return {"betreff": betreff, "text": "\n".join(zeilen)}
