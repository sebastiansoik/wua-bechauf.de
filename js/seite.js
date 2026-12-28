/* Suche, Auswahlfenster und Anfrageliste. Läuft ganz im Browser, es gibt keinen Serverteil. */
(() => {
  const $ = (s, w = document) => w.querySelector(s), $$ = (s, w = document) => [...w.querySelectorAll(s)];
  const K = window.KATALOG, SPEICHER = "bechauf-anfrage";
  const neu = (tag, eig = {}, ...kinder) => { const n = Object.assign(document.createElement(tag), eig); n.append(...kinder); return n; };

  /* ---------- Suche ---------- */
  const glatt = t => t.toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss");
  const zeichen = K ? K.z.map(([nr, name, groessen, wert, extra]) => ({ nr, name, groessen, wert, bild: `zeichen/${nr.replace(".", "_")}.webp`, n: glatt(name), t: glatt(`${nr} ${name} ${extra}`) })) : [];
  const produkte = K ? K.p.map(([id, name, bild, varianten, gruppe, text, foto, gname]) => ({ id, name, bild: "bilder/" + bild, varianten, gruppe, foto, n: glatt(name), t: glatt(`${name} ${text} ${gname} ${varianten.join(" ")}`) })) : [];
  const suche = (liste, frage) => {
    const q = glatt(frage).replace(/\b(zeichen|vz|nr\.?|schild)\b/g, " ").replace(/\s+/g, " ").trim();
    if (!q) return [];
    const worte = q.split(" ");
    const rang = x => {
      if (x.nr) {
        if (x.nr === q) return 0;
        // 274-30 meint Zeichen 274 mit dem Wert 30
        if (x.wert && q.startsWith(x.nr + "-")) return 0;
        if (x.nr.startsWith(q)) return 1;
        if (/^\d{3,4}([.-]\d*)?$/.test(q)) return 9;
      }
      if (!worte.every(w => x.t.includes(w))) return 9;
      return x.n.startsWith(q) ? 2 : worte.every(w => x.n.includes(w)) ? 3 : 4;
    };
    return liste.map((x, i) => [rang(x), i, x]).filter(r => r[0] < 9).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(r => r[2]);
  };
  const karte = z => {
    const knopf = neu("button", { type: "button", className: "zeichen" },
      neu("span", { className: "zeichen-bild" }, neu("img", { src: z.bild, alt: "", loading: "lazy" })), neu("b", { textContent: z.nr }), neu("span", { className: "zeichen-name", textContent: z.name.replace(/(?<=[a-zäöüß])(geschwindigkeit|überweg|verbot|fahrzeuge|verkehr|richtung|straße)/g, "\u00ad$1") }));
    knopf.dataset.zeichen = z.nr;
    return neu("li", {}, knopf);
  };

  const finder = $("[data-finder]");
  if (finder && K) {
    const liste = $("[data-finder-liste]"), stand = $("[data-finder-stand]"), anfang = [...liste.children];
    const los = () => {
      const frage = finder.value.trim(), treffer = suche(zeichen, frage);
      if (!frage) { liste.replaceChildren(...anfang); stand.textContent = "Häufig angefragt"; return; }
      liste.replaceChildren(...treffer.slice(0, 10).map(karte));
      stand.textContent = !treffer.length ? "Kein Zeichen gefunden. Versuchen Sie es mit der Nummer oder einem anderen Wort."
        : treffer.length > 10 ? `10 von ${treffer.length} Treffern` : treffer.length === 1 ? "1 Treffer" : `${treffer.length} Treffer`;
    };
    finder.addEventListener("input", los);
    if (finder.value) los();
  }

  const filter = $("[data-filter]");
  if (filter && K) {
    const karten = new Map($$(".kategorie li").map(li => [li.firstElementChild.dataset.zeichen, li]));
    const los = () => {
      const frage = filter.value.trim(), treffer = frage ? new Set(suche(zeichen, frage).map(z => z.nr)) : null;
      karten.forEach((li, nr) => { li.hidden = !!treffer && !treffer.has(nr); });
      $$(".kategorie").forEach(k => { k.hidden = !!treffer && !$("li:not([hidden])", k); });
      $(".sprungleiste").hidden = !!treffer;
      $("[data-filter-leer]").hidden = !treffer || treffer.size > 0;
      $("[data-filter-stand]").textContent = treffer ? `${treffer.size} Treffer` : "";
    };
    filter.addEventListener("input", los);
    if (filter.value) los();
  }

  if ($("[data-suche]") && K) {
    const frage = (new URLSearchParams(location.search).get("q") || "").trim();
    if (frage) {
      $("#kopfsuche").value = frage;
      const z = suche(zeichen, frage), p = suche(produkte, frage), zahl = z.length + p.length;
      $("[data-suche-stand]").textContent = zahl ? `${zahl} Treffer für „${frage}“` : `Zu „${frage}“ haben wir hier nichts gefunden. Fragen Sie trotzdem an, vieles können wir beschaffen.`;
      $("[data-suche-produkte]").append(...p.map(x => neu("li", {}, neu("a", { className: "kachel", href: `produkte-${x.gruppe}.html#${x.id}` },
        neu("span", { className: "kachel-bild" }, neu("img", { src: x.bild, alt: "", className: x.foto ? "foto" : "frei", loading: "lazy" })), neu("strong", { textContent: x.name })))));
      $("[data-suche-zeichen]").append(...z.map(karte));
      if (p.length && z.length) $("[data-suche-produkte]").style.marginBottom = "2rem";
    }
  }

  /* ---------- Anfrageliste ---------- */
  let liste = [];
  try { const alt = JSON.parse(localStorage.getItem(SPEICHER)); if (Array.isArray(alt)) liste = alt.filter(x => x && x.titel && x.menge > 0); } catch { /* Speicher gesperrt: Liste gilt nur für diese Seite */ }
  const sichern = () => {
    try { liste.length ? localStorage.setItem(SPEICHER, JSON.stringify(liste)) : localStorage.removeItem(SPEICHER); } catch { /* siehe oben */ }
    $$("[data-anzahl]").forEach(n => { n.textContent = liste.length; n.hidden = !liste.length; n.setAttribute("aria-label", `${liste.length} Positionen`); });
  };
  if (K) sichern();

  const dialog = neu("dialog");
  const oeffnen = x => {
    const istZeichen = !!x.nr, werte = istZeichen ? x.groessen : x.varianten;
    const feld = (text, el) => neu("label", {}, text, el);
    const auswahl = werte.length ? neu("select", {}, ...werte.map(w => neu("option", { textContent: w })), neu("option", { textContent: "bitte beraten" })) : null;
    if (auswahl && istZeichen && werte.length > 1) auswahl.selectedIndex = 1; // Größe 2 ist der Regelfall
    const folie = istZeichen ? neu("select", {}, ...["bitte beraten", "RA1", "RA2", "RA3"].map(w => neu("option", { textContent: w }))) : null;
    const angabe = neu("input", { maxLength: 200, required: !!x.wert, placeholder: x.wert ? "z. B. " + ({ 108: "8 %", 110: "8 %", 262: "3,5 t", 263: "8 t", 264: "2,2 m", 265: "3,8 m", 266: "10 m", 273: "50 m" }[x.nr] || "30 km/h") : "" });
    const menge = neu("input", { type: "number", min: 1, max: 99999, value: 1, required: true, className: "kurz", inputMode: "numeric" });
    const titel = istZeichen ? `Zeichen ${x.nr}` : x.name;
    const form = neu("form", { method: "dialog", className: "auswahl" },
      neu("div", { className: "auswahl-bild" }, neu("img", { src: x.bild, alt: "" })),
      neu("div", {}, neu("h2", { id: "auswahl-titel", textContent: titel }), ...(istZeichen ? [neu("p", { textContent: x.name })] : []),
        ...(auswahl ? [feld(istZeichen ? "Größe" : "Ausführung", auswahl)] : []), ...(folie ? [feld("Folienklasse", folie)] : []),
        feld(x.wert ? "Wert auf dem Schild" : "Hinweis (freiwillig)", angabe), feld("Stückzahl", menge),
        neu("p", { className: "knoepfe" }, neu("button", { className: "knopf", textContent: "Auf die Anfrageliste" }), neu("button", { type: "button", className: "knopf zweit", textContent: "Schließen", onclick: () => dialog.close() }))));
    form.addEventListener("submit", () => {
      const details = [istZeichen ? x.name : "", auswahl?.value === "bitte beraten" ? (istZeichen ? "Größe" : "Ausführung") + " bitte beraten" : auswahl?.value,
        folie ? (folie.value === "bitte beraten" ? "Folie bitte beraten" : folie.value) : "", angabe.value.trim()].filter(Boolean).join(", ");
      const n = Math.max(1, Math.round(+menge.value) || 1), da = liste.find(p => p.titel === titel && p.details === details);
      da ? da.menge += n : liste.push({ titel, details, bild: x.bild, menge: n });
      sichern();
      melden(`${titel} steht auf Ihrer Anfrageliste.`);
    });
    dialog.setAttribute("aria-labelledby", "auswahl-titel");
    dialog.replaceChildren(form);
    if (!dialog.isConnected) document.body.append(dialog);
    dialog.showModal();
    (auswahl || angabe).focus();
  };
  dialog.addEventListener("click", ev => { if (ev.target === dialog) dialog.close(); });
  document.addEventListener("click", ev => {
    const k = ev.target.closest("[data-zeichen], [data-produkt]");
    if (!k || !K) return;
    const x = k.dataset.zeichen ? zeichen.find(z => z.nr === k.dataset.zeichen) : produkte.find(p => p.id === k.dataset.produkt);
    if (x) oeffnen(x);
  });

  let hinweis, uhr;
  const melden = text => {
    if (!hinweis) {
      hinweis = neu("div", { role: "status" });
      hinweis.style.cssText = "position:fixed;right:1rem;bottom:1rem;left:auto;max-width:calc(100% - 2rem);background:#16191c;color:#fff;padding:.8rem 1.1rem;border-radius:3px;z-index:5";
      document.body.append(hinweis);
    }
    const link = neu("a", { href: "anfrage.html", textContent: "Zur Anfrage" });
    link.style.cssText = "color:#fff;font-weight:600;margin-left:.9rem;white-space:nowrap";
    hinweis.replaceChildren(text, link);
    hinweis.hidden = false;
    clearTimeout(uhr);
    uhr = setTimeout(() => { hinweis.hidden = true; }, 6000);
  };

  const form = $("[data-anfrage]");
  if (!form) return;
  const bereich = $("[data-liste]"), meldung = $("[data-meldung]");
  const zeigen = () => {
    if (!bereich) return;
    bereich.hidden = !liste.length;
    $("[data-liste-inhalt]").replaceChildren(...liste.map(p => {
      const menge = neu("input", { type: "number", min: 1, max: 99999, value: p.menge, ariaLabel: `Stückzahl ${p.titel}`, oninput() { if (+this.value >= 1) { p.menge = Math.round(+this.value); sichern(); } }, onchange() { this.value = p.menge; } });
      return neu("li", {}, neu("img", { src: p.bild, alt: "" }), neu("div", {}, neu("b", { textContent: p.titel }), neu("small", { textContent: p.details })), menge,
        neu("button", { type: "button", className: "link", textContent: "Entfernen", ariaLabel: `${p.titel} entfernen`, onclick() { liste.splice(liste.indexOf(p), 1); sichern(); zeigen(); } }));
    }));
  };
  zeigen();
  $("[data-liste-leeren]")?.addEventListener("click", () => { liste = []; sichern(); zeigen(); });

  const mailto = form.getAttribute("action");
  const wert = n => form.elements[n].value.trim();
  const positionen = () => (bereich ? liste : []).map(p => `${p.menge} Stück ${p.titel}${p.details ? ", " + p.details : ""}`);
  const text = () => ["Guten Tag,", "", "bitte senden Sie uns ein Angebot über folgende Positionen:", "", ...positionen(), ...(wert("Anfrage") ? [...(positionen().length ? [""] : []), wert("Anfrage")] : []), "",
    ...[["Lieferort", wert("Lieferort")], ["Telefon", wert("Telefon")]].filter(z => z[1]).map(z => z.join(": ")), "", "Mit freundlichen Grüßen", wert("Name"), wert("Firma")].join("\n").replace(/\n{3,}/g, "\n\n").trim();
  const fertig = () => {
    if (!positionen().length && !wert("Anfrage")) { meldung.textContent = "Bitte tragen Sie ein, was Sie brauchen."; form.elements.Anfrage.focus(); return false; }
    return form.reportValidity();
  };
  const kopieren = async t => {
    try { await navigator.clipboard.writeText(t); return true; } catch {
      const feld = neu("textarea", { value: t }); form.append(feld); feld.select();
      const ok = document.execCommand("copy"); feld.remove(); return ok;
    }
  };
  form.addEventListener("submit", async ev => {
    ev.preventDefault();
    if (!fertig()) return;
    const betreff = "Anfrage" + (wert("Firma") || wert("Name") ? " " + (wert("Firma") || wert("Name")) : "");
    const link = t => `${mailto}?subject=${encodeURIComponent(betreff)}&body=${encodeURIComponent(t.replace(/\n/g, "\r\n"))}`;
    let ziel = link(text());
    meldung.textContent = "Ihr E-Mail-Programm sollte sich jetzt öffnen. Falls nicht, nutzen Sie „Text kopieren“.";
    if (ziel.length > 1900) { // Outlook und Windows schneiden längere Adressen ab
      const ok = await kopieren(text());
      ziel = ok ? link("Bitte hier einfügen (Strg+V).") : "";
      meldung.textContent = ok ? "Die Liste ist zu lang für die automatische Übergabe. Der Text ist kopiert, fügen Sie ihn in die geöffnete E-Mail mit Strg+V ein." : "Die Liste ist zu lang für die automatische Übergabe. Bitte teilen Sie sie auf zwei Anfragen auf.";
    }
    if (ziel) location.href = ziel;
  });
  $("[data-kopieren]").addEventListener("click", async () => {
    if (fertig()) meldung.textContent = await kopieren(`An: ${mailto.slice(7)}\n\n${text()}`) ? "Kopiert. Fügen Sie den Text in eine neue E-Mail ein. Unsere Adresse steht in der ersten Zeile." : "Kopieren wird von diesem Browser nicht erlaubt.";
  });
})();
