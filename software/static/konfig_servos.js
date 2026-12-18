// SPDX-License-Identifier: GPL-3.0-only
// Servo-Kalibrierung (/konfig/servos), 180°-Positionsservos: Pfeil = ein Schritt in Grad, Mitte = Mittelstellung.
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
    $b.find(".servo-winkel").text(s.signal ? s.winkel : s.winkel + " (noch nicht angefahren)");
    $b.find(".servo-bereich").text("Bereich " + s.min_grad + "–" + s.max_grad + "°");
    $b.find(".servo-umk").prop("checked", s.umkehren);
    $b.find(".servo-schritt-zeile").data("n", s.schritt_grad).find(".wert").text(s.schritt_grad);
    if (!$b.find(".servo-tempo").is(":active")) $b.find(".servo-tempo").val(s.max_grad_s);
    $b.find(".servo-tempo-wert").text(tempoText(s.max_grad_s));
    $b.find(".servo-grenze-zeile").each(function () {
      const $z = $(this).find(".servo-grenze-zahl");
      if (!$z.is(":focus")) $z.val(s[$(this).data("feld")]);
    });
  }
  function tempoText(v) { return +v ? v + " °/s" : "ungebremst"; }
  function alleZeigen(d) {
    aktiv = d.aktiv; $.each(d.servos, werteZeigen); $("#servos button, #servos input").prop("disabled", !aktiv);
    if (!aktiv) meldung("Servos sind deaktiviert. In der Übersicht (/konfig) einschalten.");
  }
  function neuLaden() { return $.getJSON("/api/konfig/servos").done(alleZeigen); }

  function loslassen() {}

  $.getJSON("/api/konfig/servos").done((d) => {
    $.each(d.servos, (n, s) => {
      const a = ART[n] || ART.schwenk, $b = $($("#servo-vorlage").html());
      $b.attr("data-servo", n);
      $b.find(".servo-titel").text(a.titel); $b.find(".servo-pin").text("Pin " + s.pin);
      $b.find(".servo-jog[data-r='-1']").text(a.minus); $b.find(".servo-jog[data-r='1']").text(a.plus);
      $b.find(".servo-jog").on("click", function () {
        if (!aktiv) return;
        const r = +$(this).data("r");
        post({ servo: n, aktion: "schritt", wert: r }).done((x) => { alleZeigen(x); meldung(a.titel + ": " + (r < 0 ? a.minT : a.maxT) + ", Winkel " + x.servos[n].winkel + "°"); });
      });
      $b.find(".servo-mitte-knopf").on("click", function () {
        if (!aktiv) return;
        post({ servo: n, aktion: "mitte" }).done((x) => { alleZeigen(x); meldung(a.titel + ": Mitte " + x.servos[n].winkel + "°"); });
      });
      const einmal = (aktion, wert, text) => post({ servo: n, aktion: aktion, wert: wert }).done((neu) => { alleZeigen(neu); meldung(text); });
      $b.find(".servo-umk").on("change", function () { einmal("umkehren", this.checked, a.titel + ": umkehren " + (this.checked ? "an" : "aus")); });
      $b.find(".schritt-fein").on("click", function () {
        const g = Math.max(1, Math.min(30, (+$b.find(".servo-schritt-zeile").data("n") || 5) + +$(this).data("d")));
        einmal("schritt_grad", g, a.titel + ": Schritt " + g + "° gespeichert");
      });
      // Geschwindigkeit drosseln
      $b.find(".servo-tempo").on("input", function () { $b.find(".servo-tempo-wert").text(tempoText(this.value)); })
        .on("change", function () { einmal("max_grad_s", +this.value, a.titel + ": Tempo " + tempoText(this.value) + " gespeichert"); });
      // Anschläge und Nullpunkt
      const FELD = { min_grad: "Anschlag " + a.minT, max_grad: "Anschlag " + a.maxT, mitte_grad: "Nullpunkt" };
      $b.find(".servo-grenze-zeile[data-feld='min_grad'] .servo-grenze-name").text(a.minT + " (min)");
      $b.find(".servo-grenze-zeile[data-feld='max_grad'] .servo-grenze-name").text(a.maxT + " (max)");
      $b.find(".servo-grenze-zeile").each(function () {
        const feld = $(this).data("feld"), $zahl = $(this).find(".servo-grenze-zahl");
        $(this).find(".servo-grenze-hier").on("click", () =>
          einmal(feld, "hier", a.titel + ": " + FELD[feld] + " auf aktuellen Winkel gesetzt"));
        $zahl.on("change keydown", function (e) {
          if (e.type === "keydown" && e.key !== "Enter") return;
          einmal(feld, +this.value, a.titel + ": " + FELD[feld] + " " + this.value + "° gespeichert");
          this.blur();
        });
      });
      $b.find(".servo-grenzen-frei").on("click", () =>
        einmal("grenzen_frei", null, a.titel + ": Anschläge freigegeben (0–180°) – Vorsicht, nicht gegen das Gehäuse fahren"));
      $("#servos").append($b);
    });
    alleZeigen(d);
  }).fail(() => meldung("Auto nicht erreichbar", true));
  $("#stopp").on("click", () => {
    loslassen();
    $(".servo-block").each(function () { post({ servo: $(this).data("servo"), aktion: "halt" }).done(alleZeigen); });
    meldung("Gestoppt");
  });
  $(window).on("blur pagehide", loslassen);
  $(document).on("visibilitychange", () => { if (document.hidden) loslassen(); });
});
