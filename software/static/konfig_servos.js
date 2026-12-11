// SPDX-License-Identifier: GPL-3.0-only
// Servo-Kalibrierung (/konfig/servos). Puls 1500 µs ± Ausschlag. Pfeile: ein Druck = 1 Puls (20 ms), danach Signal aus.
// Kein 0-Punkt, keine Grenzen, keine Impulsdauer, kein Wippen (Nutzer 2026-12-09).
$(function () {
  "use strict";
  const ART = {
    schwenk: { titel: "Drehen", minus: "◀ links", plus: "rechts ▶", minT: "links", maxT: "rechts" },
    neige: { titel: "Neigen", minus: "▼ unten", plus: "oben ▲", minT: "unten", maxT: "oben" },
  };
  let aktiv = false, halten = null;

  function meldung(text, fehler) { $("#meldung").text(text).toggleClass("text-danger", !!fehler); }
  function post(daten) {
    return $.ajax({ url: "/api/konfig/servo", method: "POST", contentType: "application/json", data: JSON.stringify(daten) })
      .fail((x) => { loslassen(); meldung((x.responseJSON && x.responseJSON.fehler) || "Auto nicht erreichbar", true); });
  }

  function werteZeigen(n, s) {
    const $b = $(".servo-block[data-servo='" + n + "']");
    ["minus", "plus"].forEach((richt) => {
      const w = s["ausschlag_" + richt + "_us"];
      $b.find(".servo-ausschlag-zeile[data-richt='" + richt + "'] .form-range").val(w); pulseZeigen($b, richt, w, s.mitte_us);
    });
    $b.find(".servo-umk").prop("checked", s.umkehren);
    $b.find(".servo-bremsen").prop("checked", !!s.bremsen);
    $b.find(".servo-pause-zeile .wert").text(s.brems_pause_ms);
    $b.find(".servo-pause-zeile").data("ms", s.brems_pause_ms).toggleClass("opacity-50", !s.bremsen);
    $b.find(".servo-antrieb-zeile").data("n", s.brems_antrieb).toggleClass("opacity-50", !s.bremsen).find(".wert").text(s.brems_antrieb);
  }
  function pulseZeigen($b, richt, w, mitte) {
    const $z = $b.find(".servo-ausschlag-zeile[data-richt='" + richt + "']");
    $z.find(".wert").text(w); $z.find(".puls").text(richt === "plus" ? mitte + w : mitte - w);
  }
  function alleZeigen(d) {
    aktiv = d.aktiv; $.each(d.servos, werteZeigen); $("#servos button, #servos input").prop("disabled", !aktiv);
    if (d.daumen) { $("#daumen-abstand .form-range").val(d.daumen.abstand_ms); daumenZeigen(d.daumen.abstand_ms); }
    if (!aktiv) meldung("Servos sind deaktiviert. In der Übersicht (/konfig) einschalten.");
  }
  function neuLaden() { return $.getJSON("/api/konfig/servos").done(alleZeigen); }

  function loslassen() {
    if (!halten) return;
    const h = halten; halten = null; clearInterval(h.t); h.$k.removeClass("active");
    post({ servo: h.servo, aktion: "halt" }).done((d) => { alleZeigen(d); meldung("Angehalten"); });
  }

  $.getJSON("/api/konfig/servos").done((d) => {
    $.each(d.servos, (n, s) => {
      const a = ART[n] || ART.schwenk, $b = $($("#servo-vorlage").html());
      $b.attr("data-servo", n);
      $b.find(".servo-titel").text(a.titel); $b.find(".servo-pin").text("Pin " + s.pin);
      $b.find(".servo-jog[data-r='-1']").text(a.minus); $b.find(".servo-jog[data-r='1']").text(a.plus);
      $b.find(".servo-jog").each(function () {
        const r = +$(this).data("r");
        // ein Druck = 1 Puls, danach Puls aus (mit „Bremsen“: danach noch Stopp-Pulse)
        $(this).on("click", function () {
          if (!aktiv) return;
          loslassen();
          const $k = $(this).addClass("active");
          post({ servo: n, aktion: "schritt", wert: r }).done((x) => {
            if (!x || !x.gestartet) { $k.removeClass("active"); return; }
            meldung(a.titel + ": " + (r < 0 ? a.minT : a.maxT) + " " + x.pulse + " Puls(e) = " + x.dauer_ms + " ms" +
              (x.pause_ms ? ", Pause " + x.pause_ms + " ms" : "") + (x.bremsen_ms ? ", dann " + x.bremsen_ms + " ms Bremsen" : ""));
            setTimeout(() => { $k.removeClass("active"); neuLaden(); }, x.dauer_ms + (x.pause_ms || 0) + (x.bremsen_ms || 0) + 80);
          });
        });
      });
      const einmal = (aktion, wert, text) => post({ servo: n, aktion: aktion, wert: wert }).done((neu) => { alleZeigen(neu); meldung(text); });
      // Ausschlag je Richtung (links/unten = minus, rechts/oben = plus), −/+ je 1 µs
      $b.find(".servo-ausschlag-zeile").each(function () {
        const $z = $(this), richt = $z.data("richt"), $r = $z.find(".form-range"), rt = richt === "plus" ? a.maxT : a.minT;
        $z.find(".richt-text").text(rt);
        $r.on("input", function () { pulseZeigen($b, richt, +this.value, s.mitte_us); })
          .on("change", function () { einmal("ausschlag_" + richt, +this.value, a.titel + ": Ausschlag " + rt + " " + this.value + " µs gespeichert"); });
        $z.find(".fein").on("click", function () {
          $r.val(Math.max(+$r.attr("min"), Math.min(+$r.attr("max"), +$r.val() + +$(this).data("d")))).trigger("input").trigger("change");
        });
      });
      $b.find(".servo-umk").on("change", function () { einmal("umkehren", this.checked, a.titel + ": umkehren " + (this.checked ? "an" : "aus")); });
      $b.find(".servo-bremsen").on("change", function () { einmal("bremsen", this.checked, a.titel + ": Bremsen " + (this.checked ? "an" : "aus")); });
      // Test: Antriebspulse bei Bremsen, −/+ je 1 (1–5)
      $b.find(".antrieb-fein").on("click", function () {
        const n = Math.max(1, Math.min(5, (+$b.find(".servo-antrieb-zeile").data("n") || 1) + +$(this).data("d")));
        einmal("brems_antrieb", n, a.titel + ": Antriebspulse bei Bremsen " + n + " gespeichert");
      });
      // Pause vor der Bremse, −/+ je 20 ms (0–1000)
      $b.find(".pause-fein").on("click", function () {
        const ms = Math.max(0, Math.min(1000, (+$b.find(".servo-pause-zeile").data("ms") || 0) + +$(this).data("d")));
        einmal("brems_pause", ms, a.titel + ": Pause vor Bremse " + ms + " ms gespeichert");
      });
      $("#servos").append($b);
    });
    alleZeigen(d);
  }).fail(() => meldung("Auto nicht erreichbar", true));

  // Joystick links (Nutzer 2026-12-09): ein Schieberegler = kürzester Abstand bei Anschlag, 500–4000 ms in 50-ms-Schritten.
  // Beim Ziehen nur anzeigen, beim Loslassen speichern. Innen (nach den freien 10 %) 4 × so lang.
  function daumenZeigen(ms) { $("#daumen-abstand .wert").text(ms); $("#daumen-abstand .innen").text(4 * ms); }
  $("#daumen-abstand .form-range").on("input", function () { daumenZeigen(+this.value); });
  $("#daumen-abstand .form-range").on("change", function () {
    const ms = +this.value;
    $.ajax({ url: "/api/konfig/daumen", method: "POST", contentType: "application/json", data: JSON.stringify({ feld: "abstand_ms", wert: ms }) })
      .done((d) => { alleZeigen(d); meldung("Joystick links: Abstand bei Anschlag " + ms + " ms gespeichert (innen " + 4 * ms + " ms)"); })
      .fail(() => { meldung("Auto nicht erreichbar", true); neuLaden(); });
  });

  $("#stopp").on("click", () => {
    loslassen();
    $(".servo-block").each(function () { post({ servo: $(this).data("servo"), aktion: "halt" }).done(alleZeigen); });
    meldung("Gestoppt");
  });
  $(window).on("blur pagehide", loslassen);
  $(document).on("visibilitychange", () => { if (document.hidden) loslassen(); });
});
