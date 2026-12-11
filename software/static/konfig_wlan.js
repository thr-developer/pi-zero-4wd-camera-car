// SPDX-License-Identifier: GPL-3.0-only
// WLAN-Seite (/konfig/wlan): Modus Router/Auto/Hotspot, Hotspot-Name/Passwort, bekannte WLANs. Passwörter werden
// nur an den Zero geschickt (NetworkManager) und nie angezeigt.
$(function () {
  "use strict";
  let stand = null;

  function meldung(text, fehler) { $("#meldung").text(text).toggleClass("text-danger", !!fehler); }
  function post(url, daten) {
    return $.ajax({ url: url, method: "POST", contentType: "application/json", data: JSON.stringify(daten) })
      .fail((x) => meldung((x.responseJSON && x.responseJSON.fehler) || "Auto nicht erreichbar", true));
  }

  function zeigen(s) {
    stand = s;
    $("#jetzt").text(s.verbunden
      ? (s.ist_hotspot ? "Hotspot „" + (s.hotspot_ssid || "") + "“ ist an" : "Im Router-Netz „" + s.verbunden + "“") + " · IP " + (s.ip || "–")
      : "Keine WLAN-Verbindung");
    $("input[name=modus][value=" + s.modus + "]").prop("checked", true);
    $(".hs-ip").text(s.hotspot_ip);
    // Name: gespeicherter Hotspot, sonst wie der Hostname des Autos (änderbar)
    if (!$("#hs-ssid").val()) $("#hs-ssid").val(s.hotspot_ssid || s.hotspot_vorschlag);
    const $n = $("#netze").empty();
    s.netze.forEach((n) => $n.append($('<li class="list-group-item"></li>').text(n.ssid + (n.aktiv ? "  · verbunden" : ""))));
    if (!s.netze.length) $n.append('<li class="list-group-item text-secondary">keine</li>');
    zurueckText();
  }
  function zurueckText() {
    const m = $("input[name=modus]:checked").val(), hs = stand && stand.hotspot_ssid, ip = stand && stand.hotspot_ip;
    let t = "";
    if (m === "hotspot" || m === "auto")
      t = "Danach erreichst du das Auto so: Handy/PC mit dem WLAN „" + (hs || "?") + "“ verbinden, die Steuerseite öffnet sich, sonst http://" + ip + "/. " +
        "Zurück ins Router-Netz: hier „Router-Netz“ wählen und „jetzt umschalten“.";
    if (m === "hotspot") t += " Im Modus Hotspot kommt der Hotspot auch nach jedem Neustart.";
    if (m === "router") t = "Der Zero verbindet sich mit einem bekannten WLAN. Danach ist er wieder unter seiner Router-Adresse erreichbar.";
    $("#zurueck").text(t);
  }
  $("input[name=modus]").on("change", zurueckText);

  function laden() { return $.getJSON("/api/wlan").done(zeigen).fail((x) => meldung((x.responseJSON && x.responseJSON.fehler) || "Auto nicht erreichbar", true)); }

  function modusSenden(jetzt) {
    const m = $("input[name=modus]:checked").val();
    if (!m) return;
    if (jetzt && !window.confirm("Jetzt umschalten? Die Verbindung zu dieser Seite reißt ab.\n\n" + $("#zurueck").text())) return;
    post("/api/wlan/modus", { modus: m, jetzt: jetzt }).done(() => {
      meldung(jetzt ? "Schaltet in 2 s um. Diese Seite verliert gleich die Verbindung." : "Modus gespeichert, gilt ab dem nächsten Neustart.");
      if (!jetzt) laden();
    });
  }
  $("#modus-speichern").on("click", () => modusSenden(false));
  $("#modus-jetzt").on("click", () => modusSenden(true));

  $("#hs-speichern").on("click", () => {
    post("/api/wlan/hotspot", { ssid: $("#hs-ssid").val(), passwort: $("#hs-pw").val() })
      .done((s) => { $("#hs-pw").val(""); zeigen(s); meldung("Hotspot gespeichert (nicht umgeschaltet)."); });
  });
  $("#netz-speichern").on("click", () => {
    post("/api/wlan/netz", { ssid: $("#netz-ssid").val(), passwort: $("#netz-pw").val() })
      .done((s) => { $("#netz-ssid, #netz-pw").val(""); zeigen(s); meldung("WLAN eingetragen."); });
  });

  laden();
});
