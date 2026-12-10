# Lead-Qualifizierung mit CRM-Anreicherung

Neue Anfragen aus Formular oder Mail werden nach nachvollziehbaren Regeln
bewertet, mit Firmendaten aus einem lokalen Verzeichnis ergänzt und als
fertige CRM-Nutzlast für HubSpot oder Pipedrive gebaut. Der Vertrieb bekommt
eine kurze Nachricht mit Score, Gründen und Datenlücken. **Geschrieben wird
nichts** — der Standard ist der Trockenlauf.

> **Status:** Bewertung, Anreicherung, Dublettenprüfung, CRM-Nutzlasten und
> Vertriebs-Nachricht sind umgesetzt und mit **88 automatisierten Tests**
> abgesichert, CI grün. Die Demo läuft ohne Netzwerk und ohne API-Schlüssel.
> **Nicht** gebaut und **nicht** getestet: echte CRM-Aufrufe, echte Leads, ein
> externer Firmendaten-Dienst und der n8n-Workflow (n8n ist lokal nicht
> installiert).

## Das Problem

Lead-Formulare liefern viel Rauschen: Bewerbungen, Newsletter-Abmeldungen,
„Bitte um Rückruf“ ohne Firmennamen. Wer alles gleich behandelt, ruft die
Falschen an und übersieht die heißen Anfragen. Wer automatisch anreichert und
schreibt, legt Dubletten an und erfindet Firmendaten.

## Die Lösung: jeder Punkt hat einen Grund

```
Anfrage (Formular / Mail)
   → Ausschluss prüfen (Bewerbung, Newsletter)
   → Signale bewerten (Angebot, Budget, Dringlichkeit, Volumen …)
   → Pflichtdaten prüfen (geschäftliche Mail, Firma, Telefon, Nachricht)
   → gegen lokales Firmenverzeichnis anreichern
   → Dublette gegen bestehende Kontakte prüfen
   → CRM-Nutzlast bauen (HubSpot | Pipedrive) — Trockenlauf
   → Vertrieb benachrichtigen
   → bei Ausschluss oder Dublette: prüfen statt anlegen
```

| Anfrage | Ergebnis |
|---|---|
| „Angebot für 40 Arbeitsplätze, Budget 25.000 €, Demo diese Woche“ | **95 Punkte, heiß** |
| „Was kostet eine Beratung?“ | 45 Punkte, warm |
| „Bitte um Rückruf.“ mit Gmail-Adresse | 5 Punkte, kalt |
| „Bewerbung als Werkstudent, Lebenslauf im Anhang“ | **disqualifiziert**, kein CRM-Eintrag |
| bekannte E-Mail erneut eingesendet | Dublette, **kein** zweiter Eintrag |

**Grundsatz:** Fehlende Angaben werden nicht geschätzt. Was nicht im Lead oder
im lokalen Verzeichnis steht, bleibt leer. Jeder Punkt im Score stammt aus einer
Regel in `config/qualifizierung.yaml`.

## Bewertung

| Signal | Punkte |
|---|---|
| Grundwert | +10 |
| Preisanfrage („Angebot“, „Preis“, „Kosten“) | +15 |
| Demo- oder Terminwunsch | +10 |
| Budget genannt | +10 |
| Entscheidungsbefugnis signalisiert | +10 |
| Dringlichkeit („sofort“, „diese Woche“) | +10 |
| Volumen genannt („40 Arbeitsplätze“, „5 Standorte“) | +5 |
| Geschäftliche E-Mail-Domain | +10 |
| Firmenname genannt | +5 |
| Telefon genannt | +5 |
| Ausführliche Nachricht (ab 40 Zeichen) | +5 |
| Freemail-Adresse (Gmail, GMX, Web.de …) | −5 |

Schwellen: **ab 70 heiß**, **ab 40 warm**, darunter kalt. Der Score wird auf
0–100 begrenzt. Ausschlüsse (Bewerbung, Newsletter) setzen den Lead auf
disqualifiziert, bevor Punkte gezählt werden.

**Verneinungen werden erkannt:** „Wir brauchen **kein** Angebot“ zählt nicht als
Preisanfrage. Ein verneinter Ausschluss („Das ist **keine** Bewerbung“) greift
ebenfalls nicht.

## Beweis: Demo ohne Netzwerk

```bash
uv venv && uv pip install -r requirements.txt
.venv/bin/python scripts/demo.py
```

Echte Ausgabe (alle Leads sind fiktiv):

```
Regeln: 6 Signale, Schwellen warm 40 / heiß 70, CRM hubspot

Lead               Score  Einstufung      Unternehmen                    Hinweis
----------------------------------------------------------------------------------------------------
Anna Weber            95  heiss           Nordlicht Logistik GmbH        Dublette (gleiche E-Mail)
Jonas Berg            45  warm            Muster Elektrotechnik GmbH
Sofia Brandt           5  kalt            —                              Unternehmen fehlt
Mert Yilmaz            0  disqualifiziert —                              kein CRM-Eintrag
Klara Hoffmann        50  warm            —                              Unternehmen fehlt
A. Weber              45  warm            Nordlicht Logistik             Dublette (gleiche E-Mail)
```

Die CRM-Nutzlast zum ersten Lead (Trockenlauf):

```json
{
  "properties": {
    "email": "anna.weber@nordlicht-logistik.de",
    "firstname": "Anna",
    "lastname": "Weber",
    "company": "Nordlicht Logistik GmbH",
    "phone": "+49 40 1234567",
    "lifecyclestage": "lead",
    "hs_lead_status": "NEW",
    "lead_score": "95",
    "lead_einstufung": "heiss",
    "lead_gruende": "Preisanfrage; Demo- oder Terminwunsch; Budget genannt; Entscheidungsbefugnis signalisiert; Dringlichkeit; Volumen genannt; Geschäftliche E-Mail-Domain; Firmenname genannt; Telefon genannt; Ausführliche Nachricht",
    "lead_quelle": "Website-Formular",
    "industry": "Logistik",
    "city": "Hamburg",
    "numberofemployees": "240"
  }
}
```

## Starten

```bash
uv venv && uv pip install -r requirements.txt
.venv/bin/python -m pytest                 # 88 Tests
.venv/bin/python scripts/validate_config.py
.venv/bin/python scripts/demo.py

# HTTP-Dienst für n8n
.venv/bin/python -m src.api
curl -s localhost:8020/lead -H 'Content-Type: application/json' \
  -d '{"email":"anna.weber@nordlicht-logistik.de","name":"Anna Weber","nachricht":"Bitte um ein Angebot für 40 Arbeitsplätze."}'
```

Der Dienst antwortet mit `qualifizierung`, `anreicherung`, `dublette`,
`pruefbedarf`, `crm` und `benachrichtigung`. Er ruft **kein** CRM auf.

## Anreicherung

`daten/firmen.yaml` ist ein **fiktives** lokales Verzeichnis mit drei Firmen.
Nur exakt passende Domains liefern Daten (Branche, Mitarbeiterzahl, Ort, Land).
Unbekannte Domains und Freemail-Adressen bleiben leer; es wird nichts aus dem
Internet nachgeladen und nichts geraten. Im Produktivbetrieb würde hier ein
vertraglich geklärter Dienst (z. B. Clearbit, Cognism) stehen — mit
Aufbewahrungs- und Rechtsgrundlage.

## CRM-Adapter

**HubSpot** (Standard): `POST /crm/v3/objects/contacts` mit `properties`.
Die eigenen Felder `lead_score`, `lead_einstufung`, `lead_gruende` und
`lead_quelle` müssen im Portal **vorher als Custom Properties existieren**,
sonst lehnt HubSpot die Nutzlast ab. `lifecyclestage` und `hs_lead_status`
sind Standardfelder.

**Pipedrive**: Die Nutzlast enthält `person.item` und `organization.item`.
Die Schlüssel unter `custom_fields` sind **Platzhalter** — die echte API
erwartet Feld-Hashes, die pro Portal verschieden sind. Das ist im Code
kommentiert und nicht automatisch aufgelöst.

Beide Adapter bauen nur JSON. Der n8n-Workflow entscheidet, ob geschrieben
wird; ohne Freigabe bleibt es beim Trockenlauf.

## Was getestet ist

- Lead-Einlesen: Normalisierung, Pflichtfeld E-Mail oder Telefon, ungültige Mail
- alle sechs Beispiel-Leads mit erwartetem Score und Einstufung
- jeder Punkt geht auf einen Grund zurück; Deckelung bei 100 und Untergrenze 0
- Ausschluss Bewerbung/Newsletter, verneinter Ausschluss greift nicht
- Verneinung von Signalen („kein Angebot“, „keine Demo“)
- Freemail-Abzug, Bonus für ausführliche Nachricht
- Schwellen 70/40, nächster Schritt, Prüfbedarf (Firma, Domain, Budget)
- Firmenverzeichnis: Laden, unbekannte Domain, Freemail, doppelte Domain
- HubSpot- und Pipedrive-Nutzlast, leere Werte werden weggelassen
- Dublette über E-Mail (case-insensitiv) und Firmenname (normalisiert)
- disqualifizierter Lead bekommt keine CRM-Nutzlast
- Vertriebsnachricht: Betreff, Gründe, Dublettenwarnung, Kürzung auf 300 Zeichen
- HTTP: 400 bei fehlendem Lead, ungültiger Mail, unbekanntem CRM-Ziel
- n8n-Gerüst: eindeutige Knoten, keine Verbindung ins Leere, Switch mit Fallback

## Was nicht getestet ist

- **Echte CRM-Aufrufe.** Es wird nichts an HubSpot oder Pipedrive gesendet.
  Rate Limits, Pflichtfelder, Feldtypen und Fehlerantworten sind ungeprüft.
- **Echte Leads.** Alle Anfragen und Firmen sind fiktiv. Es gab keine Messung
  an realen Formularen, keine Conversion-Zahlen.
- **Externe Anreicherung.** Nur das lokale Verzeichnis. Kein Dienst, keine
  Fuzzy-Zuordnung über Firmennamen.
- **Der n8n-Workflow.** Nicht importiert und nicht ausgeführt; n8n ist lokal
  nicht installiert. Die Struktur ist geprüft, nicht das Verhalten.
- **E-Mail- oder Formular-Anbindung.** Der Dienst erwartet JSON. IMAP,
  Webformular-Parsing und Spam-Erkennung sind nicht gebaut.
- **Scoring-Manipulation.** Wer die Regeln kennt, kann den Score beeinflussen
  (z. B. „Budget“ ohne Zahl schreiben). Regelbasiertes Scoring ist erklärbar,
  aber nicht betrugsfest.
- **Pipedrive-Feld-Hashes.** Platzhalter, siehe oben.
- **Datenschutz im Betrieb.** Lead-Daten sind personenbezogen. Rechtsgrundlage,
  Löschfristen und Auftragsverarbeitung müssen vor Produktivbetrieb geklärt
  werden.

## Projektstruktur

```
lead-qualifizierung/
├── config/qualifizierung.yaml    # Signale, Ausschlüsse, Schwellen, CRM-Ziel
├── daten/firmen.yaml             # fiktives lokales Firmenverzeichnis
├── beispiele/anfragen.json       # sechs fiktive Leads mit Fallen
├── src/lead.py                   # Lead einlesen und prüfen
├── src/qualifizierung.py         # Score, Einstufung, Prüfbedarf (Kern)
├── src/anreicherung.py           # lokales Firmenverzeichnis
├── src/crm.py                    # HubSpot/Pipedrive-Nutzlast, Dubletten
├── src/vertrieb.py               # Nachricht an den Vertrieb
├── src/api.py                    # HTTP: /lead, /health
├── scripts/demo.py               # Vorführung ohne Netzwerk
├── scripts/validate_config.py    # Konfigurationsprüfung für die CI
├── tests/                        # 88 Tests
├── n8n-workflows/                # Gerüst: Webhook → Dienst → HubSpot → Slack
└── docs/PROZESS.md               # Prozessaufnahme, Kennzahlen, Risiken
```

Prozess, Kennzahlen und Abbruchkriterium: [docs/PROZESS.md](docs/PROZESS.md).

## Verifiziert am 10.12.2026

```
$ .venv/bin/python -m pytest
88 passed

$ .venv/bin/python scripts/validate_config.py
✓ Konfiguration gültig: 6 Signale, Schwellen 40/70, CRM hubspot
✓ Firmenverzeichnis gültig: 3 Firmen (hanse-consulting.de, muster-elektrotechnik.de, nordlicht-logistik.de)
✓ Beispiel-Leads verarbeitet: 6 (disqualifiziert 1, heiss 1, kalt 1, warm 3)
```

Python 3.13.16 (venv), ohne Netzwerk und ohne API-Schlüssel. Die CI nutzt 3.12.
