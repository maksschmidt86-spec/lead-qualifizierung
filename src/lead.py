"""Lead-Datensatz: einlesen, prüfen, normalisieren."""

from __future__ import annotations

import re
from dataclasses import dataclass

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


class LeadFehler(ValueError):
    """Die Anfrage ist kein verwendbarer Lead."""


@dataclass(frozen=True)
class Lead:
    email: str
    nachricht: str = ""
    name: str = ""
    unternehmen: str = ""
    telefon: str = ""
    quelle: str = ""

    @property
    def domain(self) -> str:
        return self.email.split("@", 1)[1] if "@" in self.email else ""

    @property
    def vorname(self) -> str:
        if not self.name:
            return ""
        return self.name.rsplit(" ", 1)[0] if " " in self.name else self.name

    @property
    def nachname(self) -> str:
        if " " not in self.name:
            return ""
        return self.name.rsplit(" ", 1)[1]

    @property
    def anzeigename(self) -> str:
        return self.name or self.email or self.telefon

    def als_dict(self) -> dict:
        return {
            "name": self.name,
            "email": self.email,
            "unternehmen": self.unternehmen,
            "telefon": self.telefon,
            "quelle": self.quelle,
            "nachricht": self.nachricht,
        }

    @classmethod
    def aus_dict(cls, daten: dict) -> "Lead":
        if not isinstance(daten, dict):
            raise LeadFehler("Lead muss ein JSON-Objekt sein")

        email = str(daten.get("email") or "").strip().lower()
        telefon = str(daten.get("telefon") or "").strip()
        if not email and not telefon:
            raise LeadFehler("E-Mail oder Telefon ist nötig")
        if email and not _EMAIL.match(email):
            raise LeadFehler("E-Mail-Adresse ist ungültig")

        return cls(
            email=email,
            nachricht=str(daten.get("nachricht") or "").strip(),
            name=str(daten.get("name") or "").strip(),
            unternehmen=str(daten.get("unternehmen") or "").strip(),
            telefon=telefon,
            quelle=str(daten.get("quelle") or "").strip(),
        )
