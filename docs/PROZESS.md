# Prozessaufnahme: Lead-Qualifizierung und CRM-Anreicherung

**Prozess-ID:** P-11 Marketing / Vertrieb — Eingang und Erstqualifizierung
**Ziel:** Jede eingehende Anfrage ist innerhalb weniger Minuten bewertet,
angereichert und als CRM-Nutzlast vorbereitet. Der Vertrieb sieht zuerst die
heißen Leads und weiß, welche Angaben fehlen.

> **Status:** Bewertung, Anreicherung, Dublettenprüfung und CRM-Nutzlasten sind
> umgesetzt und getestet. Echte CRM-Aufrufe, echte Leads und der n8n-Workflow
> sind **nicht** gebaut bzw. **nicht** ausgeführt. Es gab **keine** Messung an
> echten Anfragen. Alle Zahlen in diesem Dokument sind Annahmen oder Zielwerte.

---

## 1. Ausgangslage (IST)

Anfragen kommen über Website-Formular, Kontakt-Mail, Messe oder Telefonnotiz.
Wer sie sichtet, entscheidet nach Bauchgefühl, wer angerufen wird. Gute Leads
gehen zwischen Bewerbungen und Newslettern unter; dieselbe Person wird
mehrfach angelegt.

**Annahmen** (kleines B2B-Team, 5–20 Vertriebsmitarbeiter, nicht erhoben):

| Kennzahl | Annahme |
|---|---|
| Anfragen pro Woche über Formular/Mail | 20–60 |
| Anteil echter Vertriebsleads | 40–60 % |
| Anteil Bewerbungen/Newsletter/Spam | 20–40 % |
| Zeit bis zur ersten Reaktion auf einen heißen Lead | 1–3 Werktage |
| Anteil Anfragen ohne Firmen- oder Telefonangabe | 30–50 % |
| Dublettenquote im CRM | 5–15 % |

**Fehlerquellen:**

1. Heiße Anfrage wird übersehen, weil sie wie eine kurze Frage aussieht
2. Bewerbung landet im Vertriebs-Postfach und wird manuell aussortiert
3. Dieselbe Person wird zweimal angelegt (Formular + Telefonnotiz)
4. Firmendaten werden falsch oder gar nicht ergänzt
5. Nachfassen passiert nicht, weil kein nächster Schritt definiert ist

---

## 2. Soll-Zustand

```
Anfrage (Formular / Mail / Messe)
   → Ausschluss prüfen (Bewerbung, Newsletter)
   → Regeln bewerten (Preis, Budget, Dringlichkeit, Volumen, Entscheider)
   → Pflichtdaten prüfen (geschäftliche Mail, Firma, Telefon, Nachricht)
   → lokales Firmenverzeichnis anreichern
   → Dublette gegen bestehende Kontakte prüfen
   → CRM-Nutzlast bauen (Trockenlauf)
   → Vertrieb benachrichtigen
   → Mensch entscheidet: anlegen, prüfen oder ablehnen
```

**Was die Automatisierung tut:** Regeln anwenden, Daten aus dem lokalen
Verzeichnis übernehmen, Nutzlast bauen, Lücken benennen.
**Was sie nicht tut:** Firmendaten erfinden, Leads ohne Prüfung anlegen,
Bewerber anschreiben, den Score „schätzen“.

### Entscheidungsmatrix (wirksam in `src/qualifizierung.py` und `src/crm.py`)

| Fall | Ergebnis |
|---|---|
| Ausschlusswort (Bewerbung, Newsletter) | disqualifiziert, **keine** CRM-Nutzlast |
| Ausschlusswort verneint („keine Bewerbung“) | normal bewerten |
| Score ab 70 | heiß, Anruf binnen 24 Stunden |
| Score 40–69 | warm, Inside Sales qualifiziert |
| Score unter 40 | kalt, Nurturing |
| Freemail-Adresse | −5 Punkte, keine Firmenzuordnung |
| Domain unbekannt | Anreicherung leer, Hinweis an den Vertrieb |
| gleiche E-Mail bereits vorhanden | Dublette, **kein** zweiter Eintrag |
| gleicher Firmenname bereits vorhanden | Dublette „gleiches Unternehmen“ |
| Signal verneint („kein Angebot“) | zählt nicht, wird als verneint ausgewiesen |
| fehlende Firma, Mail oder Nachricht | Prüfhinweis, aber kein Ausschluss |
| heiß ohne Budgetangabe | Prüfhinweis „Budget nicht genannt“ |

**Grundsatz:** Lieber ein Prüfhinweis zu viel als ein falsch angelegter Kontakt
oder ein übersehener heißer Lead.

---

## 3. Kennzahlen

Definiert, **nicht gemessen**. Grundlage für die Bewertung nach einem Piloten.

| Kennzahl | Definition | Erhebung | Zielwert |
|---|---|---|---|
| Reaktionszeit heiß | Minuten von Eingang bis erster Anruf | Zeitstempel | unter 60 |
| Trefferquote heiß | Anteil heiß bewerteter Leads, die zu einem Gespräch führen | CRM-Verlauf | über 60 % |
| Falsch heiß | heiß bewertet, aber kein echtes Kaufinteresse | Stichprobe | unter 15 % |
| Ausschlussfehler | echter Lead als Bewerbung/Newsletter verworfen | Stichprobe | unter 1 % |
| Dublettenquote | doppelt angelegte Kontakte pro 100 neue | CRM-Abgleich | unter 2 |
| Datenvollständigkeit | Anteil Leads mit Firma, Mail und Telefon | automatisch prüfbar | über 80 % |
| Bearbeitungszeit | Minuten manuelle Nacharbeit pro Lead | Zeitmessung | unter 2 |
| Kosten pro qualifiziertem Lead | Tool- und Personalkosten / qualifizierte Leads | Controlling | sinkend |

Die **Falsch-heiß-Quote** und die **Ausschlussfehler** sind die wichtigsten
Kennzahlen. Ein hoher Durchsatz mit falschen Prioritäten schadet dem Vertrieb.

---

## 4. Rollen

| Aufgabe | Marketing | Vertrieb | IT | Datenschutz |
|---|---|---|---|---|
| Formularfelder pflegen | D | V | U | I |
| Schwellen und Signale ändern | V | U | D | – |
| Firmenverzeichnis pflegen | U | V | D | I |
| Prüfhinweise abarbeiten | – | D | – | – |
| CRM-Zugang und Feldnamen | – | V | D | I |
| Dubletten zusammenführen | – | D | U | – |
| Freigabe Produktivbetrieb | I | V | U | D |

D = durchführend, V = verantwortlich, U = unterstützend, I = informiert.

---

## 5. Risiken

| Risiko | Wirkung | Gegenmaßnahme |
|---|---|---|
| Ausschlusswort trifft echten Lead („Wir suchen eine Bewerbungslösung“) | Lead geht verloren | Ausschluss nur bei klaren Begriffen; verneinte Treffer werden übersprungen; Stichprobe |
| Score wird durch Schlagwörter manipuliert | falsche Priorisierung | jeder Punkt erklärbar; Schwellen regelmäßig gegen echte Abschlüsse prüfen |
| Falsche Firmendaten aus Anreicherung | peinlicher Anruf | nur lokales, gepflegtes Verzeichnis; unbekannt bleibt leer |
| Dublette wird übersehen (andere Schreibweise) | doppelter Kontakt | E-Mail exakt, Firma normalisiert; zusätzliche Fuzzy-Prüfung nicht gebaut |
| CRM-Feld existiert nicht | Nutzlast wird abgelehnt | Custom Properties vorher anlegen; Trockenlauf zeigt die Nutzlast |
| Automatisches Anlegen ohne Freigabe | unkontrollierte CRM-Änderung | Standard ist Trockenlauf; Schreiben nur über freigegebenen Workflow |
| Lead-Daten enthalten personenbezogene Daten | DSGVO-Verstoß | Rechtsgrundlage, Löschfrist, Auftragsverarbeitung klären |
| Anreicherungsdienst außerhalb der EU | Datenabfluss | lokaler Pilot; Dienst erst nach Prüfung |
| Spam oder Bot-Anfragen | sinnlose Anrufe | keine Spam-Erkennung gebaut; Rate Limit und Captcha am Formular nötig |
| Pipedrive-Feld-Hashes fehlen | Nutzlast unbrauchbar | Platzhalter im Code; Hashes pro Portal eintragen |

**Datenschutz:** Name, E-Mail, Telefon und Nachricht sind personenbezogen.
Vor Produktivbetrieb ist zu klären, auf welcher Rechtsgrundlage verarbeitet
wird, wie lange Leads aufbewahrt werden und ob ein Anreicherungsdienst
eingesetzt werden darf.

---

## 6. Rollout

1. **Pilot (4 Wochen):** ein Formular, Regeln unverändert, jeder als heiß
   bewertete Lead wird zusätzlich manuell geprüft. Kein automatisches Anlegen.
2. **Auswertung:** Falsch-heiß-Quote, Ausschlussfehler, Dubletten und
   Reaktionszeit gegen die Zielwerte.
3. **Erweiterung:** erst nach grüner Auswertung das Anlegen im CRM freigeben;
   vorher bleibt es beim Trockenlauf.
4. **Abbruchkriterium:** mehr als 15 % falsch heiß oder mehr als 1 % echte
   Leads als Bewerbung/Newsletter verworfen oder mehr als 5 Dubletten pro 100
   nach vier Wochen → Projekt einstellen. Nicht „nachbessern, bis es passt“.

---

## 7. Nicht Teil dieses Projekts

- Versand von Antwortmails oder Sequenzen
- E-Mail-Postfach-Anbindung (IMAP) und Formular-Parsing
- Telefonie, Terminbuchung oder Kalender
- echtes Anlegen oder Aktualisieren im CRM ohne Freigabe
- externer Firmendaten- oder Personendaten-Dienst
- Fuzzy-Dublettenprüfung über Namen und Adressen
- Spam- und Bot-Erkennung
- Lead-Bewertung mit einem Machine-Learning-Modell
- Lösch- und Aufbewahrungskonzept (muss vor Produktivbetrieb geklärt werden)
