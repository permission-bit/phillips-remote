# Philips Remote

## English

Local Flask remote control for macOS Apple Silicon, Python 3.10+. Start:

~~~sh
cd ~/philips-remote
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
~~~

Open **http://127.0.0.1:5001** in your browser. Turn on the TV, use the same LAN, and enable network remote control/JointSPACE in the TV settings. Search for the TV or enter its IPv4 address, connect, and request and enter a PIN if needed. Credentials are stored per IP at ~/Library/Application Support/PhilipsRemote/credentials.json with file mode 0600. After restarting, connect to the TV IP again; existing credentials are reused. For a stable address, configure a DHCP reservation in your router.

Philips JointSPACE 1, 5, and 6 are supported over HTTP 1925 and HTTPS 1926 with digest authentication and Philips PIN pairing. The operating system and model come from /system; encrypted model fields are decrypted. Android TV/Google TV is detected from the OS family reported by the TV; these variants cannot be distinguished reliably. Pure Android Remote without JointSPACE and Titan OS-specific protocols are not implemented and produce an error. No Samsung API is included.

Navigation, volume, mute, and channel changes send real /input/key commands. Channel changes affect the TV tuner; firmware may reject or ignore individual keys. An HTTP confirmation only proves that the API accepted the command, not that the visible action occurred. Standby uses the real power key; waking works only when the network API remains reachable in standby. No Wake-on-LAN success is simulated.

Netflix, YouTube, and Prime Video are enabled only when /applications reports a matching installed app intent; launching uses /activities/launch. Subscriptions, installed apps, and firmware permission are prerequisites. App buttons remain disabled for unsupported endpoints.

Discovery uses SSDP, the macOS ARP cache, and a bounded scan of private /24 segments on active interfaces. Enter the IP manually on larger or isolated networks. macOS must allow Terminal/Python access to the local network (System Settings → Privacy & Security → Local Network). Guest Wi-Fi/client isolation and deep standby can prevent connections.

The app binds only to loopback, without a debugger, with host and request-token checks. Self-signed TV certificates are accepted; use it only on your own trusted LAN. No cloud service or external frontend resources are used.

Protocol sources: [Philips pairing](https://github.com/suborb/philips_android_tv), [JointSPACE client and API behavior](https://github.com/danielperna84/ha-philipsjs), [Philips app endpoints](https://github.com/eslavnov/pylips).

Verification: Python syntax and the local HTTP interface should be checked; pairing and key behavior have not been verified on hardware without a connected Philips TV.

---

## Deutsch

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
