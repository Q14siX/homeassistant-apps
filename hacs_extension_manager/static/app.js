(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => [...root.querySelectorAll(selector)];
  const csrf = one('meta[name="csrf-token"]').content;
  const collator = new Intl.Collator('de', { numeric: true, sensitivity: 'base' });
  const dateFormat = new Intl.DateTimeFormat('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' });
  const categories = {
    integration: 'Integration', plugin: 'Frontend', theme: 'Theme', template: 'Template',
    python_script: 'Python-Skript', appdaemon: 'AppDaemon', netdaemon: 'NetDaemon',
  };
  const labels = {
    name: 'Name', category: 'Kategorie', source: 'Quelle', version: 'Version',
    size: 'Größe', modified: 'Geändert',
  };
  const state = {
    items: [], sort: 'name', direction: 1, source: 'all', menu: null, pending: {},
    bridge: {}, safety: true, running: false, backup: '', marketPending: 0,
  };

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== null) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function icon(name) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('class', 'icon');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(ns, 'use');
    use.setAttribute('href', '#i-' + name);
    svg.append(use);
    return svg;
  }

  function bytes(value) {
    let n = Number(value) || 0;
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let index = 0;
    while (n >= 1024 && index < units.length - 1) { n /= 1024; index++; }
    return n.toLocaleString('de-DE', { maximumFractionDigits: 1 }) + ' ' + units[index];
  }

  function date(value, time = false) {
    const d = new Date(value);
    if (!value || !Number.isFinite(d.getTime())) return '–';
    return time ? d.toLocaleString('de-DE') : dateFormat.format(d);
  }

  const source = item => ({ hacs: 'HACS', marketplace: 'Marketplace' })[item.source] || 'Lokal';
  const type = item => categories[item.category] || item.category_label || 'Sonstige';
  const local = item => item.source !== 'marketplace' && item.source !== 'hacs';
  const needsRestart = item => item.pending_restart || state.pending[item.relative_path];
  const apiPath = (item, action) => 'api/extensions/' + encodeURIComponent(item.id) + '/' + action;

  async function api(path, method = 'GET', body = undefined, download = false) {
    const headers = method === 'POST' ? { 'X-CSRF-Token': csrf } : {};
    const response = await fetch(path, { method, headers, body, cache: 'no-store' });
    if (download && response.ok && response.headers.get('Content-Type')?.includes('application/zip')) {
      const header = response.headers.get('Content-Disposition') || '';
      const utf = header.match(/filename\*=UTF-8''([^;]+)/i);
      const ascii = header.match(/filename="?([^";]+)"?/i);
      const link = document.createElement('a');
      link.download = utf ? decodeURIComponent(utf[1]) : (ascii?.[1] || '');
      link.href = URL.createObjectURL(await response.blob());
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 60000);
      return;
    }
    const data = await response.json().catch(() => null);
    if (!response.ok || !data || data.ok === false || download) {
      throw new Error(data?.error || 'Keine gültige Antwort. Bitte laden Sie die Seite neu.');
    }
    return data;
  }

  function message(title, description = '', kind = 'ok', backup = '') {
    const box = $('result');
    one('strong', box).textContent = title;
    one('p', box).textContent = description;
    state.backup = backup.split('/').pop();
    $('backup').hidden = !state.backup;
    box.className = 'banner ' + kind;
    box.hidden = false;
    if (box.getBoundingClientRect().top < 0) box.scrollIntoView({ block: 'center' });
  }

  async function run(label, action) {
    if (state.running) return;
    closeMenu();
    state.running = true;
    const busy = $('busy');
    one('span', busy).textContent = label;
    busy.showModal();
    try {
      await action();
    } catch (error) {
      message('Vorgang fehlgeschlagen', error.message, 'error');
    } finally {
      busy.close();
      state.running = false;
    }
  }

  function ask(title, text, label, destructive = true) {
    const dialog = $('confirm');
    dialog.returnValue = '';
    $('confirmTitle').textContent = title;
    $('confirmText').textContent = text;
    $('confirmAction').textContent = label;
    $('confirmAction').className = destructive ? 'danger' : 'primary';
    return new Promise(resolve => {
      dialog.addEventListener('close', () => resolve(dialog.returnValue === 'yes'), { once: true });
      dialog.showModal();
    });
  }

  function closeMenu(focus = false) {
    if (!state.menu) return;
    const { button } = state.menu;
    button.setAttribute('aria-expanded', 'false');
    $('menu').hidden = true;
    state.menu = null;
    if (focus) button.focus({ preventScroll: true });
  }

  function openMenu(item, button) {
    const previous = state.menu?.button;
    closeMenu();
    if (button === previous) return;
    const menu = $('menu');
    state.menu = { item, button };
    button.setAttribute('aria-expanded', 'true');
    for (const option of all('[data-action]', menu)) {
      option.disabled = item.protected && ['both', 'delete'].includes(option.dataset.action);
    }
    menu.hidden = false;
    const rect = button.getBoundingClientRect();
    const height = menu.offsetHeight;
    const top = rect.bottom + 5 + height <= innerHeight - 8 ? rect.bottom + 5 : rect.top - height - 5;
    menu.style.top = Math.max(8, top) + 'px';
    menu.style.left = Math.max(8, Math.min(rect.right - menu.offsetWidth, innerWidth - menu.offsetWidth - 8)) + 'px';
    one('button', menu).focus({ preventScroll: true });
  }

  function showDetails(item) {
    $('detailTitle').textContent = item.name;
    const list = one('dl', $('details'));
    list.replaceChildren();
    for (const [label, value] of [
      ['Kategorie', type(item)], ['Quelle', source(item)], ['Version', item.version],
      ['Domain', item.domain], ['Repository', item.repository], ['Pfad', item.relative_path],
      ['Größe', bytes(item.size)], ['Geändert', date(item.modified, true)],
      ['Hinweis', item.protected ? 'Vor dem Löschen geschützt' : ''],
      ['Neustart', needsRestart(item) ? 'Erforderlich' : ''],
    ]) {
      if (value) list.append(element('dt', label), element('dd', value));
    }
    $('details').showModal();
  }

  function renderRow(item) {
    const row = element('tr', null);
    const name = element('td', null, 'name');
    const line = element('div', null, 'line');
    const kind = ['integration', 'plugin', 'theme'].includes(item.category) ? item.category : 'script';
    const picture = element('span', null, 'type-icon ' + kind);
    picture.append(icon(kind === 'script' ? 'code' : kind));
    const text = element('div', null);
    text.append(element('span', item.name, 'item-title'),
      element('span', item.domain || item.repository || item.relative_path, 'subtitle'),
      element('span', type(item) + ' · ' + source(item), 'subtitle mobileMeta'));
    if (needsRestart(item)) text.append(element('span', 'Neustart ausstehend', 'needs'));
    line.append(picture, text);
    name.append(line);
    const origin = element('td', null, 'source');
    const originText = element('span', null, 'origin' + (local(item) ? '' : ' remote'));
    originText.append(icon(local(item) ? 'local' : 'store'), source(item));
    origin.append(originText);
    const actions = element('td', null);
    const button = element('button', null, 'plain square');
    button.setAttribute('aria-label', 'Aktionen für ' + item.name);
    button.setAttribute('aria-controls', 'menu');
    button.setAttribute('aria-expanded', 'false');
    button.append(icon('more'));
    button.addEventListener('click', () => openMenu(item, button));
    actions.append(button);
    const modified = element('td', date(item.modified), 'modified');
    modified.title = date(item.modified, true);
    row.append(name, element('td', type(item), 'category'), origin, element('td', item.version || '–', 'version'),
      element('td', bytes(item.size), 'size'), modified, actions);
    return row;
  }

  function compare(a, b) {
    const key = state.sort;
    const field = item => {
      if (key === 'category') return type(item);
      if (key === 'source') return source(item);
      if (key === 'size') return Number(item.size) || 0;
      if (key === 'modified') return Date.parse(item.modified) || 0;
      return item[key] || '';
    };
    const x = field(a), y = field(b);
    const diff = typeof x === 'number' ? x - y : collator.compare(x, y);
    return diff * state.direction || collator.compare(a.name, b.name);
  }

  function render() {
    closeMenu();
    const terms = $('search').value.toLocaleLowerCase('de').trim().split(/\s+/);
    const category = $('categoryFilter').value;
    const filtered = state.items.filter(item => {
      if (category && item.category !== category) return false;
      if (state.source !== 'all' && local(item) !== (state.source === 'local')) return false;
      const corpus = [item.name, item.domain, item.relative_path, item.repository, item.version,
        type(item), source(item)].join(' ').toLocaleLowerCase('de');
      return terms.every(term => corpus.includes(term));
    }).sort(compare);
    for (const header of all('th[data-key]')) {
      const active = header.dataset.key === state.sort;
      if (active) header.setAttribute('aria-sort', state.direction === 1 ? 'ascending' : 'descending');
      else header.removeAttribute('aria-sort');
      one('svg', header).replaceWith(icon(active ? 'arrow' : 'sort'));
    }
    $('sortMobile').value = state.sort + ':' + state.direction;
    $('count').textContent = filtered.length === state.items.length ? String(filtered.length)
      : filtered.length + ' von ' + state.items.length;
    $('rows').replaceChildren(...filtered.map(renderRow));
    $('empty').hidden = filtered.length > 0;
    $('empty').textContent = state.items.length ? 'Keine Treffer für diese Auswahl.' : 'Noch keine Erweiterungen installiert.';
  }

  function setupTable() {
    for (const [key, label] of Object.entries(labels)) {
      const header = element('th', null, key);
      header.scope = 'col';
      header.dataset.key = key;
      const button = element('button', label);
      button.append(icon('sort'));
      button.addEventListener('click', () => {
        state.direction = key === state.sort ? -state.direction : 1;
        state.sort = key;
        render();
      });
      header.append(button);
      $('columns').append(header);
      for (const direction of [1, -1]) {
        $('sortMobile').add(new Option(label + (direction === 1 ? ' ↑' : ' ↓'), key + ':' + direction));
      }
    }
    const last = element('th', null);
    last.setAttribute('aria-label', 'Aktionen');
    $('columns').append(last);
    $('sortMobile').addEventListener('change', event => {
      const [key, direction] = event.target.value.split(':');
      state.sort = key;
      state.direction = Number(direction);
      render();
    });
    $('search').addEventListener('input', render);
    $('categoryFilter').addEventListener('change', render);
    for (const button of all('[data-source]')) {
      button.addEventListener('click', () => {
        state.source = button.dataset.source;
        for (const other of all('[data-source]')) other.setAttribute('aria-pressed', String(other === button));
        render();
      });
    }
  }

  function renderStatus(data) {
    state.pending = data.pending || {};
    state.bridge = data.bridge || {};
    state.marketPending = data.hacs?.pending_restart || 0;
    state.safety = data.safety_on_delete;
    const provider = data.hacs?.source === 'hacs' ? 'HACS' : 'Marketplace';
    const connected = data.hacs?.available;
    const status = $('connection');
    status.className = 'connection push ' + (connected ? 'online' : 'offline');
    one('span', status).textContent = connected ? provider + ' verbunden' : 'Nur lokale Dateien';
    status.title = one('span', status).textContent;
    $('sourceMessage').textContent = connected ? data.hacs.message + '. Lokale ZIPs werden nicht im Katalog registriert.'
      : 'Nur Dateien vor Ort sind sichtbar. Die Quelle kann nicht verifiziert werden. ' + (data.hacs?.message || '');
    one('[data-source="remote"]').textContent = provider;
    const bridgeMessages = {
      active: 'Verbunden · Version ' + state.bridge.version + '. Geeignete Integrationen sind nach der ZIP-Installation direkt einrichtbar.',
      inactive: 'Nach dem ersten Core-Neustart unter Einstellungen → Geräte & Dienste → Integration hinzufügen nach „HACS Manager Bridge“ suchen und die Einrichtung bestätigen. Falls bereits eingerichtet, prüfen Sie den Eintrag und die Protokolle.',
      absent: 'Optional ab Core 2026.12.2. Die Bridge erkennt neue Integrationen ohne weiteren Neustart. Einmalig sind ein Core-Neustart und die Einrichtung unter Geräte & Dienste nötig.',
      unknown: 'Die Bridge ist momentan nicht erreichbar. Bitte prüfen Sie Home Assistant und aktualisieren Sie die Liste.',
    };
    $('bridgeText').textContent = bridgeMessages[state.bridge.state] || bridgeMessages.unknown;
    $('installBridge').hidden = state.bridge.state !== 'absent';
    $('bridgeLink').textContent = ({
      active: 'Bridge verbunden', absent: 'Bridge einrichten', inactive: 'Bridge aktivieren',
    })[state.bridge.state] || 'Bridge prüfen';
    const queue = Object.values(state.pending);
    $('pending').hidden = !queue.length && !state.marketPending;
    one('span', $('pending')).textContent = 'Neustart von Home Assistant erforderlich';
    const list = one('ul', $('restart'));
    list.replaceChildren();
    for (const entry of queue) {
      const row = element('li', null);
      row.append(element('strong', entry.name), ' – ' + entry.message);
      list.append(row);
    }
    if (state.marketPending) list.append(element('li', provider + ' meldet ausstehende Änderungen.'));
    $('acknowledge').hidden = !queue.length || state.bridge.state === 'active';
  }

  async function load() {
    const data = await api('api/extensions');
    state.items = data.items;
    const select = $('categoryFilter');
    const previous = select.value;
    select.length = 1;
    const types = new Map(state.items.map(item => [item.category, type(item)]));
    for (const [key, label] of [...types].sort((a, b) => collator.compare(a[1], b[1]))) {
      select.add(new Option(label, key));
    }
    if (types.has(previous)) select.value = previous;
    renderStatus(data);
    render();
  }

  async function afterChange(title, result) {
    const warning = result.warning || '';
    const description = [result.message, warning].filter(Boolean).join(' ');
    const kind = result.restart_required || warning ? 'warn' : 'ok';
    try {
      await load();
      message(title, description, kind, result.safety_archive);
    } catch (error) {
      message(title, description + ' Aktualisieren der Liste fehlgeschlagen. ' + error.message, 'warn', result.safety_archive);
    }
  }

  function install(file) {
    if (!file) return;
    if (!/\.zip$/i.test(file.name)) {
      message('Ungültige Datei', 'Bitte wählen Sie eine ZIP-Datei aus.', 'error');
      return;
    }
    const limit = Number($('zipFile').dataset.limit);
    if (file.size > limit * 1024 * 1024) {
      message('Datei zu groß', 'Maximal ' + limit + ' MB pro ZIP-Datei.', 'error');
      return;
    }
    run('ZIP wird geprüft und installiert …', async () => {
      const form = new FormData();
      form.set('file', file);
      const result = await api('api/install', 'POST', form);
      const name = result.name + (result.version ? ' ' + result.version : '');
      await afterChange(name + (result.replaced ? ' wurde aktualisiert.' : ' wurde installiert.'), result);
    });
  }

  async function itemAction(item, action) {
    if (action === 'details') return showDetails(item);
    const save = () => api(apiPath(item, 'archive'), 'POST', undefined, true);
    if (action === 'save') {
      return run('Sicherung wird erstellt …', async () => {
        await save();
        message('ZIP-Download gestartet', item.name);
      });
    }
    if (item.protected || !['delete', 'both'].includes(action)) return;
    const both = action === 'both';
    const note = both ? 'Vor dem Löschen wird der ZIP-Download gestartet. ' : '';
    const safety = state.safety ? 'Eine interne Sicherheitskopie wird angelegt.' : 'Interne Sicherungen sind für Löschungen deaktiviert.';
    if (!await ask('„' + item.name + '“ löschen?', note + 'Die Erweiterung unter ' + item.relative_path +
      ' wird entfernt. ' + safety, both ? 'Sichern & löschen' : 'Löschen')) return;
    await run('Erweiterung wird entfernt …', async () => {
      if (both) await save();
      const result = await api(apiPath(item, 'delete'), 'POST');
      await afterChange(item.name + ' wurde entfernt.', result);
    });
  }

  let updateTimer;
  async function updates(force = false) {
    clearTimeout(updateTimer);
    let next = 300000;
    try {
      const data = await api(force ? 'api/update-status/check' : 'api/update-status', force ? 'POST' : 'GET');
      const status = data.message || 'Noch keine Versionsdaten verfügbar.';
      $('updateText').textContent = status + (data.checked_at ? ' Geprüft am ' + date(data.checked_at, true) + '.' : '');
      $('updateBanner').hidden = !data.update_available;
      one('span', $('updateBanner')).textContent = 'App-Update auf ' + data.latest_version + ' unter Einstellungen → Apps verfügbar.';
      if (data.checking || (data.enabled && data.available && !data.checked_at)) next = 5000;
      if (force) message('Prüfung der App-Version', status, data.error ? 'warn' : 'ok');
    } catch (error) {
      $('updateText').textContent = error.message;
      if (force) throw error;
    } finally {
      clearTimeout(updateTimer);
      updateTimer = setTimeout(() => updates(), next);
    }
  }

  const menu = $('menu');
  menu.addEventListener('click', event => {
    const action = event.target.closest('button')?.dataset.action;
    if (!action || !state.menu) return;
    const { item } = state.menu;
    closeMenu(true);
    itemAction(item, action);
  });
  document.addEventListener('pointerdown', event => {
    if (state.menu && !menu.contains(event.target) && !state.menu.button.contains(event.target)) closeMenu();
  });
  document.addEventListener('keydown', event => {
    if (!state.menu) return;
    if (event.key === 'Escape' || event.key === 'Tab') {
      closeMenu(true);
    } else if (['ArrowDown', 'ArrowUp'].includes(event.key)) {
      event.preventDefault();
      const buttons = all('button:enabled', menu);
      const pos = buttons.indexOf(document.activeElement) + (event.key === 'ArrowDown' ? 1 : -1);
      buttons[(buttons.length + pos) % buttons.length].focus();
    }
  });
  window.addEventListener('resize', () => closeMenu());
  window.addEventListener('scroll', () => closeMenu(), { passive: true });
  for (const b of all('[data-close]')) b.addEventListener('click', () => b.closest('dialog').close());
  $('busy').addEventListener('cancel', event => event.preventDefault());
  $('dismiss').addEventListener('click', () => { $('result').hidden = true; });
  $('backup').addEventListener('click', () => run('Sicherung wird geladen …', () =>
    api('api/backups/' + encodeURIComponent(state.backup), 'POST', undefined, true)));
  $('refresh').addEventListener('click', () => run('Liste wird aktualisiert …', load));
  $('upload').addEventListener('click', () => $('zipFile').click());
  $('zipFile').addEventListener('change', event => {
    const file = event.target.files[0];
    event.target.value = '';
    install(file);
  });
  const drop = $('drop');
  for (const name of ['dragenter', 'dragover', 'dragleave', 'drop']) {
    drop.addEventListener(name, event => {
      event.preventDefault();
      if (name === 'dragleave' && drop.contains(event.relatedTarget)) return;
      drop.classList.toggle('drag', name === 'dragenter' || name === 'dragover');
      if (name === 'drop') {
        if (event.dataTransfer.files.length === 1) install(event.dataTransfer.files[0]);
        else message('Bitte nur eine ZIP-Datei ablegen.', '', 'error');
      }
    });
  }
  for (const name of ['drop', 'dragover']) document.addEventListener(name, event => event.preventDefault());
  for (const id of ['manage', 'bridgeLink', 'updateDetails']) {
    $(id).addEventListener('click', () => $('admin').showModal());
  }
  $('installBridge').addEventListener('click', async () => {
    $('admin').close();
    if (!await ask('Bridge installieren?', 'Die App kopiert die mitgelieferte Integration nach custom_components/hacs_manager_bridge. Starten Sie Core anschließend neu und fügen Sie die Bridge unter Geräte & Dienste hinzu.', 'Installieren', false)) return;
    run('Bridge wird installiert …', async () => {
      const result = await api('api/bridge/install', 'POST');
      await afterChange('HACS Manager Bridge installiert.', result);
    });
  });
  $('check').addEventListener('click', () => {
    $('admin').close();
    run('App-Store wird geprüft …', () => updates(true));
  });
  $('repair').addEventListener('click', () => {
    $('admin').close();
    run('Dashboard-Ressourcen werden geprüft …', async () => {
      const result = await api('api/dashboard-resources/repair', 'POST');
      const errors = result.results.filter(r => r.status === 'error').map(r => r.name + ' – ' + r.message);
      message('Dashboard-Ressourcen', [
        result.checked + ' geprüft, ' + result.registered + ' ergänzt, ' + result.updated + ' aktualisiert.',
        ...errors,
      ].join(' '), errors.length ? 'warn' : 'ok');
    });
  });
  $('review').addEventListener('click', () => $('restart').showModal());
  $('acknowledge').addEventListener('click', async () => {
    $('restart').close();
    if (await ask('Externen Neustart bestätigen?', 'Nur die lokalen Hinweise werden entfernt. Home Assistant wird dadurch nicht neu gestartet.', 'Bestätigen', false)) {
      run('Hinweise werden aktualisiert …', async () => {
        await api('api/restart/acknowledge', 'POST');
        await load();
      });
    }
  });
  $('restartNow').addEventListener('click', () => {
    $('restart').close();
    run('Neustart wird angefordert …', async () => {
      const result = await api('api/restart', 'POST');
      $('pending').hidden = true;
      state.pending = {};
      state.items.forEach(item => { item.pending_restart = false; });
      render();
      message(result.message, 'Aktualisieren Sie die Liste, sobald Home Assistant wieder erreichbar ist.', 'info');
      $('connection').className = 'connection push';
      one('span', $('connection')).textContent = 'Neustart angefordert';
    });
  });

  setupTable();
  updates();
  run('Erweiterungen werden eingelesen …', async () => {
    try { await load(); }
    catch (error) {
      $('empty').textContent = 'Bitte aktualisieren Sie die Liste.';
      throw error;
    }
  });
})();
