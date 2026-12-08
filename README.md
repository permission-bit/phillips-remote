# Philips Remote

Lokale Flask-Fernbedienung für den vorhandenen **Philips 55OLED754/12** (SAPHI/Linux, JointSPACE 6, HTTP 1925) unter **192.168.178.24**. Keine Suche nach anderen Geräten.

## Start

Python 3.10+:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

**http://127.0.0.1:5001** öffnen und „Verbinden“ wählen. TV einschalten und dasselbe LAN verwenden. Nach Codeänderungen den laufenden Python-Prozess neu starten und die Browserseite neu laden. Die Oberfläche unterstützt Deutsch und Englisch und merkt sich die Sprache im Browser.

Bei geänderter TV-Adresse `TARGET_HOST` in `app.py` sowie die Geräteanzeige in `templates/index.html` anpassen. Eine DHCP-Reservierung im Router hält die Adresse stabil. macOS muss Terminal/Python lokalen Netzwerkzugriff erlauben. Gast-WLAN, Client-Isolation und tiefer Standby können die Verbindung verhindern.

## Bedienung

- Steuerkreuz, Home, Zurück, Quellen-/HDMI-Menü, Wiedergabe und Lautstärke 0–60.
- Weitere Tasten im aufklappbaren Bereich: Untertitel, Optionen, Info, Teletext, Senderwechsel, Ziffern und Farbtasten. Ihre Wirkung hängt vom aktiven TV-Menü bzw. der App ab.
- Pfeiltasten, Enter, Escape und Leertaste steuern Navigation und Wiedergabe, solange kein Eingabe-/Bedienelement fokussiert ist. Schnelle Klicks werden der Reihe nach gesendet. Statusabfragen sperren die Tasten nicht.
- Ambilight: **Aus**, **Bild folgen**, **Farbe**. Farbe über Farbauswahl und Helligkeit vorbereiten, dann anwenden. Die Lichtvorschau zeigt den zurückgelesenen Zustand; Entwürfe ändern den TV nicht.
- **Netflix-Suche am Mac:** Suchbegriff, Titel oder Genre eingeben. Ergebnisse öffnen sich in einem neuen Netflix-Tab am Mac; dort ist eine eigene Netflix-Anmeldung nötig. Die Suche sendet keine TV-Befehle und wechselt die laufende TV-App nicht. Es gibt keine Suche als Einblendung über dem TV-Film und keine eingebetteten Netflix-Ergebnisse.
- Standby sendet die echte TV-Taste; Aufwecken klappt nur, solange die Netzwerk-API erreichbar bleibt.

Dieser TV liefert keine startbaren App-Intents und keine Eingangs-/Senderlisten über die bisher geprüften Schnittstellen. App-Starttasten erscheinen nur bei tatsächlich gemeldeten startbaren Apps. HDMI über „Quellen / HDMI“, Pfeile und OK auswählen.

## Ambilight-Korrektur

Auf diesem SAPHI-Gerät kann `/ambilight/power` „Off“ melden, während ein manueller/Lounge-Effekt weiterläuft. Beim Ausschalten wird zuerst der Override mit `/ambilight/mode` (`internal`) beendet und anschließend der reale Menüeintrag `ambilight_off` gewählt. Menü-IDs werden anhand ihres `context` aus `/menuitems/settings/structure` ermittelt; sie sind nicht fest einprogrammiert.

Feste Farben benötigen den Menümodus `ambilight_follow_app` und eine vollständige LED-Struktur in `/ambilight/cached`. Die alte RGB-Kurzform wurde vom Gerät angenommen, aber ignoriert. Ein nachgeschicktes `power=On` konnte einen Lounge-Effekt aktivieren. Der Farbmodus wird jetzt anhand von Menü und tatsächlichen RGB-Rücklesewerten erkannt, da auch der Modus-Endpunkt weiter `internal` melden kann.

Schreibbefehle melden erst Erfolg, wenn das Menü bzw. die vollständigen Farbwerte passen. Beim Ausschalten werden zusätzlich die verarbeiteten LED-Werte auf null geprüft; kurze Übergangszeiten werden abgewartet. Fehlende Bestätigung ergibt eine Fehlermeldung. Ein Fehler im optionalen Lichtstatus legt die Fernbedienung nicht still.

## Prüfung

Am **8. Dezember 2026** auf genau diesem Philips geprüft: feste Farbe `#ff9933` bei 20 % (`51/31/10` je LED), Wechsel zur Bildfolge und Ausschalten über die endgültigen HTTP-Routen. Alle drei bestätigt; beim Ausschalten zusätzlich LED-Ausgabe null. Abschließend blieb Ambilight aus. Keine Netflix-/Wiedergabetasten wurden bei diesen Hardwaretests gesendet. Die Wirkung weiterer TV-Tasten hängt weiterhin von App/Firmware ab.

```sh
.venv/bin/python -m py_compile app.py
node --check static/app.js
.venv/bin/python -m unittest discover -s tests -v
```

Elf Python-Tests prüfen unter anderem SAPHI-Fehler, ignorierte Schreibbefehle, Gerätebeschränkung und Teilfehler. Optionale Browserprüfung mit separat installiertem Playwright (keine Laufzeitabhängigkeit):

```sh
npm install --prefix /tmp/philips-ui-check playwright
/tmp/philips-ui-check/node_modules/.bin/playwright install chromium
NODE_PATH=/tmp/philips-ui-check/node_modules node tests/ui_smoke.cjs
```

Bei vorhandenem Chromium lässt sich dessen ausführbarer Pfad über `PHILIPS_TEST_BROWSER` angeben. Der Browsertest simuliert TV und Netflix, prüft schnelle Klickfolgen, veraltete Statusantworten, Reglerbearbeitung, Sprache/Stummschaltung, Suchlinks, Wiederverbindung und Layouts mit 360/390/768/1280 Pixeln. Screenshots werden unter `/private/tmp/philips-ui-390.png` und `/private/tmp/philips-ui-1280.png` abgelegt.

## Lokaler Betrieb

Nur Loopback, kein Debugger, Host- und Request-Token-Prüfung. Keine Cloud-Steuerung und keine externen Frontend-Ressourcen; Netflix wird ausschließlich durch bewussten Klick im Browser geöffnet. Selbstsignierte TV-Zertifikate werden akzeptiert. Zugangsdaten liegen pro IP unter `~/Library/Application Support/PhilipsRemote/credentials.json`, Modus 0600. Vorhandenes PIN-Pairing für andere JointSPACE-Varianten bleibt im Code; diese Installation ist auf die oben genannte TV-Adresse beschränkt.

Protokollquellen: [JointSPACE-Modus](https://jointspace.sourceforge.net/projectdata/documentation/jasonApi/1/doc/API-Method-ambilight-mode-POST.html), [LED-Farbstruktur](https://jointspace.sourceforge.net/projectdata/documentation/jasonApi/1/doc/API-Method-ambilight-cached-POST.html), [Menüeinstellungen und Status-Eigenheiten](https://github.com/mp-consulting/homebridge-philips-ambilight-tv/blob/main/docs/philips-tv-api.md), [JointSPACE-Client](https://github.com/danielperna84/ha-philipsjs), [Philips-Pairing](https://github.com/suborb/philips_android_tv).

## English

Local remote for the existing Philips 55OLED754/12 at 192.168.178.24 only. Start with `python app.py`, open http://127.0.0.1:5001 and connect. Restart the process and reload the page after code changes. Choose EN in the header.

Controls include navigation, media keys, volume, extra keys and Ambilight off/picture-following/fixed color. Prepare color and brightness, then apply. Commands are serialized; background polling does not block navigation or overwrite newer changes. Optional lighting failures leave the main controls usable.

On this SAPHI TV, the old power endpoint and RGB shorthand are unreliable. Lighting now uses dynamically discovered menu nodes, exits manual/lounge control before switching off, and writes every LED for fixed colors. Success requires matching readback; switching off also checks for zero LED output. All three final light actions were verified on the device on December 8, 2026, leaving Ambilight off.

Netflix search opens results in a separate Mac browser tab, requiring Netflix sign-in on the Mac. It sends no TV commands and does not interrupt the TV app. It is not an overlay on the TV. App launching and source/channel lists are unavailable on this TV’s tested endpoints; choose HDMI through the source menu and directional pad.

Python and optional Playwright regression commands are above. Browser tests use simulated services and cover command ordering, stale polling, slider editing, language/mute, Mac-only search, reconnect and four screen widths. Loopback-only service, host/token checks, local credentials with mode 0600; no cloud control or external frontend assets.
