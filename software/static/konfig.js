// SPDX-License-Identifier: GPL-3.0-only
// Konfig-Programm (Übersicht /konfig mit Baugruppen, Unterseite /konfig/motoren): je Motor testen, Rad zuordnen, umkehren; Baugruppen an/aus. Speichert auf dem Auto.
$(function () {
  "use strict";
  const RAEDER = ["vorn_links", "vorn_rechts", "hinten_links", "hinten_rechts"];
  const NAME = { vorn_links: "vorn links", vorn_rechts: "vorn rechts", hinten_links: "hinten links", hinten_rechts: "hinten rechts" };
  const GRUPPEN = { motoren: "Motoren", ultraschall: "Abstandsmesser", servos: "Servos (Kamerakopf)", kamera: "Kamera" };
  let countdown = null, laeuft = null;   // laeuft = Motor, dessen Test gerade läuft
  function testEnde() { clearInterval(countdown); laeuft = null; $(".rad-test").removeClass("active").each(function () { $(this).text("Test 3 s"); }); }

  function post(url, daten) {
    return $.ajax({ url: url, method: "POST", contentType: "application/json", data: JSON.stringify(daten || {}) })
      .fail((x) => meldung((x.responseJSON && x.responseJSON.fehler) || "Fehler beim Speichern", true));
  }
  function meldung(text, fehler) { $("#meldung").text(text).toggleClass("text-danger", !!fehler); }

  function zeigen(k) {
    const $r = $("#raeder").empty();
    // Eine Zeile je Motor (feste Pins). Auswahl = welches Rad er antreibt.
    Object.keys(k.kanaele || {}).sort().forEach((kanal, i) => {
      const m = k.kanaele[kanal], $z = $($("#rad-vorlage").html()), titel = "Motor " + (i + 1);
      $z.attr("data-kanal", kanal).find(".rad-name").text(titel + " · " + m.treiber);
      $z.find(".rad-pins").text("EN " + m.en + " · IN1 " + m.in1 + " · IN2 " + m.in2);
      $z.toggleClass("frei", !m.rad);
      $z.find(".rad-umk input").prop("checked", m.umkehren).on("change", function () {
        const an = this.checked;
        post("/api/konfig/motor", { kanal: kanal, umkehren: an }).done((neu) => { zeigen(neu); meldung(titel + ": umkehren " + (an ? "an" : "aus") + " gespeichert"); });
      });
      $z.find("select").val(m.rad || "").on("change", function () {
        const rad = this.value, vorher = Object.keys(k.kanaele).find((n) => n !== kanal && rad && k.kanaele[n].rad === rad);
        post("/api/konfig/motor", { kanal: kanal, rad: rad }).done((neu) => {
          zeigen(neu);
          meldung(titel + " → " + (rad ? NAME[rad] : "nicht zugeordnet") + " gespeichert." +
            (vorher ? " " + $(".rad-zeile[data-kanal='" + vorher + "'] .rad-name").text().split(" · ")[0] + " ist jetzt nicht zugeordnet." : ""));
          if (vorher) $(".rad-zeile[data-kanal='" + vorher + "']").addClass("getauscht");
        });
      });
      $z.find(".rad-test").prop("disabled", !k.aktiv.motoren).on("click", function () {
        const $k = $(this);
        if (laeuft === kanal) { testEnde(); post("/api/konfig/stopp").done(() => meldung(titel + ": gestoppt")); return; }   // erneut klicken = Stopp
        post("/api/konfig/radtest", { kanal: kanal }).done(() => {
          testEnde(); laeuft = kanal; $k.addClass("active").text("Stopp");
          let rest = 3; meldung(titel + " dreht vorwärts … " + rest + " s");
          countdown = setInterval(() => {
            rest -= 1;
            if (rest > 0) meldung(titel + " dreht vorwärts … " + rest + " s");
            else { testEnde(); meldung(titel + ": fertig. Welches Rad hat gedreht, und in welche Richtung?"); }
          }, 1000);
        });
      });
      $r.append($z);
    });
    if ($r.length) {
      const belegt = Object.values(k.kanaele).map((m) => m.rad);
      const fehlt = RAEDER.filter((r) => !belegt.includes(r)).map((r) => NAME[r]);
      $("#fehlend").text(fehlt.length ? "Ohne Motor: " + fehlt.join(", ") + " – diese Räder fahren nicht." : "");
      $("#drossel").val(k.drossel); $("#drossel-wert").text(k.drossel);
    }
    if ($r.length && !k.aktiv.motoren) meldung("Motoren sind deaktiviert. In der Übersicht (/konfig) einschalten, um zu testen.");

    const $g = $("#gruppen").empty();
    $.each(GRUPPEN, (gruppe, text) => {
      const $s = $('<label class="form-check form-switch"><input class="form-check-input" type="checkbox"> <span></span></label>');
      $s.find("span").text(text);
      $s.find("input").prop("checked", !!k.aktiv[gruppe]).on("change", function () {
        post("/api/konfig/aktiv", { gruppe: gruppe, an: this.checked }).done((neu) => { zeigen(neu); meldung(text + (this.checked ? " an" : " aus")); });
      });
      $g.append($s);
    });
  }

  $("#drossel").on("input", function () { $("#drossel-wert").text(this.value); })
    .on("change", function () { const p = +this.value; post("/api/konfig/drossel", { prozent: p }).done(() => meldung("Drossel " + p + " % gespeichert")); });
  $("#stopp").on("click", () => { testEnde(); post("/api/konfig/stopp").done(() => meldung("Gestoppt")); });
  $.getJSON("/api/konfig").done(zeigen).fail(() => meldung("Auto nicht erreichbar", true));
});
