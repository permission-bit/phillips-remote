const $ = s => document.querySelector(s);
const token = $('meta[name="remote-token"]').content;
let ready = false, busy = false;
let apps = [];
function message(text, error = false) { $('#message').textContent = text; $('#message').classList.toggle('error', error); }
function controls() {
  document.querySelectorAll('[data-key]').forEach(b => b.disabled = !ready || busy);
  document.querySelectorAll('[data-app]').forEach(b => b.disabled = !ready || busy || !apps.includes(b.dataset.app));
}
async function api(path, body) {
  const response = await fetch('/api/' + path, body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json', 'X-Remote-Token': token}, body: JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Anfrage fehlgeschlagen.');
  return data;
}
function online(value) { ready = value; $('#status').textContent = value ? '● Verbunden' : '● Nicht verbunden'; $('#status').classList.toggle('online', value); controls(); }
function info(data) {
  $('#model').textContent = data.model;
  $('#api').textContent = `${data.ip} · ${data.api} · ${data.platform}`;
  apps = data.apps || []; $('#apps-note').textContent = data.apps_note;
  controls();
}
async function run(button, task) {
  if (busy) return;
  busy = true; button.disabled = true; controls();
  try { await task(); } catch (e) { message(e.message, true); }
  finally { busy = false; button.disabled = false; controls(); }
}
async function refresh() {
  try {
    const d = await api('status'); online(d.connected);
    if (d.connected) { info(d); $('#volume').textContent = `Lautstärke ${d.volume.current ?? '—'} / ${d.volume.max ?? '—'}${d.volume.muted ? ' · Stumm' : ''}${d.power ? ' · ' + d.power : ''}`; }
  } catch (e) { online(false); throw e; }
}
$('#discover').onclick = e => run(e.currentTarget, async () => {
  message('Suche im lokalen Netzwerk … das kann etwa 20 Sekunden dauern.');
  const d = await api('discover', {}); $('#devices').replaceChildren();
  d.devices.forEach(tv => { const b = document.createElement('button'); b.textContent = `${tv.model} · ${tv.ip}`;
    b.onclick = () => { $('#ip').value = tv.ip; $('#connect').requestSubmit(); }; $('#devices').append(b); });
  message(d.devices.length ? `${d.devices.length} TV(s) gefunden. Gerät auswählen.` : 'Keinen TV gefunden. IP manuell eingeben; unter macOS den Zugriff auf das lokale Netzwerk für Terminal/Python erlauben.');
});
$('#connect').onsubmit = e => { e.preventDefault(); run($('#connect button'), async () => {
  online(false); $('#pairing').hidden = true; message('Prüfe TV und Steuerungs-API …');
  const d = await api('connect', {ip: $('#ip').value}); info(d); $('#pairing').hidden = !d.pairing;
  if (d.pairing) message('TV erkannt. Bitte PIN anfordern und koppeln.');
  else { await refresh(); message('Mit dem Fernseher verbunden.'); }
}); };
$('#pair-start').onclick = e => run(e.currentTarget, async () => { const d = await api('pair/start', {}); message(d.message); $('#pin').focus(); });
$('#pin-form').onsubmit = e => { e.preventDefault(); run($('#pin-form button'), async () => {
  const d = await api('pair/finish', {pin: $('#pin').value}); $('#pin').value = ''; info(d); $('#pairing').hidden = true;
  await refresh(); message(d.message);
}); };
$('#refresh').onclick = e => run(e.currentTarget, refresh);
document.querySelectorAll('[data-key]').forEach(b => b.onclick = () => run(b, async () => {
  const d = await api('key', {key: b.dataset.key}); message(b.dataset.key === 'Standby' ? 'Standby-Taste gesendet. Netzwerkverbindung kann im Standby abbrechen.' : d.message);
  if (['VolumeUp', 'VolumeDown', 'Mute'].includes(b.dataset.key)) await refresh();
}));
document.querySelectorAll('[data-app]').forEach(b => b.onclick = () => run(b, async () => message((await api('app', {name: b.dataset.app})).message)));
controls();
setInterval(() => { if (ready && !busy) run($('#refresh'), refresh); }, 15000);
