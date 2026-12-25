// SPDX-License-Identifier: GPL-3.0-only
// Steueroberfläche: zwei Touch-Pads (Fahren, Kamera), Verbindung per WebSocket zu /ws.
$(function () {
  "use strict";
  const SENDE_MS = 100;            // Fahrbefehl wiederholen, solange gedrückt (Server-Totmann 500 ms)
  const STILL_MS = 1500;           // so lange kein Status vom Auto (sonst alle 200 ms) → Verbindung gilt als tot
  const seite = Date.now().toString(36) + Math.random().toString(36).slice(2);   // Kennung dieser offenen Seite
  let ws = null, wsZuletzt = 0;
  // langer Druck (Joystick, Kamerabild): kein Kontextmenü des Browsers
  $("#steuerung").on("contextmenu dragstart", (e) => e.preventDefault());

  function senden(obj) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(obj)); }

  function verbinden() {
    const neu = ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws?s=" + seite);
    wsZuletzt = Date.now() + 3000;       // Aufbau darf länger dauern
    neu.onopen = () => {
      wsZuletzt = Date.now();
      $("#verbindung").text("verbunden").removeClass("text-bg-danger").addClass("text-bg-success");
    };
    neu.onclose = () => { if (ws === neu) getrennt(300); };
    neu.onmessage = (e) => { if (ws === neu) { wsZuletzt = Date.now(); anzeigen(JSON.parse(e.data)); } };
  }
  function getrennt(ms) {
    ws = null;
    $("#verbindung").text("getrennt").removeClass("text-bg-success").addClass("text-bg-danger");
    setTimeout(verbinden, ms);
  }
  // Nach einem Funkloch merkt der Browser oft lange nicht, dass die Verbindung tot ist → selbst neu verbinden.
  setInterval(() => {
    if (!ws || document.hidden || Date.now() - wsZuletzt <= STILL_MS) return;
    const alt = ws;
    getrennt(0);
    alt.close();
  }, 250);

  // Rand-Warnung (Nutzer 2026-12-10): je näher die Wand, desto stärker der Rand der Seite. Bild oben = vorn.
  // ab 55 cm orange (Stärke 0,15 → 0,35), unter 21 cm rot (0,35 → 0,5). Kein Wert oder weiter weg: unsichtbar.
  function randZeigen(name, cm) {
    const $r = $("#rand-" + name);
    if (cm === null || cm >= 55) { $r.css("opacity", 0); return; }
    const rot = cm < 21;
    const staerke = rot ? 0.35 + 0.15 * (21 - cm) / 21 : 0.15 + 0.2 * (55 - cm) / 34;   // 10.12. halbiert (Nutzer: "Farbe schwächer")
    $r.css({ "--f": rot ? "#dc3545" : "#fd7e14", opacity: Math.min(1, staerke).toFixed(2) });
  }

  function anzeigen(s) {
    if (s.typ !== "status") return;
    const pfeil = { vorn: "▲ ", hinten: "▼ ", links: "◀ ", rechts: "▶ " };
    $.each(s.abstand, (name, cm) => {
      randZeigen(name, cm);
      if (cm === null) { $("#abstand-" + name).hide(); return; }
      $("#abstand-" + name).show().text((pfeil[name] || "") + Math.round(cm) + " cm").toggleClass("nah", cm < 21).toggleClass("mittel", cm >= 21 && cm < 55);
    });
    $("#modus").toggle(s.simuliert.length > 0).attr("title", "Simuliert: " + s.simuliert.join(", "));
    aktivZeigen(s.aktiv || {});
    raederZeigen(s.raeder || {});
  }


  // Deaktivierte Baugruppen ausgrauen (umschalten im Konfig-Programm /konfig).
  function aktivZeigen(a) {
    $("#fahrfeld").toggleClass("aus", !a.motoren);
    $("#kamerafeld").toggleClass("aus", !a.servos);
    // Schalter in den Einstellungen nachführen – nicht, solange die Antwort des Autos aussteht oder kürzer als 1,5 s
    // her ist (Nutzer 9.12.: Kamera-Schalter sprang auf „an“ zurück). So lange gilt der Schalter, nicht der Status.
    const umschalten = (el) => $(el).data("offen") || Date.now() - ($(el).data("seit") || 0) <= 1500;
    $(".bauteil-an").each(function () { if (!umschalten(this)) this.checked = !!a[$(this).data("gruppe")]; });
    const $ks = $('.bauteil-an[data-gruppe="kamera"]');
    kameraBild($ks.length && umschalten($ks[0]) ? $ks.prop("checked") && !!a.kamera : !!a.kamera);
    kameraKnopf();
  }

  // Kopfzeilen-Schalter „Kamera“ (Nutzer 10.12., ersetzt „Kamera neu“): grün = an, rot = aus. Ein Tipp schaltet den
  // Kamera-Schalter der Einstellungen um (gleicher Weg, gespeichert auf dem Auto). Aus und wieder an startet die Kamera neu.
  function kameraKnopf() {
    const an = $('.bauteil-an[data-gruppe="kamera"]').prop("checked");
    $("#kamera-knopf").toggleClass("knopf-an", !!an).toggleClass("knopf-aus", !an);
  }
  $("#kamera-knopf").on("click", function () {
    const $ks = $('.bauteil-an[data-gruppe="kamera"]');
    $ks.prop("checked", !$ks.prop("checked")).trigger("change");
  });

  // Einstellungen: Baugruppe an/aus (gleich wie in der Konfig-Übersicht, gespeichert auf dem Auto)
  $(".bauteil-an").on("change", function () {
    const $s = $(this).data({ seit: Date.now(), offen: true }), an = this.checked, name = $s.attr("aria-label").replace(" an/aus", "");
    if ($s.data("gruppe") === "kamera" && !an) kameraBild(false);   // Bild sofort weg, nicht erst nach der Antwort
    $.ajax({ url: "/api/konfig/aktiv", method: "POST", contentType: "application/json", timeout: 10000,
             data: JSON.stringify({ gruppe: $s.data("gruppe"), an: an }) })
      .done(() => $("#bauteil-meldung").text(name + (an ? " an" : " aus")).removeClass("text-danger"))
      .fail(() => { this.checked = !an; $("#bauteil-meldung").text(name + ": nicht gespeichert").addClass("text-danger"); })
      .always(() => { $s.data({ offen: false, seit: Date.now() }); kameraKnopf(); });
    kameraKnopf();
  });

  // Knopf „Vollbild“ (Nutzer 9.12. "Ja, Knopf"): Browser-Vollbild ein, noch ein Tipp beendet es.
  // Kann der Browser das nicht (z. B. Safari auf dem iPhone), steht kurz „geht nicht“ auf dem Knopf.
  const vollEl = () => document.fullscreenElement || document.webkitFullscreenElement;
  // 10.12.: Aufschrift immer „Vollbild“, grün = Vollbild an, rot = aus
  function vollbildZeigen() { const an = !!vollEl(); $("#vollbild").text("Vollbild").toggleClass("knopf-an", an).toggleClass("knopf-aus", !an); }
  $(document).on("fullscreenchange webkitfullscreenchange", vollbildZeigen);
  $("#vollbild").on("click", function () {
    const d = document, el = d.documentElement;
    const geht = vollEl() ? (d.exitFullscreen || d.webkitExitFullscreen) : (el.requestFullscreen || el.webkitRequestFullscreen);
    if (!geht) { $(this).text("geht nicht"); setTimeout(vollbildZeigen, 2000); return; }
    const p = geht.call(vollEl() ? d : el);
    if (p && p.catch) p.catch(() => { $(this).text("geht nicht"); setTimeout(vollbildZeigen, 2000); });
  });

  // Kamerabild als Hintergrund (MJPEG vom Auto). Bricht der Strom ab, nach 3 s neu verbinden.
  let kameraNeu = null, kameraAn = false, kameraId = "", kameraSeit = 0;
  function kameraBild(an) {
    const $bild = $("#kamera-strom");
    kameraAn = an;
    if (!an) {
      clearTimeout(kameraNeu); kameraNeu = null;
      $bild.remove(); $(".kamera-platzhalter").show(); $("#kamera-hinweis").text("(deaktiviert)");
      return;
    }
    if ($bild.length || kameraNeu) return;
    $("#kamera-hinweis").text("(verbindet …)");
    $('<img id="kamera-strom" alt="" draggable="false">')
      .on("error", function () {
        $(this).remove(); $(".kamera-platzhalter").show(); $("#kamera-hinweis").text("(kein Bild)");
        kameraNeu = setTimeout(() => { kameraNeu = null; }, 3000);
      })
      .attr("src", "/kamera.mjpg?t=" + (kameraId = String(Date.now())))
      .prependTo("#kamerabild");
    kameraSeit = Date.now();
  }
  // Bild-Wächter (Nutzer 9.12.): Reißt die Verbindung ab (Überspielen, WLAN, Handy schläft), bleibt im Browser das
  // letzte Bild ohne Fehlermeldung stehen. Darum alle 2 s beim Auto fragen, ob über diese Verbindung noch Bilder
  // hinausgehen; nein → Bild neu verbinden. Ebenso, wenn die Seite wieder nach vorn kommt.
  function kameraFrisch() {
    clearTimeout(kameraNeu); kameraNeu = null;
    $("#kamera-strom").remove();
    if (kameraAn) kameraBild(true);
  }
  setInterval(() => {
    if (!kameraAn || document.hidden || !$("#kamera-strom").length || Date.now() - kameraSeit < 6000) return;
    $.getJSON("/api/kamera/lebt", { id: kameraId }).done((d) => { if (d && !d.lebt) kameraFrisch(); });
  }, 2000);
  $(document).on("visibilitychange", () => { if (!document.hidden && kameraAn) kameraFrisch(); });


  // Maximale Geschwindigkeit (Einstellungen), 10–100 %. Seit 17.12. auf dem Pi gespeichert und dort für JEDEN
  // Fahrbefehl erzwungen (auch PC-Programm/API). Volle Auslenkung = dieser Wert.
  const $maxTempo = $("#max-tempo");
  function maxTempoZeigen(p) { $maxTempo.val(p); $("#max-tempo-wert").text(p); }
  $.getJSON("/api/konfig").done((k) => { if (k && k.max_tempo) maxTempoZeigen(k.max_tempo); });
  $maxTempo.on("input", function () { $("#max-tempo-wert").text(this.value); })
    .on("change", function () {
      $.ajax({ url: "/api/konfig/max_tempo", method: "POST", contentType: "application/json",
               data: JSON.stringify({ prozent: +this.value }) })
        .done((d) => { if (d && d.max_tempo) maxTempoZeigen(d.max_tempo); });
    });
  const tempo = () => $maxTempo.val() / 100;

  // Fahren: Daumen-Punkt im Feld ziehen. y oben = vor, unten = zurück (Auslenkung = Tempo), x = lenken.
  // Loslassen: Punkt springt in die Mitte, Stopp.
  daumenfeld("#fahrfeld", SENDE_MS,
    (xy) => { const [x, y] = $smooth.prop("checked") ? sanft(xy) : xy;
              senden({ typ: "fahren", x: +x.toFixed(2), y: +y.toFixed(2), tempo: tempo(), schutz: $schutz.prop("checked") }); },
    () => senden({ typ: "stopp" }));

  // Smooth Drive (Nutzer 9.12., Schalter in den Einstellungen, im Browser gespeichert; aus = wie bisher).
  // Werte sind ANNAHME (Startwerte):
  //  - Lenken nimmt mit dem Gas ab: Vollgas → 30 % Lenkung, Stand → volle.
  //  - Kein Einrasten rechts/links (Nutzer 9.12. "rechts links braucht nicht einrasten!").
  const $smooth = $("#smooth").prop("checked", localStorage.getItem("smooth") === "1")
    .on("change", function () { localStorage.setItem("smooth", this.checked ? "1" : "0"); });
  // Protect Car (Nutzer 10.12., Schalter in den Einstellungen, im Browser gespeichert): das Auto (steuerung.py) sperrt
  // vor/zurück, wenn der Sensor in Fahrtrichtung unter dem Stoppabstand misst (8 cm + v · 0,3 s, max. 55 cm). Lenken und Wegfahren bleiben frei.
  const $schutz = $("#schutz").prop("checked", localStorage.getItem("schutz") === "1")
    .on("change", function () { localStorage.setItem("schutz", this.checked ? "1" : "0"); });
  function sanft([x, y]) {
    return [x * (1 - 0.7 * Math.abs(y)), y];                                                // Lenken mit Gas
  }

  // Daumenfeld mit Rückfeder: bei gedrücktem Punkt alle ms beiTakt([x, y], gedrücktSeitMs), beim Loslassen beiEnde().
  // Zwei kurze Tipps (< 250 ms gedrückt, < 350 ms Abstand) rufen beiDoppeltipp() statt beiEnde().
  function daumenfeld(sel, ms, beiTakt, beiEnde, beiDoppeltipp, eckig) {
    const $f = $(sel), $d = $f.find(".daumen");
    let aktiv = null, xy = [0, 0], takt = null, start = 0, letzterTipp = 0;
    function pos(e) {
      const r = $f[0].getBoundingClientRect(), rad = r.width / 2;
      let x = (e.clientX - r.left - rad) / rad, y = -(e.clientY - r.top - rad) / rad;
      if (eckig) { x = Math.max(-1, Math.min(1, x)); y = Math.max(-1, Math.min(1, y)); }   // Quadrat: x und y getrennt begrenzen
      else { const d = Math.hypot(x, y); if (d > 1) { x /= d; y /= d; } }
      $d.css({ left: (50 + x * 50) + "%", top: (50 - y * 50) + "%" });
      xy = [x, y];
    }
    $f.on("pointerdown", (e) => {
      aktiv = e.pointerId; $f[0].setPointerCapture(aktiv); $f.addClass("aktiv"); pos(e);
      start = Date.now(); beiTakt(xy, 0); takt = setInterval(() => beiTakt(xy, Date.now() - start), ms);
    });
    $f.on("pointermove", (e) => { if (e.pointerId === aktiv) { pos(e); if (eckig) beiTakt(xy, Date.now() - start); } });   // eckig: sofort senden
    $f.on("pointerup pointercancel", (e) => {
      if (e.pointerId !== aktiv) return;
      aktiv = null; clearInterval(takt); xy = [0, 0];
      $f.removeClass("aktiv"); $d.css({ left: "50%", top: "50%" });
      const jetzt = Date.now(), kurz = e.type === "pointerup" && jetzt - start < 250;
      if (beiDoppeltipp && kurz && jetzt - letzterTipp < 350) { letzterTipp = 0; beiDoppeltipp(); return; }
      letzterTipp = kurz ? jetzt : 0;
      beiEnde();
    });
  }

  // Kamera-Servos (Nutzer 7.12.): solange gedrückt, ein Schritt nach dem anderen mit den Einstellungen aus /konfig/servos
  // (Ausschlag, Bremsen). x rechts = rechts drehen, y oben = oben neigen, erste 10 % frei (Zero), erst ab 150 ms gedrückt.
  // Takt nach Auslenkung macht der Zero (Nutzer 9.12., einstellbar auf /konfig/servos).
  // Loslassen = sofort Halt. Kein 0-Punkt, keine Grenzen, keine Modi (Nutzer 9.12.).
  // 14.12.: 180°-Servos. Quadratisches Feld, Auslenkung = Winkel (Anschlag = Endlage, 10 % = 10 % des Wegs), sofort, ohne Verzögerung.
  daumenfeld("#kamerafeld", 50, ([x, y]) => {
    senden({ typ: "kamera", x: +x.toFixed(2), y: +y.toFixed(2) });
  }, () => { senden({ typ: "kamera_halt" }); }, null, true);

  // Doppeltipp (oder Doppelklick) auf das Kamerabild öffnet die Einstellungen.
  // Eigene Erkennung, weil dblclick auf Touchgeräten nicht überall zuverlässig kommt.
  const einstellungen = new bootstrap.Modal("#einstellungen");
  let letzterTipp = 0;
  $("#kamerabild").on("pointerup", () => {
    const jetzt = Date.now();
    if (jetzt - letzterTipp < 300) { letzterTipp = 0; einstellungen.show(); } else { letzterTipp = jetzt; }
  });

  verbinden();
});
