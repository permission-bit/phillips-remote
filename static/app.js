const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
const token = $('meta[name="remote-token"]').content;
const translations = {
  de: {
    brand:'DEIN WOHNZIMMER', welcome:'Mach’s dir gemütlich.', intro:'Dein Film. Dein Licht. Alles an einem Ort.',
    connect_intro:'Schalte deinen Philips ein und verbinde ihn mit demselben WLAN.', connect:'Verbinden', reconnect:'Erneut verbinden',
    refresh:'Status aktualisieren', pair_title:'Mit dem TV koppeln', request_pin:'PIN anfordern', pin_label:'PIN vom TV-Bildschirm', pair:'Koppeln',
    remote:'FERNBEDIENUNG', in_control:'Alles im Griff.', power:'Standby', source:'Quellen / HDMI', back:'↶ Zurück',
    up:'Nach oben', down:'Nach unten', left:'Nach links', right:'Nach rechts', rewind:'Zurückspulen', play:'Wiedergabe / Pause', forward:'Vorspulen',
    volume_label:'Lautstärke', volume_up:'Lauter', volume_down:'Leiser', mute:'Stumm', muted:'Stummgeschaltet', more_control:'Weitere Tasten',
    options:'Optionen', subtitle:'Untertitel', stop:'Stopp', channels:'Sender', prev_channel:'Vorheriger Sender', next_channel:'Nächster Sender',
    red:'Rot', green:'Grün', yellow:'Gelb', blue:'Blau', keys_hint:'HDMI wählst du im Quellenmenü mit Pfeilen und OK. Einzelne Tasten hängen von der geöffneten App ab.',
    keyboard_hint:'⌨ Pfeile navigieren · Enter bestätigt · Leertaste pausiert', light_title:'Die richtige Stimmung.', light_mode:'Ambilight-Modus',
    light_off:'Aus', follow:'Bild folgen', color:'Farbe', color_label:'Deine Farbe', presets:'Farbauswahl', amber:'Bernstein', coral:'Koralle',
    lavender:'Lavendel', ocean:'Ozean', mint:'Mint', warm_white:'Warmweiß', brightness:'Farbhelligkeit', apply_color:'Farbe anwenden',
    color_hint:'Farbe und Helligkeit werden erst beim Anwenden geändert.', light_unknown:'Lichtstatus nicht bestätigt', light_unavailable:'Lichtsteuerung nicht verfügbar',
    light_off_state:'Ambilight ist aus', light_follow_state:'Folgt deinem Bild', light_color_state:'Farbmodus aktiv',
    search_eyebrow:'FÜR DEN NÄCHSTEN FILM', search_title:'Was schauen wir danach?', search_intro:'Stöbere am Mac weiter, während dein Film auf dem TV läuft.',
    search_label:'Film, Serie oder Genre', search_placeholder:'Film, Serie oder Genre …', search_button:'Suchen ↗', comedy:'Komödien ↗',
    mac_tab:'↗ Netflix am Mac', search_hint:'Öffnet einen neuen Tab. Netflix-Anmeldung am Mac erforderlich.', apps_title:'Apps auf deinem TV',
    ready:'Bereit für deinen Filmabend.', footer:'Nur dein Philips. Lokal verbunden.', power_hint:'Standby kann die Netzwerkverbindung trennen.',
    connected:'Verbunden', disconnected:'Nicht verbunden', stale:'Verbindung unterbrochen', checking:'Verbinde deinen Philips …',
    connected_msg:'Dein Philips ist verbunden.', detected:'Bitte PIN am TV anfordern und koppeln.', standby:'Standby gesendet. Zum erneuten Verbinden den TV einschalten.',
    timeout:'Keine Antwort erhalten. Bitte Verbindung prüfen und bei Bedarf neu laden.', failed:'Anfrage fehlgeschlagen.',
    refreshing:'Status wird aktualisiert …', link_opened:'Die Netflix-Suche öffnet sich am Mac. Dein Film auf dem TV läuft weiter.',
    queue:'Befehle werden gesendet …', partial:'TV verbunden. Lichtstatus konnte nicht aktualisiert werden.'
  },
  en: {
    brand:'YOUR LIVING ROOM', welcome:'Make yourself comfortable.', intro:'Your film. Your light. All in one place.',
    connect_intro:'Turn on your Philips and connect it to the same Wi-Fi.', connect:'Connect', reconnect:'Reconnect',
    refresh:'Refresh status', pair_title:'Pair with the TV', request_pin:'Request PIN', pin_label:'PIN from the TV screen', pair:'Pair',
    remote:'REMOTE CONTROL', in_control:'Everything under control.', power:'Standby', source:'Sources / HDMI', back:'↶ Back',
    up:'Up', down:'Down', left:'Left', right:'Right', rewind:'Rewind', play:'Play / pause', forward:'Fast forward',
    volume_label:'Volume', volume_up:'Volume up', volume_down:'Volume down', mute:'Mute', muted:'Muted', more_control:'More controls',
    options:'Options', subtitle:'Subtitles', stop:'Stop', channels:'Channels', prev_channel:'Previous channel', next_channel:'Next channel',
    red:'Red', green:'Green', yellow:'Yellow', blue:'Blue', keys_hint:'Select HDMI in the source menu with arrows and OK. Some keys depend on the open app.',
    keyboard_hint:'⌨ Arrows navigate · Enter confirms · Space pauses', light_title:'Set the mood.', light_mode:'Ambilight mode',
    light_off:'Off', follow:'Follow picture', color:'Color', color_label:'Your color', presets:'Color presets', amber:'Amber', coral:'Coral',
    lavender:'Lavender', ocean:'Ocean', mint:'Mint', warm_white:'Warm white', brightness:'Color brightness', apply_color:'Apply color',
    color_hint:'Color and brightness change only when you apply them.', light_unknown:'Light status unconfirmed', light_unavailable:'Light controls unavailable',
    light_off_state:'Ambilight is off', light_follow_state:'Following your picture', light_color_state:'Color mode active',
    search_eyebrow:'FOR YOUR NEXT FILM', search_title:'What’s on next?', search_intro:'Browse on your Mac while your film keeps playing on the TV.',
    search_label:'Film, series or genre', search_placeholder:'Film, series or genre …', search_button:'Search ↗', comedy:'Comedy ↗',
    mac_tab:'↗ Netflix on your Mac', search_hint:'Opens a new tab. Netflix sign-in on your Mac required.', apps_title:'Apps on your TV',
    ready:'Ready for your movie night.', footer:'Only your Philips. Connected locally.', power_hint:'Standby may disconnect the TV from the network.',
    connected:'Connected', disconnected:'Disconnected', stale:'Connection interrupted', checking:'Connecting to your Philips …',
    connected_msg:'Your Philips is connected.', detected:'Request the PIN on your TV and pair.', standby:'Standby sent. Turn on the TV to reconnect.',
    timeout:'No response received. Please check the connection and reload if needed.', failed:'Request failed.',
    refreshing:'Refreshing status …', link_opened:'Netflix search opens on your Mac. Your film on the TV keeps playing.',
    queue:'Sending commands …', partial:'TV connected. Light status could not be refreshed.'
  }
};
let language = 'de';
try { language = localStorage.getItem('philips-language') === 'en' ? 'en' : 'de'; } catch {}
let ready = false, hadConnection = false, features = {}, apps = [], snapshot = null;
let commandQueue = Promise.resolve(), pending = 0, revision = 0, refreshing = false, connecting = false;
let lightPending = false, volumeEditing = false, lightUncertain = false;
let statusRead = null;
const t = key => translations[language][key];

for (const n of [1,2,3,4,5,6,7,8,9,0]) {
  const button = document.createElement('button');
  button.dataset.key = `Digit${n}`;
  button.textContent = n;
  $('#digits').append(button);
}

function message(value, error = false) {
  $('#message').textContent = value;
  $('#message').classList.toggle('error', error);
}

function controls() {
  // Navigation stays responsive while commands are serialized, including during polling.
  $$('[data-key]').forEach(button => button.disabled = !ready || connecting);
  const lightAvailable = ready && features.ambilight_menu && features.ambilight_mode;
  $$('[data-light]').forEach(button => {
    button.disabled = !lightAvailable || lightPending || connecting ||
      (button.dataset.light === 'color' && !features.ambilight_color);
  });
  $('#apply-color').disabled = !lightAvailable || !features.ambilight_color || lightPending || connecting;
  $('#volume-slider').disabled = !ready || connecting || !Number.isInteger(snapshot?.volume?.current);
  $$('[data-app]').forEach(button => button.disabled = !ready || connecting || !apps.includes(button.dataset.app));
  $('#connect-button').disabled = connecting || pending > 0;
  $('#refresh').disabled = connecting || refreshing || pending > 0;
}

function renderLight() {
  const state = lightUncertain ? 'unknown' : snapshot?.ambilight?.state || 'unknown';
  $('#light-preview').dataset.state = ready ? state : 'unknown';
  $('#light-preview').style.setProperty('--light', snapshot?.ambilight?.color || '#ff9933');
  $('#light-status').textContent = ready ? t({off:'light_off_state',follow:'light_follow_state',color:'light_color_state'}[state] || 'light_unknown') : '—';
  $$('[data-light]').forEach(button => button.setAttribute('aria-pressed', String(ready && button.dataset.light === state)));
  const warnings = snapshot?.warnings || [];
  $('#light-warning').hidden = !ready || (!warnings.length && features.ambilight_menu);
  $('#light-warning').textContent = warnings[0] || t('light_unavailable');
}

function renderStatus() {
  $('#status').textContent = ready ? t('connected') : t(hadConnection ? 'stale' : 'disconnected');
  $('#status').classList.toggle('online', ready);
  $('#status').classList.toggle('stale', !ready && hadConnection);
  $('#connection-note').textContent = ready ? t('connected_msg') : t('connect_intro');
  $('#connect-button').textContent = ready || hadConnection ? t('reconnect') : t('connect');
  if (snapshot?.connected) {
    const volume = snapshot.volume || {};
    $('#model').textContent = snapshot.model;
    $('#api').textContent = `${snapshot.ip} · ${snapshot.platform}`;
    if (!volumeEditing && pending === 0) {
      $('#volume-slider').min = volume.min ?? 0;
      $('#volume-slider').max = volume.max ?? 60;
      $('#volume-slider').value = volume.current ?? 0;
      $('#volume-preview').textContent = volume.current ?? '—';
    }
    $('#volume').textContent = volume.muted ? t('muted') : ` / ${volume.max ?? '—'}`;
    $('#mute-button').setAttribute('aria-pressed', String(volume.muted === true));
    apps = snapshot.apps || [];
    $('#apps-section').hidden = apps.length === 0;
  }
  renderLight();
  controls();
}

function renderLanguage() {
  document.documentElement.lang = language;
  $('#language').value = language;
  $$('[data-i18n]').forEach(element => element.textContent = t(element.dataset.i18n));
  $$('[data-i18n-aria]').forEach(element => element.setAttribute('aria-label', t(element.dataset.i18nAria)));
  $$('[data-i18n-placeholder]').forEach(element => element.placeholder = t(element.dataset.i18nPlaceholder));
  $('#comedy-link').href = `https://www.netflix.com/search?q=${encodeURIComponent(language === 'de' ? 'Komödie' : 'Comedy')}`;
  renderStatus();
}

async function api(path, body) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 25000);
  try {
    const headers = {'X-Remote-Language':language};
    const options = {headers, signal:controller.signal, cache:'no-store'};
    if (body !== undefined) {
      options.method = 'POST';
      headers['Content-Type'] = 'application/json';
      headers['X-Remote-Token'] = token;
      options.body = JSON.stringify(body);
    }
    const response = await fetch('/api/' + path, options);
    let data;
    try { data = await response.json(); } catch { throw new Error(t('failed')); }
    if (!response.ok) {
      const error = new Error(data.error || t('failed'));
      error.status = response.status;
      throw error;
    }
    return data;
  } catch (error) {
    if (error.name === 'AbortError') throw new Error(t('timeout'));
    throw error;
  } finally { clearTimeout(timer); }
}

async function refresh({background = false} = {}) {
  if (refreshing) {
    if (background) return;
    try { await statusRead; } catch {}
  }
  const started = revision;
  refreshing = true;
  controls();
  try {
    statusRead = api('status');
    const data = await statusRead;
    // A reply started before a click must not overwrite the result of that click.
    if (background && (revision !== started || pending)) return;
    snapshot = data;
    ready = data.connected === true;
    hadConnection ||= ready;
    features = data.features || {};
    if (ready && !data.warnings?.length) lightUncertain = false;
    renderStatus();
  } catch (error) {
    if (background && (revision !== started || pending)) return;
    if ([401,503,504].includes(error.status) || error instanceof TypeError) ready = false;
    renderStatus();
    if (!background) throw error;
    message(error.message, true);
  } finally { refreshing = false; controls(); }
}

function enqueue(task, {light = false} = {}) {
  pending++;
  revision++;
  if (light) lightPending = true;
  controls();
  commandQueue = commandQueue.then(async () => {
    try {
      if (!ready) return;
      const result = await task();
      if (result?.ambilight && snapshot) {
        snapshot.ambilight = result.ambilight;
        snapshot.warnings = [];
        lightUncertain = false;
      }
      if (result?.message) message(result.message);
    } catch (error) {
      if (light) lightUncertain = true;
      if ([401,503,504].includes(error.status) || error instanceof TypeError) ready = false;
      message(error.message, true);
    } finally {
      pending--;
      if (light) lightPending = false;
      renderStatus();
    }
  });
  return commandQueue;
}

async function connect() {
  if (connecting || pending) return;
  connecting = true;
  revision++;
  controls();
  message(t('checking'));
  try {
    const data = await api('connect', {});
    $('#pairing').hidden = !data.pairing;
    if (data.pairing) { ready = false; message(t('detected')); }
    else { await refresh(); message(t('connected_msg')); }
  } catch (error) { ready = false; message(error.message, true); }
  finally { connecting = false; renderStatus(); }
}

$('#connect').onsubmit = event => { event.preventDefault(); connect(); };
$('#refresh').onclick = async () => {
  try { await refresh(); message(snapshot?.warnings?.length ? t('partial') : t(ready ? 'connected_msg' : 'ready')); }
  catch (error) { message(error.message, true); }
};
$('#language').onchange = event => {
  language = event.target.value;
  try { localStorage.setItem('philips-language', language); } catch {}
  renderLanguage();
};

async function pairingTask(button, task) {
  button.disabled = true;
  try { await task(); } catch (error) { message(error.message, true); }
  finally { button.disabled = false; }
}
$('#pair-start').onclick = event => pairingTask(event.currentTarget, async () => {
  message((await api('pair/start', {})).message);
  $('#pin').focus();
});
$('#pin-form').onsubmit = event => {
  event.preventDefault();
  pairingTask($('#pin-form button'), async () => {
    const result = await api('pair/finish', {pin:$('#pin').value});
    $('#pin').value = '';
    $('#pairing').hidden = true;
    await refresh();
    message(result.message);
  });
};

$$('[data-key]').forEach(button => button.onclick = () => enqueue(async () => {
  const result = await api('key', {key:button.dataset.key});
  if (button.dataset.key === 'Standby') {
    ready = false;
    hadConnection = true;
    result.message = t('standby');
  } else if (['VolumeUp','VolumeDown','Mute'].includes(button.dataset.key)) {
    // Refresh once the last queued command has run.
    setTimeout(() => { if (!pending) refresh({background:true}); }, 0);
  }
  return result;
}));

const slider = $('#volume-slider');
slider.oninput = () => { volumeEditing = true; $('#volume-preview').textContent = slider.value; };
slider.onchange = () => {
  const value = Number(slider.value);
  volumeEditing = false;
  enqueue(async () => {
    const result = await api('volume', {current:value});
    if (snapshot?.volume) snapshot.volume.current = value;
    return result;
  });
};
slider.onblur = () => { volumeEditing = false; };

function draftColor() {
  const value = $('#light-color').value;
  $('#brightness-preview').textContent = $('#brightness').value + '%';
  $$('[data-color]').forEach(button => button.classList.toggle('selected', button.dataset.color === value));
}
$('#light-color').oninput = draftColor;
$('#brightness').oninput = draftColor;
$$('[data-color]').forEach(button => button.onclick = () => { $('#light-color').value = button.dataset.color; draftColor(); });
function applyLight(action) {
  const body = action === 'off' ? {action:'power',power:'Off'} : action === 'follow' ? {action:'follow'} :
    {action:'color',color:$('#light-color').value,brightness:Number($('#brightness').value)};
  enqueue(() => api('ambilight', body), {light:true});
}
$$('[data-light]').forEach(button => button.onclick = () => applyLight(button.dataset.light));
$('#color-form').onsubmit = event => { event.preventDefault(); if (!$('#apply-color').disabled) applyLight('color'); };
$$('[data-app]').forEach(button => button.onclick = () => enqueue(() => api('app', {name:button.dataset.app})));
$('#film-search').onsubmit = event => {
  const query = $('#film-query').value.trim();
  if (!query) { event.preventDefault(); $('#film-query').focus(); return; }
  $('#film-query').value = query;
  message(t('link_opened'));
};

document.addEventListener('keydown', event => {
  if (!ready || event.repeat || event.altKey || event.ctrlKey || event.metaKey || event.isComposing ||
      event.target.closest('input,select,textarea,button,summary,a,[contenteditable="true"]')) return;
  const key = {ArrowUp:'CursorUp',ArrowDown:'CursorDown',ArrowLeft:'CursorLeft',ArrowRight:'CursorRight',Enter:'Confirm',Escape:'Back',' ':'PlayPause'}[event.key];
  if (key) { event.preventDefault(); document.querySelector(`[data-key="${key}"]`)?.click(); }
});
renderLanguage();
draftColor();
refresh({background:true});
setInterval(() => {
  if (hadConnection && !pending && !connecting && !volumeEditing && !document.hidden) refresh({background:true});
}, 12000);
