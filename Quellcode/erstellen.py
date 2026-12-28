"""Erzeugt die Webseite aus einstellungen.json und Quellcode/inhalt in den Ordner "Zum Hochladen".

Aufruf:  python erstellen.py [--einstellungen DATEI] [--ziel ORDNER]
Braucht nur Python ab 3.9, keine Zusatzpakete.
"""
import argparse, datetime, hashlib, json, re, sys
from html import escape as e
from pathlib import Path
from urllib.parse import quote

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
ZEICHEN_DATEI = ".erzeugt-von-erstellen-py"

KATEGORIEN = [  # id, Name, erste Nummer, letzte Nummer
    ("gefahrzeichen", "Gefahrzeichen", 101, 199),
    ("vorschriftzeichen", "Vorschriftzeichen", 200, 299),
    ("richtzeichen", "Richtzeichen und Wegweiser", 300, 499),
    ("verkehrslenkung", "Verkehrslenkungstafeln", 500, 599),
    ("verkehrseinrichtungen", "Verkehrseinrichtungen", 600, 799),
    ("zusatzzeichen", "Zusatzzeichen", 1000, 1999),
    ("sondertext", "Zusatzzeichen mit Sondertext", 2000, 2999),
]
# Häufig angefragte Zeichen auf der Startseite
HAEUFIG = ["205", "250", "283", "274", "310", "101", "357", "262", "306", "240"]
# Umgangssprachliche Suchwörter
SUCHWORTE = {
    "101": "achtung", "131": "ampel", "136-10": "schule kindergarten", "136-20": "schule kindergarten",
    "205": "vorfahrt achten", "206": "stop stopschild stoppschild", "215": "kreisel",
    "224": "bushaltestelle", "224-51": "bushaltestelle", "250": "durchfahrt verboten gesperrt",
    "260": "durchfahrt verboten motorrad auto", "262": "gewichtsbeschränkung tonnen", "265": "durchfahrtshöhe",
    "267": "einfahrt verboten einbahnstraße", "274": "tempo 10 20 30 40 50 60 70 80 100 geschwindigkeit tempolimit",
    "274.1": "tempo 30 zone", "274.1-40": "tempo 30 zone", "274.1-20": "tempo 20 zone",
    "283": "halteverbot halten verboten", "286": "halteverbot parkverbot parken verboten",
    "306": "vorfahrtsstraße", "310": "ortsschild", "310-40": "ortsschild", "311": "ortsschild",
    "314": "parkplatz", "325.1": "spielstraße", "350-10": "zebrastreifen", "350-20": "zebrastreifen",
    "1020-30": "anwohner", "1022-10": "radfahrer frei fahrrad", "1044-10": "behindertenparkplatz rollstuhl",
}


def lies(pfad):
    try:
        return json.loads(Path(pfad).read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as f:
        sys.exit(f"Fehler in {Path(pfad).name}, Zeile {f.lineno}: {f.msg}\n"
                 "Meist fehlt ein Komma oder ein Anführungszeichen.")


def trennen(t):
    """Setzt weiche Trennstellen in lange Wörter, weil nicht jeder Browser Deutsch trennen kann."""
    return re.sub(r"(?<=[a-zäöüß])(geschwindigkeit|überweg|überquerung|verbot|beschränk|fahrzeuge|gefährd|bereich|verkehr|führung|richtung|stellen?|streifen|straße|anhänger|markierung)", "\u00ad\\1", t)


class Seite:
    """Hält Einstellungen und Inhalte und setzt daraus die HTML-Seiten zusammen."""

    def __init__(self, cfg):
        self.cfg, self.f, self.a = cfg, cfg["firma"], cfg["ansprechpartner"]
        for x in (self.f, self.a):  # Die Einstellungen liegen öffentlich auf GitHub, daher dort "(at)" statt @
            x["email"] = x.get("email", "").replace(" (at) ", "@")
        self.domain = cfg["domain"].rstrip("/")
        self.mit_produkten = cfg["module"].get("produkte") is True
        self.gruppen = [g for g in lies(HIER / "inhalt/produkte.json") if g.get("aktiv", True)]
        self.zeichen = lies(HIER / "inhalt/zeichen.json")
        self.seiten = {}
        # Ändert sich mit dem Inhalt, damit Browser keine alten Dateien aus dem Zwischenspeicher nehmen
        roh = [(HIER / "statisch" / x).read_bytes() for x in ("css/seite.css", "js/seite.js")] + [self.katalog_js().encode()]
        self.stand = hashlib.sha256(b"".join(roh)).hexdigest()[:8]

    # ---------- Bausteine ----------
    @staticmethod
    def tel(nr):
        return "tel:+49" + "".join(c for c in nr if c.isdigit())[1:]

    @staticmethod
    def codes(text):
        # Als Zeichencodes, damit die Adresse auch im Seitenquelltext nicht lesbar steht
        return "".join(f"&#{ord(c)};" for c in text)

    def mail(self, adresse, text="E-Mail schreiben"):
        return f'<a href="{self.codes("mailto:" + adresse)}">{text}</a>'

    def rahmen(self, datei, titel, beschreibung, inhalt, aktiv="", katalog=False, index=True):
        f, p = self.f, self.mit_produkten
        voll = titel if datei == "index.html" else f"{titel} | {f['name']}"
        url = self.domain + "/" + ("" if datei == "index.html" else datei)
        punkte = ([("produkte.html", "Produkte"), ("verkehrszeichen.html", "Verkehrszeichen")] if p else [("index.html", "Startseite")])
        punkte += [("anfrage.html", "Anfrage"), ("kontakt.html", "Kontakt")]
        nav = "".join(
            f'<a href="{u}"{" aria-current=page" if u == aktiv else ""}>{n}'
            + ('<span class="zahl" data-anzahl hidden></span>' if u == "anfrage.html" and p else "") + "</a>"
            for u, n in punkte)
        suche = ('<form class="suche" action="suche.html" role="search"><label class="nur-vorlesen" for="kopfsuche">Suche</label>'
                 '<input id="kopfsuche" name="q" type="search" placeholder="Zeichennummer oder Produkt" autocomplete="off">'
                 '<button>Suchen</button></form>') if p else ""
        skripte = (f'<script src="js/katalog.js?v={self.stand}" defer></script>' if katalog and p else "") + f'<script src="js/seite.js?v={self.stand}" defer></script>'
        self.seiten[datei] = index
        html = f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(voll)}</title>
<meta name="description" content="{e(beschreibung)}">
{f'<link rel="canonical" href="{url}">' if index else '<meta name="robots" content="noindex">'}
<meta property="og:title" content="{e(voll)}">
<meta property="og:description" content="{e(beschreibung)}">
<meta property="og:image" content="{self.domain}/bilder/vorschau.jpg">
<meta property="og:locale" content="de_DE">
<meta name="theme-color" content="#005a8c">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="preload" href="schrift/barlow-semi-condensed-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/seite.css?v={self.stand}">
{skripte}
</head>
<body>
<a class="sprung" href="#inhalt">Zum Inhalt</a>
<header class="kopf">
 <div class="breite kopf-zeile">
  <a class="logo" href="index.html"><span>Inhaber: {e(f['inhaber'])}</span><img src="bilder/logo.png" width="825" height="194" alt="{e(f['name'])}, Startseite"></a>
  {suche}
  <p class="kopf-kontakt"><span>Kontakt:</span><a href="{self.tel(self.a['telefon'])}">{e(self.a['telefon'])}</a></p>
 </div>
 <nav class="haupt" aria-label="Hauptmenü"><div class="breite">{nav}</div></nav>
</header>
<main id="inhalt">
{inhalt}
</main>
<footer class="fuss">
 <div class="breite fuss-zeile">
  <address><strong>{e(f['name'])}</strong><br>Inhaber {e(f['inhaber'])}<br>{e(f['strasse'])}<br>{e(f['plz'])} {e(f['ort'])}</address>
  <p>Telefon <a href="{self.tel(f['telefon'])}">{e(f['telefon'])}</a><br>{self.mail(f['email'])}</p>
  <p>{'<a href="produkte.html">Produkte</a><br><a href="verkehrszeichen.html">Verkehrszeichen</a><br>' if p else ''}<a href="anfrage.html">Anfrage</a><br><a href="kontakt.html">Kontakt</a></p>
  <p><a href="impressum.html">Impressum</a><br><a href="datenschutz.html">Datenschutz</a></p>
 </div>
</footer>
</body>
</html>
"""
        return datei, html

    @staticmethod
    def bild(p, lazy=True):
        return (f'<img src="bilder/{e(p["bild"])}" alt="" class="{"foto" if p.get("foto") else "frei"}"'
                f'{" loading=lazy" if lazy else ""}>')

    def kacheln(self):
        zeichen = "".join(f'<img src="zeichen/{n}.webp" alt="" loading="lazy">' for n in ("274", "206", "306", "239"))
        aus = [f'<a class="kachel" href="verkehrszeichen.html"><span class="kachel-bild vier">{zeichen}</span>'
               '<strong>Verkehrszeichen</strong><span>Zeichen nach StVO, Zusatzzeichen, Sondertexte</span></a>']
        for g in self.gruppen:
            p = next((x for x in g["produkte"] if x["id"] == g["kachel"]), g["produkte"][0])
            aus.append(f'<a class="kachel" href="produkte-{g["id"]}.html"><span class="kachel-bild">{self.bild(p)}</span>'
                       f'<strong>{e(g["name"])}</strong><span>{e(g["kurz"])}</span></a>')
        return f'<div class="kacheln">{"".join(aus)}</div>'

    @staticmethod
    def zeichen_karte(z):
        return (f'<li><button type="button" class="zeichen" data-zeichen="{z["nr"]}">'
                f'<span class="zeichen-bild"><img src="zeichen/{z["nr"].replace(".", "_")}.webp" alt="" loading="lazy"></span>'
                f'<b>{z["nr"]}</b><span class="zeichen-name">{trennen(e(z["name"]))}</span></button></li>')

    # ---------- Seiten ----------
    def startseite(self):
        f, a = self.f, self.a
        if self.mit_produkten:
            nach = {z["nr"]: z for z in self.zeichen}
            mitte = f"""
<section class="finder"><div class="breite">
 <div class="finder-kopf"><h2><label for="finder">Verkehrszeichen finden</label></h2>
 <input id="finder" type="search" placeholder="Nummer oder Name, z. B. 274 oder Sackgasse" autocomplete="off" data-finder></div>
 <p class="finder-stand" data-finder-stand aria-live="polite">Häufig angefragt</p>
 <ul class="zeichen-liste eine-reihe" data-finder-liste>{"".join(self.zeichen_karte(nach[n]) for n in HAEUFIG)}</ul>
 <p><a href="verkehrszeichen.html">Alle {len(self.zeichen)} Zeichen ansehen</a></p>
</div></section>
<section class="breite abschnitt"><h2>Sortiment</h2>{self.kacheln()}</section>"""
        else:
            liste = "".join(f"<div><dt>{e(g['name'])}</dt><dd>{e(g['kurz'])}</dd></div>" for g in self.gruppen)
            mitte = f"""
<section class="breite abschnitt"><h2>Das liefern wir</h2>
<dl class="sortiment"><div><dt>Verkehrszeichen</dt><dd>Zeichen nach StVO, Zusatzzeichen, Sondertexte</dd></div>{liste}</dl></section>"""
        inhalt = f"""
<section class="breite start">
 <div class="start-text">
  <h1>Verkehrsschilder, Verkehrstechnik und Absperrtechnik</h1>
  <p>Wir sind ein Großhandel in {e(f['ort'])} und beliefern vor allem Städte und Gemeinden, aber auch Firmen. Vom einzelnen Zusatzschild bis zur kompletten Beschilderung mit Pfosten und Schellen.</p>
  <p class="knoepfe"><a class="knopf" href="anfrage.html">Angebot anfragen</a><a class="knopf zweit" href="{self.tel(a['telefon'])}">{e(a['telefon'])}</a></p>
 </div>
 <img class="start-bild" src="bilder/start.webp" width="1245" height="1759" alt="Rundes Verkehrszeichen 208, Vorrang des Gegenverkehrs, in einem Schilderregal" fetchpriority="high">
</section>{mitte}
<section class="breite abschnitt zwei">
 <div>
  <h2>Was wir für Ihr Angebot brauchen</h2>
  <p>Preise nennen wir Ihnen persönlich, passend zu Menge und Ausführung. Je genauer die Anfrage, desto schneller geht es. Wenn Sie etwas nicht wissen, klären wir das am Telefon.</p>
  <dl class="angaben">
   <div><dt>Verkehrszeichen</dt><dd>Nummer oder Bezeichnung, Größe, Folienklasse und Stückzahl</dd></div>
   <div><dt>Pfosten</dt><dd>Schildgröße, Standort und ob der Pfosten einbetoniert oder in eine Bodenhülse gesteckt wird</dd></div>
   <div><dt>Schellen</dt><dd>Durchmesser des Pfostens, meist 60 oder 76 mm</dd></div>
   <div><dt>Straßennamen</dt><dd>Genaue Schreibweise, ein- oder doppelseitig</dd></div>
   <div><dt>Lieferung</dt><dd>Lieferanschrift und gewünschter Termin</dd></div>
  </dl>
 </div>
 {self.kontaktkarte()}
</section>"""
        ld = {"@context": "https://schema.org", "@type": "LocalBusiness", "name": f["name"], "url": self.domain + "/",
              "image": self.domain + "/bilder/vorschau.jpg", "telephone": "+49 " + f["telefon"][1:],
              "address": {"@type": "PostalAddress", "streetAddress": f["strasse"], "postalCode": f["plz"], "addressLocality": f["ort"], "addressCountry": "DE"}}
        inhalt += '\n<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
        return self.rahmen("index.html", f"{f['name']}, Verkehrsschilder und Verkehrstechnik in {f['ort']}",
                           f"Großhandel für Verkehrszeichen, Pfosten, Schellen, Absperrtechnik und Baustellensicherung in {f['ort']}. Angebot auf Anfrage.",
                           inhalt, "index.html", katalog=True)

    def kontaktkarte(self):
        f, a = self.f, self.a
        return f"""<aside class="karte"><h2>Ihr Kontakt zu uns</h2>
  <p class="karte-name">{e(a['name'])}</p>
  <p class="karte-tel"><a href="{self.tel(a['telefon'])}">{e(a['telefon'])}</a></p>
  <p>{self.mail(a['email'])}</p>
  <p>{e(f['strasse'])}<br>{e(f['plz'])} {e(f['ort'])}</p></aside>"""

    def produktseiten(self):
        yield self.rahmen("produkte.html", "Produkte", "Verkehrszeichen, Pfosten, Befestigung, Baustellensicherung, Straßenausstattung, Winterdienst und Stadtmobiliar.",
                          f'<div class="breite abschnitt"><h1>Produkte</h1><p class="einleitung">Die Übersicht zeigt unser gängiges Sortiment. Wenn Sie etwas nicht finden, fragen Sie trotzdem an, vieles können wir beschaffen.</p>{self.kacheln()}</div>', "produkte.html")
        for g in self.gruppen:
            seite = "".join(f'<li><a href="produkte-{x["id"]}.html"{" aria-current=page" if x is g else ""}>{e(x["name"])}</a></li>' for x in self.gruppen)
            reihen = "".join(f"""<li class="produkt" id="{p['id']}"><div class="produkt-bild">{self.bild(p)}</div>
<div class="produkt-text"><h2>{e(p['name'])}</h2><p>{e(p['text'])}</p>{'<ul>' + ''.join(f'<li>{e(d)}</li>' for d in p['daten']) + '</ul>' if p['daten'] else ''}</div>
<button type="button" class="knopf klein" data-produkt="{p['id']}" aria-label="{e(p['name'])} anfragen">Anfragen</button></li>""" for p in g["produkte"])
            yield self.rahmen(f"produkte-{g['id']}.html", g["name"], f"{g['name']}: {g['kurz']}. Angebot auf Anfrage bei {self.f['name']}.",
                              f"""<div class="breite mit-leiste"><nav class="leiste" aria-label="Warengruppen"><ul><li><a href="verkehrszeichen.html">Verkehrszeichen</a></li>{seite}</ul></nav>
<div><p class="pfad"><a href="produkte.html">Produkte</a> / {e(g['name'])}</p><h1>{e(g['name'])}</h1><p class="einleitung">{e(g['text'])}</p><ul class="produkte">{reihen}</ul></div></div>""",
                              "produkte.html", katalog=True)

    def zeichenseite(self):
        teile, sprung = "", ""
        for kid, name, von, bis in KATEGORIEN:
            z = [x for x in self.zeichen if von <= int(x["nr"].split("-")[0].split(".")[0]) <= bis]
            sprung += f'<a href="#{kid}">{name}</a>'
            teile += f'<section class="kategorie" id="{kid}"><h2>{name}</h2><ul class="zeichen-liste">{"".join(map(self.zeichen_karte, z))}</ul></section>'
        return self.rahmen("verkehrszeichen.html", "Verkehrszeichen nach StVO", f"{len(self.zeichen)} Verkehrszeichen und Zusatzzeichen mit Nummer, Bezeichnung und Größen. Angebot auf Anfrage.", f"""
<div class="breite abschnitt"><h1>Verkehrszeichen</h1>
<p class="einleitung">{len(self.zeichen)} Zeichen nach StVO mit Nummer, Bezeichnung und lieferbaren Größen. Wählen Sie ein Zeichen aus, um es auf Ihre Anfrageliste zu setzen.</p>
<details class="hilfe"><summary>Welche Größe und welche Folie?</summary><div class="tabellen">
<div class="rollbar"><table><caption>Größe nach zulässiger Geschwindigkeit</caption>
<thead><tr><th scope="col">Form</th><th scope="col">Größe 1</th><th scope="col">Größe 2</th><th scope="col">Größe 3</th></tr></thead><tbody>
<tr><th scope="row">Rund</th><td>Ø 420 mm<small>bis 20 km/h</small></td><td>Ø 600 mm<small>über 20 bis 80 km/h</small></td><td>Ø 750 mm<small>über 80 km/h</small></td></tr>
<tr><th scope="row">Dreieck</th><td>630 mm<small>20 bis unter 50 km/h</small></td><td>900 mm<small>50 bis 100 km/h</small></td><td>1260 mm<small>über 100 km/h</small></td></tr>
<tr><th scope="row">Quadrat</th><td>420 × 420 mm<small>20 bis unter 50 km/h</small></td><td>600 × 600 mm<small>50 bis 100 km/h</small></td><td>840 × 840 mm<small>über 100 km/h</small></td></tr>
<tr><th scope="row">Rechteck</th><td>630 × 420 mm<small>20 bis unter 50 km/h</small></td><td>900 × 600 mm<small>50 bis 100 km/h</small></td><td>1260 × 840 mm<small>über 100 km/h</small></td></tr>
</tbody></table></div>
<div class="rollbar"><table><caption>Folienklassen</caption>
<thead><tr><th scope="col">Klasse</th><th scope="col">Frühere Bezeichnung</th><th scope="col">Einsatz</th></tr></thead><tbody>
<tr><th scope="row">RA1</th><td>Typ 1</td><td>Parken, Haltverbote, Sonderwege</td></tr>
<tr><th scope="row">RA2</th><td>Typ 2</td><td>Die meisten Zeichen inner- und außerorts</td></tr>
<tr><th scope="row">RA3</th><td>Typ 3</td><td>Hell erleuchtete Umgebung, je nach Lage auch Wartegebote und vorgeschriebene Fahrtrichtung</td></tr>
</tbody></table></div></div>
<p>Die Tabellen geben die üblichen Fälle wieder. Maßgeblich ist die verkehrsrechtliche Anordnung.</p></details>
<div class="filter"><label for="filter">Zeichen filtern</label><input id="filter" type="search" placeholder="Nummer oder Name, z. B. 1022-10 oder Parken" autocomplete="off" data-filter><span data-filter-stand aria-live="polite"></span></div>
<nav class="sprungleiste" aria-label="Zeichengruppen">{sprung}</nav>
{teile}<p class="leer" data-filter-leer hidden>Dazu haben wir kein Zeichen gefunden. Rufen Sie uns an: <a href="{self.tel(self.a['telefon'])}">{e(self.a['telefon'])}</a>.</p></div>""",
                           "verkehrszeichen.html", katalog=True)

    def suchseite(self):
        return self.rahmen("suche.html", "Suche", "Suche nach Verkehrszeichen und Produkten.",
                           f"""<div class="breite abschnitt" data-suche><h1>Suche</h1><p data-suche-stand aria-live="polite">Geben Sie oben eine Zeichennummer oder ein Produkt ein.</p>
<ul class="kacheln" data-suche-produkte></ul><ul class="zeichen-liste" data-suche-zeichen></ul><noscript><p>Die Suche braucht JavaScript. Das Sortiment finden Sie unter <a href="produkte.html">Produkte</a>.</p></noscript></div>""",
                           katalog=True, index=False)

    def anfrageseite(self):
        a = self.a
        liste = '<section data-liste hidden><h2>Ihre Anfrageliste</h2><ul class="anfrageliste" data-liste-inhalt></ul><p><button type="button" class="link" data-liste-leeren>Liste leeren</button></p></section>' if self.mit_produkten else ""
        hinweis = (' Verkehrszeichen und Produkte können Sie vorher auf den <a href="produkte.html">Produktseiten</a> auswählen.' if self.mit_produkten else "")
        return self.rahmen("anfrage.html", "Anfrage", "Angebot für Verkehrszeichen und Verkehrstechnik anfragen.", f"""
<div class="breite abschnitt zwei"><div><h1>Angebot anfragen</h1>
<p class="einleitung">Schreiben Sie uns, was Sie brauchen. Sie erhalten ein schriftliches Angebot.{hinweis}</p>{liste}
<form class="formular" data-anfrage action="{self.codes('mailto:' + a['email'])}" method="post" enctype="text/plain">
 <label class="breit">{'Weitere Positionen oder Hinweise' if self.mit_produkten else 'Was brauchen Sie?'}<textarea name="Anfrage" rows="6" placeholder="4 Stück Zeichen 283, Ø 420 mm, RA1&#10;4 Rohrpfosten Ø 60 mm, 3500 mm"></textarea></label>
 <label>Behörde oder Firma<input name="Firma" autocomplete="organization"></label>
 <label>Ihr Name<input name="Name" autocomplete="name" required></label>
 <label>Telefon<input name="Telefon" type="tel" autocomplete="tel"></label>
 <label>Lieferort<input name="Lieferort" placeholder="PLZ und Ort"></label>
 <p class="breit knoepfe"><button class="knopf">E-Mail vorbereiten</button><button type="button" class="knopf zweit" data-kopieren>Text kopieren</button></p>
 <p class="breit meldung" data-meldung role="status"></p>
 <p class="breit klein-text">„E-Mail vorbereiten“ öffnet Ihr E-Mail-Programm mit dem fertigen Text. Abgeschickt wird erst, wenn Sie dort auf Senden klicken. Ohne E-Mail-Programm kopieren Sie den Text und fügen ihn in Ihrem Webmail-Postfach ein. Unsere Adresse steht in der ersten Zeile.</p>
</form></div>{self.kontaktkarte()}</div>""", "anfrage.html", katalog=True)

    def kontaktseite(self):
        f = self.f
        karte = "https://www.openstreetmap.org/search?query=" + quote(f"{f['strasse']}, {f['plz']} {f['ort']}")
        return self.rahmen("kontakt.html", "Kontakt", f"Kontakt zu {f['name']}, {f['strasse']}, {f['plz']} {f['ort']}, Telefon {f['telefon']}.", f"""
<div class="breite abschnitt zwei"><div><h1>Kontakt</h1>
<p class="einleitung">Am schnellsten erreichen Sie uns telefonisch. Für längere Listen eignet sich eine E-Mail.</p>
<dl class="angaben"><div><dt>Telefon</dt><dd><a href="{self.tel(f['telefon'])}">{e(f['telefon'])}</a></dd></div>
<div><dt>E-Mail</dt><dd>{self.mail(f['email'])}</dd></div>
<div><dt>Anschrift</dt><dd>{e(f['name'])}<br>{e(f['strasse'])}<br>{e(f['plz'])} {e(f['ort'])}<br><a href="{e(karte)}" rel="noopener">Auf der Karte zeigen (OpenStreetMap)</a></dd></div></dl>
<p>Bitte rufen Sie kurz an, bevor Sie vorbeikommen.</p>
<p class="knoepfe"><a class="knopf" href="anfrage.html">Angebot anfragen</a></p></div>{self.kontaktkarte()}</div>""", "kontakt.html")

    def impressum(self):
        f = self.f
        ust = f"<h2>Umsatzsteuer-Identifikationsnummer</h2><p>{e(f['ust_id'])}</p>" if f.get("ust_id") else ""
        return self.rahmen("impressum.html", "Impressum", f"Impressum von {f['name']}.", f"""<div class="breite abschnitt text"><h1>Impressum</h1>
<p>Angaben nach § 5 Digitale-Dienste-Gesetz</p>
<p>{e(f['name'])}<br>Inhaber: {e(f['inhaber'])}<br>{e(f['strasse'])}<br>{e(f['plz'])} {e(f['ort'])}</p>
<h2>Kontakt</h2><p>Telefon: {e(f['telefon'])}<br>E-Mail: {self.mail(f['email'], self.codes(f['email']))}</p>{ust}
<h2>Verantwortlich für den Inhalt</h2><p>{e(f['inhaber'])}, Anschrift wie oben</p></div>""", index=False)

    def datenschutz(self):
        f, h = self.f, self.cfg.get("hoster", "").strip()
        hoster = f"Die Webseite liegt auf Servern von {e(h)}. Der Anbieter verarbeitet die Daten in unserem Auftrag." if h else "Die Webseite liegt auf Servern eines Hosting-Anbieters, der die Daten in unserem Auftrag verarbeitet."
        loeschung = "Die Protokolldaten werden nach kurzer Zeit gelöscht, sofern sie nicht zur Aufklärung eines Angriffs gebraucht werden."
        if "github" in h.lower():
            hoster = ('Die Webseite liegt bei GitHub Pages, einem Dienst der GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, USA. GitHub speichert nach eigenen Angaben die IP-Adresse der Besucher aus Sicherheitsgründen. '
                      'Dabei können Daten in die USA übertragen werden. GitHub ist nach eigenen Angaben unter dem EU-US Data Privacy Framework zertifiziert. Einzelheiten stehen in der <a href="https://docs.github.com/de/site-policy/privacy-policies/github-general-privacy-statement" rel="noopener">Datenschutzerklärung von GitHub</a>.')
            loeschung = "Wie lange die Protokolldaten gespeichert bleiben, legt GitHub fest. Wir selbst haben darauf keinen Zugriff."
        yahoo = " Unser Postfach wird derzeit bei Yahoo geführt, Anbieter ist die Yahoo EMEA Limited in Irland." if "@yahoo." in self.a["email"] else ""
        liste = """<h2>Anfrageliste</h2><p>Wenn Sie Artikel auf die Anfrageliste setzen, speichert Ihr Browser diese Auswahl auf Ihrem Gerät (Local Storage). Wir haben darauf keinen Zugriff. Die Liste bleibt bestehen, bis Sie sie leeren oder die Browserdaten löschen. Die Speicherung ist für die von Ihnen gewünschte Funktion nötig, Grundlage ist § 25 Abs. 2 Nr. 2 TDDDG.</p>""" if self.mit_produkten else ""
        return self.rahmen("datenschutz.html", "Datenschutz", f"Datenschutzhinweise von {f['name']}.", f"""<div class="breite abschnitt text"><h1>Datenschutz</h1>
<p>Diese Webseite setzt keine Cookies, misst keine Besuche und bindet keine Inhalte fremder Anbieter ein. Schriften und Bilder werden zusammen mit der Webseite ausgeliefert.</p>
<h2>Verantwortlicher</h2><p>{e(f['name'])}, Inhaber {e(f['inhaber'])}<br>{e(f['strasse'])}, {e(f['plz'])} {e(f['ort'])}<br>Telefon {e(f['telefon'])}<br>{self.mail(f['email'])}</p>
<h2>Aufruf der Webseite</h2><p>Beim Aufruf überträgt Ihr Browser technische Daten an den Server: IP-Adresse, Datum und Uhrzeit, aufgerufene Seite, übertragene Datenmenge, Browser und Betriebssystem sowie die zuvor besuchte Seite. Das ist nötig, um die Seite auszuliefern und Angriffe zu erkennen. Rechtsgrundlage ist Art. 6 Abs. 1 Buchst. f DSGVO. {hoster} {loeschung}</p>
{liste}
<h2>Anfragen per E-Mail oder Telefon</h2><p>Das Anfrageformular sendet selbst keine Daten. Es bereitet eine E-Mail vor, die Sie mit Ihrem eigenen Programm verschicken. Ihre Angaben verwenden wir, um die Anfrage zu beantworten und ein Angebot zu erstellen. Rechtsgrundlage ist Art. 6 Abs. 1 Buchst. b DSGVO, bei Ansprechpartnern in Behörden und Firmen Buchst. f.{yahoo} Kommt kein Auftrag zustande, löschen wir die Daten, sobald sie nicht mehr gebraucht werden. Bei Aufträgen gelten die gesetzlichen Aufbewahrungsfristen.</p>
<h2>Ihre Rechte</h2><p>Sie können Auskunft über Ihre Daten verlangen sowie Berichtigung, Löschung, Einschränkung der Verarbeitung und Datenübertragbarkeit. Einer Verarbeitung auf Grundlage von Art. 6 Abs. 1 Buchst. f DSGVO können Sie widersprechen. Außerdem können Sie sich bei einer Aufsichtsbehörde beschweren. Für uns zuständig ist das Bayerische Landesamt für Datenschutzaufsicht, Promenade 18, 91522 Ansbach.</p></div>""", index=False)

    def alle(self):
        yield self.startseite()
        if self.mit_produkten:
            yield from self.produktseiten()
            yield self.zeichenseite()
            yield self.suchseite()
        yield self.anfrageseite()
        yield self.kontaktseite()
        yield self.impressum()
        yield self.datenschutz()
        yield self.rahmen("404.html", "Seite nicht gefunden", "Seite nicht gefunden.",
                          '<div class="breite abschnitt text"><h1>Diese Seite gibt es nicht</h1><p>Vielleicht wurde sie verschoben. Weiter geht es auf der <a href="index.html">Startseite</a>.</p></div>', index=False)

    def katalog_js(self):
        z = [[x["nr"], x["name"], x["groessen"], 1 if x.get("wert") else 0, SUCHWORTE.get(x["nr"], "")] for x in self.zeichen]
        p = [[x["id"], x["name"], x["bild"], x["varianten"], g["id"], x["text"], 1 if x.get("foto") else 0, g["name"]] for g in self.gruppen for x in g["produkte"]]
        return "window.KATALOG=" + json.dumps({"z": z, "p": p}, ensure_ascii=False, separators=(",", ":")) + ";\n"


def pruefe(s):
    """Bricht bei Fehlern ab, die sonst erst auf der fertigen Seite auffallen würden."""
    fehler, ids = [], set()
    for schluessel in ("name", "inhaber", "strasse", "plz", "ort", "telefon", "email"):
        if not s.f.get(schluessel):
            fehler.append(f"einstellungen.json: firma.{schluessel} fehlt")
    for g in s.gruppen:
        for p in g["produkte"]:
            if p["id"] in ids:
                fehler.append(f"produkte.json: Kennung {p['id']} doppelt")
            ids.add(p["id"])
            if not (HIER / "statisch/bilder" / p["bild"]).exists():
                fehler.append(f"produkte.json: Bild {p['bild']} fehlt")
    for z in s.zeichen:
        if not (HIER / "statisch/zeichen" / (z["nr"].replace(".", "_") + ".webp")).exists():
            fehler.append(f"zeichen.json: Bild zu {z['nr']} fehlt")
    if fehler:
        sys.exit("Nicht erstellt:\n  " + "\n  ".join(fehler))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--einstellungen", default=BASIS / "einstellungen.json")
    ap.add_argument("--ziel", default=BASIS / "Zum Hochladen")
    arg = ap.parse_args()
    s, ziel = Seite(lies(arg.einstellungen)), Path(arg.ziel).resolve()
    pruefe(s)
    # Nur in einen Ordner schreiben, den dieses Programm selbst angelegt hat
    if ziel.exists() and any(ziel.iterdir()) and not (ziel / ZEICHEN_DATEI).exists():
        sys.exit(f"Abbruch: {ziel} enthält fremde Dateien und wird nicht überschrieben.")
    ziel.mkdir(parents=True, exist_ok=True)

    neu = {ZEICHEN_DATEI: b""}
    nur_start = {"start.webp", "vorschau.jpg", "logo.png"}
    for x in (HIER / "statisch").rglob("*"):
        rel = x.relative_to(HIER / "statisch")
        if x.is_file() and (s.mit_produkten or not (rel.parts[0] == "zeichen" or rel.parts[0] == "bilder" and rel.name not in nur_start)):
            neu[rel.as_posix()] = x.read_bytes()
    for datei, html in s.alle():
        neu[datei] = html.encode()
    if s.mit_produkten:
        neu["js/katalog.js"] = s.katalog_js().encode()
    heute = datetime.date.today().isoformat()
    urls = "".join(f"<url><loc>{s.domain}/{'' if d == 'index.html' else d}</loc><lastmod>{heute}</lastmod></url>" for d, i in s.seiten.items() if i)
    neu["sitemap.xml"] = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'.encode()
    neu["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {s.domain}/sitemap.xml\n".encode()

    # Abgleichen statt leeren: OneDrive sperrt Ordner während der Synchronisierung
    for rel, inhalt in neu.items():
        x = ziel / rel
        if not x.exists() or x.read_bytes() != inhalt:
            x.parent.mkdir(parents=True, exist_ok=True)
            x.write_bytes(inhalt)
    for x in sorted(ziel.rglob("*"), reverse=True):
        if x.is_file() and x.relative_to(ziel).as_posix() not in neu:
            x.unlink()
        elif x.is_dir() and not any(x.iterdir()):
            try:
                x.rmdir()
            except OSError:
                pass  # leerer Ordner stört nicht
    print(f"Fertig: {len(s.seiten)} Seiten in {ziel}\nProduktübersicht: {'AN' if s.mit_produkten else 'AUS'}")
    if not s.cfg.get("hoster"):
        print("Hinweis: In einstellungen.json fehlt noch der Hoster (für die Datenschutzseite).")


if __name__ == "__main__":
    main()
