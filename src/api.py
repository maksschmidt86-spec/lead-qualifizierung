"""HTTP-Dienst: Lead rein, Bewertung, Anreicherung und CRM-Nutzlast raus."""

from __future__ import annotations

from flask import Flask, jsonify, request

from .anreicherung import lade_verzeichnis, reichere_an
from .crm import baue_payloads, finde_dublette
from .konfig import LeadKonfig, lade_konfig
from .lead import Lead, LeadFehler
from .qualifizierung import pruefbedarf, qualifiziere
from .vertrieb import benachrichtigung


def create_app(konfig: LeadKonfig | None = None, verzeichnis: dict | None = None) -> Flask:
    app = Flask(__name__)
    regeln = konfig or lade_konfig()
    firmen = verzeichnis if verzeichnis is not None else lade_verzeichnis()

    @app.get("/health")
    def health():
        return jsonify(
            status="ok",
            signale=len(regeln.signale),
            firmen=len(firmen),
            crm=regeln.crm_ziel,
        )

    @app.post("/lead")
    def lead_bewerten():
        daten = request.get_json(silent=True) or {}
        try:
            lead = Lead.aus_dict(daten)
        except LeadFehler as fehler:
            return jsonify(fehler=str(fehler)), 400

        bestehende = daten.get("bestehende") or []
        if not isinstance(bestehende, list):
            return jsonify(fehler="Feld 'bestehende' muss eine Liste sein"), 400

        ziel = str(daten.get("ziel") or regeln.crm_ziel)
        try:
            quali = qualifiziere(lead, regeln)
            anreicherung = reichere_an(lead, regeln, firmen)
            dublette = finde_dublette(lead, bestehende)
            crm = baue_payloads(lead, quali, anreicherung, regeln, ziel=ziel)
        except ValueError as fehler:
            return jsonify(fehler=str(fehler)), 400

        hinweise = pruefbedarf(lead, quali, anreicherung, regeln)
        nachricht = benachrichtigung(
            lead, quali, anreicherung, hinweise, dublette=dublette
        )

        return jsonify(
            lead=lead.als_dict(),
            qualifizierung=quali,
            anreicherung=anreicherung,
            dublette=dublette,
            pruefbedarf=hinweise,
            crm=crm,
            benachrichtigung=nachricht,
        )

    return app


if __name__ == "__main__":
    import os

    create_app().run(host="0.0.0.0", port=int(os.environ.get("PORT", "8020")))
