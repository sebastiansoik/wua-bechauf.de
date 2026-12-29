# Webseite wua-bechauf.de

## Etwas ändern

1. `einstellungen.json` mit dem Editor öffnen und ändern.
2. Webseite neu erstellen: `python Quellcode/erstellen.py`
3. Ergebnis ansehen: `Zum Hochladen/index.html` doppelklicken.
4. Änderungen committen und auf `master` pushen. Nach ein bis zwei Minuten ist die Änderung online.

Das Repository auf GitHub ist öffentlich. In diesen Ordner gehört daher nichts Vertrauliches. E-Mail-Adressen in `einstellungen.json` bitte mit ` (at) ` statt @ schreiben, die Webseite setzt das richtige Zeichen ein.

Im Ordner `Zum Hochladen` nichts von Hand ändern, er wird jedes Mal neu geschrieben.

## Produktübersicht ein- und ausschalten

In `einstellungen.json`:

    "module": { "produkte": true }

`true` zeigt Produkte, Verkehrszeichen, Suche und Anfrageliste. Mit `false` werden diese Seiten nicht erstellt, es bleiben Startseite, Anfrage, Kontakt, Impressum und Datenschutz.

Eine einzelne Warengruppe blenden Sie in `Quellcode/inhalt/produkte.json` mit `"aktiv": false` aus.

## Wo steht was

| Was | Datei |
|---|---|
| Anschrift, Telefon, Ansprechpartner, USt-IdNr., Hoster | `einstellungen.json` |
| Produkte und Warengruppen | `Quellcode/inhalt/produkte.json` |
| Verkehrszeichen mit Größen | `Quellcode/inhalt/zeichen.json` |
| Bilder | `Quellcode/statisch/bilder` und `Quellcode/statisch/zeichen` |
| Texte der Seiten | `Quellcode/erstellen.py` |

## Veröffentlichung

Die Seite liegt bei GitHub Pages: https://github.com/sebastiansoik/wua-bechauf.de. Bei jedem Hochladen baut GitHub sie neu (`.github/workflows/deploy.yml`) und legt das Ergebnis im Zweig `gh-pages` ab.

Die Domain wua-bechauf.de liegt bei IONOS und zeigt per DNS direkt auf GitHub:

- `wua-bechauf.de`: vier A-Einträge (185.199.108.153 bis 185.199.111.153) und vier AAAA-Einträge (2606:50c0:8000::153 bis 2606:50c0:8003::153)
- `www`: CNAME auf `sebastiansoik.github.io`

Die Einträge für Mail (MX, SPF, DKIM, DMARC) gehören zu IONOS und bleiben unverändert. In IONOS keine Weiterleitung für die Domain einrichten, sie würde diese Einträge ersetzen.

Die Dateien `google….html` und die `.txt` mit dem langen Namen in `Quellcode/statisch` bestätigen die Seite bei Google und Bing. Nicht löschen.

## Noch zu prüfen

- Bei einem Wechsel des Hosters `hoster` in `einstellungen.json` ändern, der Name steht in der Datenschutzerklärung.
- USt-IdNr. eintragen, falls vorhanden. Sie gehört dann ins Impressum. Die Steuernummer gehört nicht auf die Webseite.
- Impressum und Datenschutz prüfen.
- Vom Lieferkatalog stammen Bilder, Maße und Bezeichnungen. Preise sind bewusst nicht enthalten.

Zum Erstellen muss Python installiert sein (auf diesem Rechner vorhanden).
