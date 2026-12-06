# Philips Remote

Lokale Flask-Fernbedienung für macOS Apple Silicon, Python 3.10+. Start:

```sh
cd ~/philips-remote
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Im Browser **http://127.0.0.1:5001** öffnen. TV einschalten, dasselbe LAN verwenden und in den TV-Einstellungen Netzwerk-Fernsteuerung/JointSPACE aktivieren. Suchen oder IPv4 eingeben, verbinden und bei Bedarf PIN anfordern und eingeben. Zugangsdaten werden pro IP unter `~/Library/Application Support/PhilipsRemote/credentials.json` mit Dateimodus 0600 gespeichert. Nach einem Neustart erneut die TV-IP verbinden; bestehende Zugangsdaten werden verwendet. Für eine stabile Adresse DHCP-Reservierung im Router einrichten.

Implementiert sind Philips JointSPACE 1, 5 und 6 auf HTTP 1925 sowie HTTPS 1926 mit Digest-Authentifizierung und Philips-PIN-Pairing. Betriebssystem und Modell kommen aus `/system`, verschlüsselte Modellfelder werden entschlüsselt. Android TV/Google TV wird anhand der vom TV gemeldeten OS-Familie erkannt; diese beiden Varianten lassen sich damit nicht zuverlässig unterscheiden. Reines Android Remote ohne JointSPACE und Titan-OS-Sonderprotokolle sind nicht implementiert; es erscheint eine Fehlermeldung. Keine Samsung-API.

Navigation, Lautstärke, Mute und Senderwechsel senden echte `/input/key`-Befehle. Senderwechsel wirkt im TV-Tuner; Firmware kann einzelne Tasten ablehnen oder ignorieren. Eine HTTP-Bestätigung belegt die Annahme durch die API, nicht die sichtbare Wirkung. Standby verwendet die echte Ein/Aus-Taste; Aufwecken klappt nur bei im Standby erreichbarer Netzwerk-API. Es wird kein Wake-on-LAN-Erfolg vorgetäuscht.

Netflix, YouTube und Prime Video werden nur aktiviert, wenn `/applications` einen passenden installierten App-Intent liefert; der Start erfolgt über `/activities/launch`. Abonnements, installierte Apps und die Freigabe durch die Firmware sind Voraussetzung. Bei nicht unterstützten Endpunkten bleiben App-Tasten deaktiviert.

Erkennung nutzt SSDP, den macOS-ARP-Cache und einen begrenzten Scan der privaten /24-Segmente aktiver Interfaces. Bei größeren/isolierten Netzen die IP manuell eingeben. macOS muss Terminal/Python den Zugriff auf das lokale Netzwerk erlauben (Systemeinstellungen → Datenschutz & Sicherheit → Lokales Netzwerk). Gast-WLAN/Client-Isolation und tiefer Standby können Verbindungen verhindern.

Die App bindet nur an Loopback, ohne Debugger, mit Host- und Request-Token-Prüfung. Selbstsignierte TV-Zertifikate werden akzeptiert; daher nur im eigenen vertrauenswürdigen LAN benutzen. Keine Cloud und keine externen Frontend-Ressourcen.

Protokollquellen: [Philips-Pairing](https://github.com/suborb/philips_android_tv), [JointSPACE-Client und API-Verhalten](https://github.com/danielperna84/ha-philipsjs), [Philips-App-Endpunkte](https://github.com/eslavnov/pylips).

Verifikation: Python-Syntax und lokale HTTP-Oberfläche prüfen; ohne angeschlossenen Philips-TV sind Pairing und Tastenwirkung nicht auf Hardware verifiziert.
