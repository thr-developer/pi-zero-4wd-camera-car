# Überspielt die Modellauto-Software per SSH auf den Pi Zero (Host "zero" aus ~/.ssh/config)
# und startet den Dienst "auto" neu.
# Aufruf im Ordner software:   .\ueberspielen.ps1            (Port 80)
#                              .\ueberspielen.ps1 -Port 8000
param(
    [int]$Port = 80,
    [string]$Ziel = "zero"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# Nur, was der Pi braucht: keine Sicherungen (*_vor_*), Entwürfe, Bilder, Verlauf; zustand/ (Schalter) bleibt auf dem Pi
$paket = Join-Path $env:TEMP "auto_paket.tgz"
tar -czf $paket --exclude="*_vor_*" --exclude="__pycache__" --exclude="*.png" --exclude="designs" --exclude="verlauf" --exclude="zustand" --exclude="ueberspielen.ps1" .
if ($LASTEXITCODE) { throw "Packen fehlgeschlagen" }

Write-Host "Kopiere auf $Ziel ..."
scp -q $paket "${Ziel}:/tmp/auto_paket.tgz"
if ($LASTEXITCODE) { throw "Kopieren fehlgeschlagen" }

$befehl = @"
set -e
# alten Stand sichern (nur der letzte)
if [ -d ~/auto ]; then rm -rf ~/auto_vorher; cp -a ~/auto ~/auto_vorher; fi
mkdir -p ~/auto
find ~/auto -mindepth 1 -maxdepth 1 ! -name venv ! -name zustand -exec rm -rf {} +
tar -xzf /tmp/auto_paket.tgz -C ~/auto && rm /tmp/auto_paket.tgz
cd ~/auto
# Python-Umgebung (mit System-Paketen für gpiozero/lgpio)
if [ ! -x venv/bin/python ]; then python3 -m venv --system-site-packages venv; fi
if ! cmp -s requirements.txt venv/.requirements; then
  venv/bin/pip install -q -r requirements.txt && cp requirements.txt venv/.requirements
fi
# Dienst (braucht sudo ohne Passwort; sonst nur Neustart des laufenden Dienstes)
if sudo -n true 2>/dev/null; then
sudo tee /etc/systemd/system/auto.service >/dev/null <<EOF
[Unit]
Description=Modellauto-Steuerung
After=network-online.target
Wants=network-online.target

[Service]
User=pi
SupplementaryGroups=gpio
WorkingDirectory=/home/pi/auto
AmbientCapabilities=CAP_NET_BIND_SERVICE
ExecStart=/home/pi/auto/venv/bin/gunicorn -w 1 -k gthread --threads 8 -b 0.0.0.0:$Port app:app
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
# WLAN-Waechter (Router-Netz oder Hotspot, Modus aus zustand/wlan.json; Standard router = schaltet nichts)
sudo tee /etc/systemd/system/wlan-auto.service >/dev/null <<EOF
[Unit]
Description=Modellauto WLAN (Router-Netz oder Hotspot)
After=NetworkManager.service
Wants=NetworkManager.service

[Service]
ExecStart=/usr/bin/python3 /home/pi/auto/wlan.py waechter
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
# Hotspot: alle Namen auf den Zero umleiten (Captive Portal), gilt nur im Hotspot (NetworkManager "shared")
echo address=/#/10.42.0.1 | sudo tee /etc/NetworkManager/dnsmasq-shared.d/auto-captive.conf >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable -q auto wlan-auto
sudo systemctl restart auto wlan-auto
else
  # Dienst läuft als pi: hart beenden, systemd startet ihn nach 2 s neu (Restart=on-failure)
  echo ohne sudo: Dienstdatei unveraendert
  kill -9 `$(systemctl show -p MainPID --value auto)
  sleep 3
fi
sleep 3
systemctl is-active auto
"@
ssh $Ziel ($befehl -replace "`r", "")
if ($LASTEXITCODE) { throw "Einrichten auf dem Pi fehlgeschlagen (ssh $Ziel journalctl -u auto -n 30)" }
Remove-Item $paket
$ip = (ssh -G $Ziel | Select-String "^hostname ").ToString().Split(" ")[1]
Write-Host "Fertig: http://${ip}:$Port"
