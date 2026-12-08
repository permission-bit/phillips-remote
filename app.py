"""Local Philips JointSPACE remote; no cloud service or shell commands from clients."""
import base64
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import threading
import time

import requests
from requests.auth import HTTPDigestAuth
from flask import Flask, has_request_context, jsonify, render_template, request
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 8192
TOKEN = secrets.token_urlsafe(32)
TARGET_HOST = '192.168.178.24'
STORE = Path.home() / 'Library/Application Support/PhilipsRemote/credentials.json'
SHARED = base64.b64decode('ZmVay1EQVFOaZhwQ4Kv81ypLAZNczV9sG4KkseXWn1NEk6cXmPKO/MCa9sryslvLCFMnNe4Z4CPXzToowvhHvA==')
KEYS = {'VolumeUp', 'VolumeDown', 'Mute', 'ChannelStepUp', 'ChannelStepDown',
        'CursorUp', 'CursorDown', 'CursorLeft', 'CursorRight', 'Confirm', 'Back', 'Home', 'Standby'}
KEYS.update({'Source', 'Options', 'Info', 'Subtitle', 'Teletext', 'WatchTV',
             'PlayPause', 'Stop', 'Rewind', 'FastForward',
             'RedColour', 'GreenColour', 'YellowColour', 'BlueColour'})
KEYS.update(f'Digit{i}' for i in range(10))
lock = threading.RLock()
current = None
pending = None


def tr(german, english):
    """Return API text in the language selected by the browser."""
    if has_request_context() and request.headers.get('X-Remote-Language', 'en').lower().startswith('de'):
        return german
    return english


class TVError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def host_ip(value):
    try:
        address = ipaddress.IPv4Address(value.strip())
    except (ValueError, AttributeError):
        raise TVError(tr('Bitte eine gültige lokale IPv4-Adresse eingeben.', 'Enter a valid local IPv4 address.'))
    if not address.is_private or address.is_loopback or address.is_link_local or address.is_multicast or address.is_unspecified:
        raise TVError(tr('Bitte die private LAN-IP des Fernsehers eingeben.', 'Enter the TV\'s private LAN IP address.'))
    return str(address)


def credentials():
    try:
        return json.loads(STORE.read_text())
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        raise TVError(tr('Lokale Zugangsdaten können nicht gelesen werden. Datei in ~/Library/Application Support/PhilipsRemote prüfen.', 'Local credentials could not be read. Check the file at ~/Library/Application Support/PhilipsRemote.'))


def save(tv):
    data = credentials()
    data[tv.host] = {'version': tv.version, 'secure': tv.secure, 'user': tv.user, 'password': tv.password}
    STORE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temp = STORE.with_suffix('.tmp')
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(data, stream)
    os.chmod(temp, 0o600)
    temp.replace(STORE)


class TV:
    def __init__(self, host, version=6, secure=True, user=None, password=None):
        self.host, self.version, self.secure = host, int(version), secure
        self.user, self.password = user, password
        self.system = {}
        self.apps = {}
        self.features = {}
        self.menu_nodes = {}
        self.light_layout = {}
        self.apps_note = tr('App-Liste noch nicht geladen.', 'App list not loaded yet.')

    def call(self, path, body=None, auth=True, timeout=4):
        scheme, port = ('https', 1926) if self.secure else ('http', 1925)
        session = requests.Session()
        session.trust_env = False
        try:
            with session:
                response = session.request('GET' if body is None else 'POST',
                    f'{scheme}://{self.host}:{port}/{self.version}/{path}', json=body,
                    auth=HTTPDigestAuth(self.user, self.password) if auth and self.user else None,
                    verify=False, timeout=(min(timeout, 2), timeout), allow_redirects=False)
            if response.status_code == 401:
                raise TVError(tr('Pairing erforderlich oder Zugangsdaten ungültig. Bitte neu koppeln.', 'Pairing is required or the credentials are invalid. Please pair again.'), 401)
            if response.status_code in (403, 404, 405, 501):
                raise TVError(tr(f'Diese Funktion ({path}) wird von diesem TV nicht freigegeben oder unterstützt.', f'This function ({path}) is not allowed or supported by this TV.'), 422)
            if not 200 <= response.status_code < 300:
                raise TVError(tr(f'Der Fernseher meldet HTTP {response.status_code} für {path}.', f'The TV returned HTTP {response.status_code} for {path}.'), 502)
            if not response.content.strip():
                return {}
            try:
                data = response.json()
            except ValueError:
                if response.text.strip().lower() in ('ok', 'ok.', '<html><head><title>ok</title></head><body>ok</body></html>'):
                    return {}
                raise TVError(tr('Der Fernseher hat eine unlesbare API-Antwort gesendet.', 'The TV returned an unreadable API response.'), 502)
            if isinstance(data, dict) and (data.get('error_id') not in (None, 'SUCCESS', 0) or data.get('error')):
                raise TVError(tr('Der Fernseher hat die Anfrage abgelehnt. PIN, Berechtigung und TV-Einstellungen prüfen.', 'The TV rejected the request. Check the PIN, permissions, and TV settings.'), 422)
            return data
        except requests.Timeout:
            raise TVError(tr('Zeitüberschreitung: TV einschalten und WLAN-Verbindung prüfen.', 'Request timed out. Turn on the TV and check the Wi-Fi connection.'), 504)
        except requests.RequestException:
            raise TVError(tr('TV nicht erreichbar. IP, gemeinsames WLAN und Netzwerk-Standby prüfen.', 'TV is unreachable. Check the IP, shared Wi-Fi, and network standby.'), 503)

    def info(self):
        s = self.system
        def field(name):
            value = s.get(name)
            if not value and s.get(name + '_encrypted'):
                try:
                    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
                    from cryptography.hazmat.primitives.padding import PKCS7
                    raw = base64.b64decode(s[name + '_encrypted'])
                    decoder = Cipher(algorithms.AES(SHARED[:16]), modes.CBC(raw[:16])).decryptor()
                    unpad = PKCS7(128).unpadder()
                    value = (unpad.update(decoder.update(raw[16:]) + decoder.finalize()) + unpad.finalize()).decode()
                except (ValueError, UnicodeError):
                    pass
            return value
        os_type = s.get('os_type') or s.get('featuring', {}).get('systemfeatures', {}).get('os_type', '')
        platform = 'Android TV / Google TV' if str(os_type).startswith('MSAF') or 'android' in str(os_type).lower() else (os_type or tr('Betriebssystem nicht gemeldet', 'Operating system not reported'))
        return {'ip': self.host, 'model': field('model') or field('name') or tr('Philips TV (Modell nicht gemeldet)', 'Philips TV (model not reported)'),
                'platform': platform, 'api': f'JointSPACE {self.version} · {"HTTPS" if self.secure else "HTTP"}',
                'apps': list(self.apps), 'apps_note': self.apps_note}

    def load_features(self):
        self.features = {}
        for name, path in {'ambilight_power': 'ambilight/power',
                           'ambilight_mode': 'ambilight/mode',
                           'ambilight_color': 'ambilight/cached'}.items():
            try:
                data = self.call(path)
                self.features[name] = isinstance(data, dict) and bool(data)
                if name == 'ambilight_color' and self.features[name]:
                    self.light_layout = data
            except TVError as exc:
                if exc.status != 422:
                    raise
                self.features[name] = False
        self.menu_nodes = {}
        try:
            def visit(value):
                if isinstance(value, dict):
                    if value.get('context') and isinstance(value.get('node_id'), int):
                        self.menu_nodes[value['context']] = value['node_id']
                    for child in value.values():
                        visit(child)
                elif isinstance(value, list):
                    for child in value:
                        visit(child)
            visit(self.call('menuitems/settings/structure'))
        except TVError as exc:
            if exc.status != 422:
                raise
        self.features['ambilight_menu'] = all(name in self.menu_nodes for name in (
            'ambilight_style', 'ambilight_off', 'ambilight_follow_video'))
        self.features['ambilight_color'] = bool(self.features.get('ambilight_color') and
                                                'ambilight_follow_app' in self.menu_nodes)

    def color_frame(self, rgb):
        # SAPHI accepts the legacy RGB shorthand but ignores it. Address every LED.
        return {layer: {side: {index: dict(rgb) for index in pixels}
                        for side, pixels in sides.items()}
                for layer, sides in self.light_layout.items()}

    @staticmethod
    def light_pixels(frame):
        return [pixel for layer in frame.values() if isinstance(layer, dict)
                for side in layer.values() if isinstance(side, dict)
                for pixel in side.values() if isinstance(pixel, dict)]

    def light_style(self, context):
        self.call('menuitems/settings/update', {'values': [{'value': {
            'Nodeid': self.menu_nodes['ambilight_style'],
            'data': {'activenode_id': self.menu_nodes[context]}}}]})

    def light_status(self):
        mode = self.call('ambilight/mode').get('current')
        active = None
        if self.features.get('ambilight_menu'):
            data = self.call('menuitems/settings/current', {'nodes': [
                {'nodeid': self.menu_nodes['ambilight_style']}]})
            for entry in data.get('values', []):
                value = entry.get('value', {})
                if value.get('Nodeid') == self.menu_nodes['ambilight_style']:
                    active = value.get('data', {}).get('activenode_id')
        # SAPHI can report power=Off while a manual/lounge override still emits light.
        if mode in ('manual', 'lounge') or (active is not None and active == self.menu_nodes.get('ambilight_follow_app')):
            state = 'color'
        elif mode == 'internal' and active == self.menu_nodes.get('ambilight_off') and active is not None:
            state = 'off'
        elif mode == 'internal' and active == self.menu_nodes.get('ambilight_follow_video') and active is not None:
            state = 'follow'
        else:
            state = 'unknown'
        result = {'state': state, 'mode': mode}
        if state == 'color':
            pixels = self.light_pixels(self.call('ambilight/cached'))
            if pixels and all(pixel == pixels[0] for pixel in pixels) and all(
                    type(pixels[0].get(k)) is int and 0 <= pixels[0][k] <= 255 for k in 'rgb'):
                result['rgb'] = {k: pixels[0][k] for k in 'rgb'}
                result['color'] = '#' + ''.join(f'{pixels[0][k]:02x}' for k in 'rgb')
        return result

    def load_apps(self):
        self.apps = {}
        try:
            data = self.call('applications')
            for item in data.get('applications', []):
                text = json.dumps(item).lower()
                for name, needles in {'Netflix': ['netflix'], 'YouTube': ['youtube'], 'Prime Video': ['amazonvideo', 'prime video', 'amazon.amazonvideo']}.items():
                    if any(term in text for term in needles) and isinstance(item.get('intent'), dict):
                        self.apps[name] = item['intent']
            self.apps_note = tr('Nur vom TV gemeldete Apps sind verfügbar.', 'Only apps reported by the TV are available.')
        except TVError as exc:
            if exc.status not in (422,):
                raise
            self.apps_note = str(exc)


def detect(host):
    saved = credentials().get(host, {})
    options = [(saved.get('version', 6), saved.get('secure', True)), (6, False), (6, True), (5, False), (1, False)]
    seen = set()
    for version, secure in options:
        if (version, secure) in seen:
            continue
        seen.add((version, secure))
        tv = TV(host, version, secure, saved.get('user'), saved.get('password'))
        try:
            data = tv.call('system', timeout=1.2)
            if not isinstance(data, dict) or not any(k in data for k in ('api_version', 'model', 'model_encrypted', 'name', 'name_encrypted', 'featuring')):
                continue
            tv.system = data
            features = data.get('featuring', {}).get('systemfeatures', {})
            if features.get('secured_transport') in (True, 'true'):
                tv.secure = True
            reported = data.get('api_version', {}).get('Major')
            if str(reported) in ('1', '5', '6'):
                tv.version = int(reported)
            return tv
        except TVError as exc:
            if exc.status == 401:
                return tv
    raise TVError(tr('Keine erreichbare Philips-JointSPACE-API gefunden (Ports 1925/1926). TV einschalten und Fernsteuerung im TV aktivieren. Android-/Google-TV-Modelle ohne JointSPACE benötigen ein anderes Protokoll und werden hier nicht gesteuert.', 'No reachable Philips JointSPACE API found (ports 1925/1926). Turn on the TV and enable remote control in the TV settings. Android/Google TV models without JointSPACE require a different protocol and cannot be controlled here.'), 503)


@app.before_request
def local_only():
    if request.host not in ('127.0.0.1:5001', 'localhost:5001'):
        raise TVError(tr('Zugriff nur über localhost:5001 möglich.', 'Access is only available through localhost:5001.'), 403)
    if request.method == 'POST' and not secrets.compare_digest(request.headers.get('X-Remote-Token', ''), TOKEN):
        raise TVError(tr('Seite bitte neu laden.', 'Please reload the page.'), 403)


@app.errorhandler(TVError)
def tv_error(exc):
    return jsonify(error=str(exc)), exc.status


@app.errorhandler(OSError)
def storage_error(exc):
    return jsonify(error=tr('Lokale Datei oder Netzwerkressource nicht zugänglich. Dateirechte prüfen.', 'A local file or network resource is inaccessible. Check file permissions.')), 500


@app.get('/')
def index():
    return render_template('index.html', token=TOKEN)


@app.post('/api/discover')
def search():
    return jsonify(devices=[detect(TARGET_HOST).info()])


@app.post('/api/connect')
def connect():
    global current, pending
    with lock:
        host = host_ip(request.json.get('ip', TARGET_HOST))
        if host != TARGET_HOST:
            raise TVError(tr('Diese Fernbedienung ist auf deinen Philips 55OLED754/12 beschränkt.', 'This remote is restricted to your Philips 55OLED754/12.'))
        tv = detect(host)
        pending = None
        current = tv
        try:
            tv.system = tv.call('system')
            tv.call('audio/volume')
            tv.load_apps()
            tv.load_features()
            save(tv)
        except TVError as exc:
            if exc.status == 401:
                return jsonify(pairing=True, **tv.info())
            if exc.status != 422:
                raise
        return jsonify(pairing=False, **tv.info())


@app.post('/api/pair/start')
def pair_start():
    global pending
    with lock:
        if not current:
            raise TVError(tr('Zuerst die IP verbinden.', 'Connect an IP address first.'))
        device = {'device_name': 'Mac Philips Remote', 'device_os': 'macOS', 'app_name': 'Philips Remote',
                  'app_id': 'local.philips.remote', 'type': 'native', 'id': secrets.token_hex(8)}
        data = current.call('pair/request', {'access': {'scope': ['read', 'write', 'control']}, 'device': device}, auth=False)
        if not data.get('auth_key') or 'timestamp' not in data:
            raise TVError(tr('TV hat keine gültige Pairing-Anfrage bestätigt.', 'The TV did not confirm a valid pairing request.'), 502)
        pending = {'device': device, 'data': data, 'expires': time.monotonic() + int(data.get('timeout', 60)), 'tv': current}
        return jsonify(message=tr('PIN auf dem TV ablesen und unten eingeben.', 'Read the PIN on the TV and enter it below.'))


@app.post('/api/pair/finish')
def pair_finish():
    global pending
    with lock:
        if not pending or time.monotonic() > pending['expires']:
            pending = None
            raise TVError(tr('Pairing abgelaufen. Bitte erneut starten.', 'Pairing expired. Please start again.'))
        pin = str(request.json.get('pin', '')).strip()
        if not re.fullmatch(r'\d{4,8}', pin):
            raise TVError(tr('Bitte die 4–8-stellige TV-PIN eingeben.', 'Enter the 4–8 digit TV PIN.'))
        tv, data, device = pending['tv'], pending['data'], pending['device']
        signature = base64.b64encode(hmac.new(SHARED, (str(data['timestamp']) + pin).encode(), hashlib.sha1).digest()).decode()
        tv.user, tv.password = device['id'], data['auth_key']
        tv.call('pair/grant', {'device': device, 'auth': {'auth_appId': '1', 'pin': pin,
                'auth_timestamp': data['timestamp'], 'auth_signature': signature}})
        tv.call('system')
        save(tv)
        pending = None
        tv.system = tv.call('system')
        tv.load_apps()
        tv.load_features()
        return jsonify(message=tr('Pairing erfolgreich. Zugangsdaten lokal gespeichert.', 'Pairing successful. Credentials saved locally.'), **tv.info())


@app.get('/api/status')
def status():
    with lock:
        if not current:
            return jsonify(connected=False, message=tr('Noch kein TV verbunden.', 'No TV connected yet.'))
        try:
            volume = current.call('audio/volume')
        except TVError as exc:
            if exc.status != 422:
                raise
            current.call('system')
            volume = {}
        warnings = []
        ambilight = {'state': 'unknown'}
        if current.features.get('ambilight_mode'):
            try:
                ambilight = current.light_status()
            except TVError as exc:
                warnings.append(str(exc))
        return jsonify(connected=True, volume=volume, power=None, warnings=warnings,
                       features=current.features, ambilight=ambilight, **current.info())


def connected_tv():
    if not current:
        raise TVError(tr('Zuerst mit dem TV verbinden.', 'Connect to the TV first.'))
    return current


@app.post('/api/volume')
def set_volume():
    with lock:
        tv = connected_tv()
        value = request.json.get('current')
        volume = tv.call('audio/volume')
        if type(value) is not int or not volume.get('min', 0) <= value <= volume.get('max', 0):
            raise TVError(tr('Lautstärke außerhalb des vom TV gemeldeten Bereichs.', 'Volume outside the range reported by the TV.'))
        tv.call('audio/volume', {'current': value})
        return jsonify(message=tr('Lautstärke an TV gesendet.', 'Volume sent to the TV.'))


@app.post('/api/ambilight')
def set_ambilight():
    with lock:
        tv = connected_tv()
        action = request.json.get('action')
        required = {'power': ['ambilight_menu', 'ambilight_mode'],
                    'follow': ['ambilight_menu', 'ambilight_mode'],
                    'color': ['ambilight_menu', 'ambilight_color', 'ambilight_mode']}
        if action not in required or not all(tv.features.get(f) for f in required[action]):
            raise TVError(tr('Diese Ambilight-Funktion ist nicht verfügbar.', 'This Ambilight function is unavailable.'), 422)
        if action == 'power':
            value = request.json.get('power')
            if value not in ('On', 'Off'):
                raise TVError(tr('Ungültiger Schaltzustand.', 'Invalid power state.'))
            action = 'off' if value == 'Off' else 'follow'
        if action == 'color':
            color = request.json.get('color', '')
            brightness = request.json.get('brightness', 100)
            if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color) or type(brightness) is not int or not 0 <= brightness <= 100:
                raise TVError(tr('Ungültige Farbe oder Helligkeit.', 'Invalid color or brightness.'))
            rgb = {k: round(int(color[i:i+2], 16) * brightness / 100) for k, i in zip('rgb', (1, 3, 5))}
            # Never send power=On after a custom color: SAPHI starts lounge effects.
            tv.light_style('ambilight_follow_app')
            tv.call('ambilight/mode', {'current': 'manual'})
            tv.call('ambilight/cached', tv.color_frame(rgb))
        else:
            # Exit the manual/lounge override before selecting the real menu setting.
            tv.call('ambilight/mode', {'current': 'internal'})
            tv.light_style('ambilight_off' if action == 'off' else 'ambilight_follow_video')
        expected = 'color' if action == 'color' else action
        for attempt in range(5):
            light = tv.light_status()
            verified = light['state'] == expected
            if verified and action == 'color':
                verified = light.get('rgb') == rgb
            if verified and action == 'off':
                pixels = tv.light_pixels(tv.call('ambilight/processed'))
                verified = bool(pixels) and all(all(pixel.get(k) == 0 for k in 'rgb') for pixel in pixels)
            if verified:
                return jsonify(message=tr('Ambilight-Einstellung vom TV bestätigt.', 'Ambilight setting confirmed by the TV.'), ambilight=light)
            if attempt < 4:
                time.sleep(.2)
        raise TVError(tr('Der TV bestätigt die Ambilight-Einstellung noch nicht. Bitte Status aktualisieren.', 'The TV has not confirmed the Ambilight setting yet. Please refresh status.'), 502)


@app.post('/api/key')
def key():
    with lock:
        if not current:
            raise TVError(tr('Zuerst mit einem TV verbinden.', 'Connect to a TV first.'))
        key = request.json.get('key')
        if key not in KEYS:
            raise TVError(tr('Unbekannte Taste.', 'Unknown key.'))
        current.call('input/key', {'key': key})
        return jsonify(message=tr('Taste an TV gesendet.', 'Key sent to the TV.'))


@app.post('/api/app')
def launch():
    with lock:
        if not current:
            raise TVError(tr('Zuerst mit einem TV verbinden.', 'Connect to a TV first.'))
        name = request.json.get('name')
        if name not in current.apps:
            raise TVError(tr('Diese App wird vom TV nicht als startbar gemeldet.', 'This app is not reported as launchable by the TV.'), 422)
        current.call('activities/launch', {'intent': current.apps[name]})
        return jsonify(message=tr(f'Start von {name} angefordert.', f'Launch requested for {name}.'))


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5001, debug=False, threaded=True)
