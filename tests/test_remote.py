import unittest
from unittest.mock import Mock, patch
import app as remote


class Saphi:
    """Model the OLED754 quirks: stale power, ignored shorthand and mode readback."""
    def __init__(self):
        self.active = 110
        self.mode = 'lounge'
        self.frame = {'layer1': {'left': {'0': {'r': 30, 'g': 18, 'b': 6}}, 'top': {}, 'right': {}, 'bottom': {}}}
        self.nodes = {'ambilight_style': 100, 'ambilight_off': 110,
                      'ambilight_follow_video': 120, 'ambilight_follow_app': 160}
        self.calls = []
        self.ignore_updates = False

    def call(self, path, body=None, **kwargs):
        self.calls.append((path, body))
        if path == 'audio/volume':
            return {'min': 0, 'max': 60, 'current': 10, 'muted': False}
        if path == 'ambilight/power':
            if body is not None:
                self.mode = 'lounge'
            return {'power': 'Off'}
        if path == 'ambilight/mode':
            if body and body['current'] == 'internal':
                self.mode = 'internal'
            return {'current': self.mode}
        if path == 'ambilight/cached':
            if body and 'layer1' in body:
                self.frame = body
            return self.frame
        if path == 'ambilight/processed':
            return self.frame if self.active != 110 or self.mode == 'lounge' else {
                'layer1': {'left': {'0': {'r': 0, 'g': 0, 'b': 0}}}}
        if path == 'menuitems/settings/structure':
            return {'node': {'data': {'nodes': [
                {'context': context, 'node_id': node} for context, node in self.nodes.items()]}}}
        if path == 'menuitems/settings/current':
            return {'values': [{'value': {'Nodeid': 100, 'data': {'activenode_id': self.active}}}]}
        if path == 'menuitems/settings/update':
            if not self.ignore_updates:
                self.active = body['values'][0]['value']['data']['activenode_id']
            return {}
        raise remote.TVError('Unsupported endpoint', 422)


class RemoteTests(unittest.TestCase):
    def setUp(self):
        self.client = remote.app.test_client()
        self.tv = remote.TV(remote.TARGET_HOST)
        self.saphi = Saphi()
        self.tv.call = Mock(side_effect=self.saphi.call)
        self.tv.load_features()
        self.saphi.calls.clear()
        self.tv.call.reset_mock()
        self.previous = remote.current
        remote.current = self.tv

    def tearDown(self):
        remote.current = self.previous

    def post(self, path, body, token=remote.TOKEN):
        return self.client.post('/api/' + path, json=body, base_url='http://localhost:5001',
                                headers={'X-Remote-Token': token})

    def test_target_restricted_without_losing_existing_connection(self):
        with patch.object(remote, 'detect') as detect:
            self.assertEqual(self.post('connect', {'ip': '192.168.178.25'}).status_code, 400)
            detect.assert_not_called()
            self.assertIs(remote.current, self.tv)

    def test_search_only_probes_existing_tv(self):
        with patch.object(remote, 'detect', return_value=self.tv) as detect:
            self.assertEqual(self.post('discover', {}).status_code, 200)
            detect.assert_called_once_with(remote.TARGET_HOST)

    def test_volume_uses_tv_range(self):
        for value in (61, -1, True, '10'):
            self.assertEqual(self.post('volume', {'current': value}).status_code, 400)
        self.assertTrue(all(body is None for path, body in self.saphi.calls))
        self.assertEqual(self.post('volume', {'current': 17}).status_code, 200)
        self.tv.call.assert_called_with('audio/volume', {'current': 17})

    def test_off_exits_lounge_even_when_power_already_reports_off(self):
        self.assertEqual(self.tv.light_status()['state'], 'color')
        result = self.post('ambilight', {'action': 'power', 'power': 'Off'})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json['ambilight']['state'], 'off')
        self.assertEqual(self.saphi.mode, 'internal')
        self.assertEqual(self.saphi.active, 110)
        self.assertNotIn(('ambilight/power', {'power': 'Off'}), self.saphi.calls)

    def test_color_addresses_every_led_without_restarting_lounge(self):
        result = self.post('ambilight', {'action': 'color', 'color': '#ff8000', 'brightness': 50})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json['ambilight']['color'], '#804000')
        self.assertEqual(self.saphi.active, 160)
        self.assertEqual(self.saphi.frame['layer1']['left']['0'], {'r': 128, 'g': 64, 'b': 0})
        self.assertFalse(any(path == 'ambilight/power' and body for path, body in self.saphi.calls))

    def test_follow_selects_real_picture_mode(self):
        result = self.post('ambilight', {'action': 'follow'})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json['ambilight']['state'], 'follow')
        self.assertEqual(self.saphi.active, 120)

    def test_accepted_but_ignored_write_is_not_reported_as_success(self):
        self.saphi.ignore_updates = True
        with patch.object(remote.time, 'sleep'):
            result = self.post('ambilight', {'action': 'follow'})
        self.assertEqual(result.status_code, 502)

    def test_unsupported_light_status_keeps_volume_and_navigation_available(self):
        original = self.saphi.call
        def fail_light(path, body=None, **kwargs):
            if path == 'ambilight/mode':
                raise remote.TVError('Light unavailable', 422)
            return original(path, body, **kwargs)
        self.tv.call.side_effect = fail_light
        result = self.client.get('/api/status', base_url='http://localhost:5001')
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json['connected'])
        self.assertEqual(result.json['volume']['current'], 10)
        self.assertEqual(result.json['ambilight']['state'], 'unknown')
        self.assertEqual(result.json['warnings'], ['Light unavailable'])

    def test_invalid_or_unavailable_light_does_not_write(self):
        for body in ({'action': 'color', 'color': '#zzzzzz'}, {'action': 'power', 'power': 'bad'},
                     {'action': 'color', 'color': '#ffffff', 'brightness': True}):
            self.assertEqual(self.post('ambilight', body).status_code, 400)
        self.tv.features = {}
        self.assertEqual(self.post('ambilight', {'action': 'follow'}).status_code, 422)
        self.tv.call.assert_not_called()

    def test_token_and_connection_required(self):
        self.assertEqual(self.post('volume', {'current': 10}, token='bad').status_code, 403)
        remote.current = None
        self.assertEqual(self.post('ambilight', {'action': 'follow'}).status_code, 400)
        self.tv.call.assert_not_called()

    def test_page_and_keys(self):
        result = self.client.get('/', base_url='http://localhost:5001')
        self.assertEqual(result.status_code, 200)
        self.assertIn(b'id="film-search"', result.data)
        self.tv.call.side_effect = None
        self.tv.call.return_value = {}
        self.assertEqual(self.post('key', {'key': 'Source'}).status_code, 200)
        self.tv.call.assert_called_once_with('input/key', {'key': 'Source'})


if __name__ == '__main__':
    unittest.main()
