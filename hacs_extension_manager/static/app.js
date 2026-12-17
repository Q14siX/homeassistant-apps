(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => [...root.querySelectorAll(selector)];
  const csrf = one('meta[name="csrf-token"]').content;
  const lang = document.documentElement.lang;
  const locale = lang === 'en' ? 'en-GB' : 'de-DE';
  const messages = JSON.parse($('translations').textContent);
  const t = (text, params = {}) => (messages[text] || text).replace(
    /\{(\w+)\}/g, (_, key) => String(params[key])
  );

  function changeLanguage(value) {
    const url = new URL(location.href);
    url.searchParams.set('lang', value);
    location.replace(url);
  }
  const preference = 'hacs_extension_manager.language';
  if (!new URL(location.href).searchParams.has('lang')) {
    try {
      const saved = localStorage.getItem(preference);
      if (['de', 'en'].includes(saved) && saved !== lang) {
        changeLanguage(saved);
        return;
      }
    } catch { /* Storage can be disabled in embedded browsers. */ }
  }
  $('language').value = lang;
  $('language').addEventListener('change', event => {
    const chosen = event.target.value;
    try { localStorage.setItem(preference, chosen); } catch { /* Use the URL only. */ }
    if (chosen !== lang) changeLanguage(chosen);
  });

  const collator = new Intl.Collator(locale, { numeric: true, sensitivity: 'base' });
  const dateFormat = new Intl.DateTimeFormat(locale, { day: '2-digit', month: '2-digit', year: 'numeric' });
  const categories = {
    integration: 'Integration', plugin: 'Frontend', theme: 'Theme', template: 'Template',
    python_script: t('Python-Skript'), appdaemon: 'AppDaemon', netdaemon: 'NetDaemon',
  };
  const labels = {
    name: 'Name', category: t('Kategorie'), source: t('Quelle'), version: 'Version',
    size: t('Größe'), modified: t('Geändert'),
  };
  const state = {
    generation: 0, items: [], sort: 'name', direction: 1, source: 'all', menu: null, pending: {},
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
    return n.toLocaleString(locale, { maximumFractionDigits: 1 }) + ' ' + units[index];
  }

  function date(value, time = false) {
    const d = new Date(value);
    if (!value || !Number.isFinite(d.getTime())) return '–';
    return time ? d.toLocaleString(locale) : dateFormat.format(d);
  }

  const source = item => ({ hacs: 'HACS', marketplace: 'Marketplace' })[item.source] || t('Lokal');
  const type = item => categories[item.category] || item.category_label || t('Sonstige');
  const local = item => item.source !== 'marketplace' && item.source !== 'hacs';
  const needsRestart = item => item.pending_restart || state.pending[item.relative_path];
  const apiPath = (item, action) => 'api/extensions/' + encodeURIComponent(item.id) + '/' + action;

  async function api(path, method = 'GET', body = undefined, download = false) {
    const headers = method === 'POST' ? { 'X-CSRF-Token': csrf } : {};
    headers['Accept-Language'] = lang;
    let response;
    try {
      response = await fetch(path, { method, headers, body, cache: 'no-store' });
    } catch {
      throw new Error(t('Verbindung fehlgeschlagen. Prüfen Sie den Installationsstand, bevor Sie es erneut versuchen.'));
    }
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
      throw new Error(data?.error || t('Keine gültige Antwort. Bitte laden Sie die Seite neu.'));
    }
    return data;
  }

  function message(title, description = '', kind = 'ok', backup = '') {
    const box = $('result');
    one('strong', box).textContent = title;
    one('p', box).textContent = description;
    state.backup = backup.split('/').pop();
    $('backup').hidden = !state.backup;
    delete box.dataset.pendingPath;
    box.className = 'banner ' + kind;
    box.hidden = false;
    if (box.getBoundingClientRect().top < 0) box.scrollIntoView({ block: 'center' });
  }

  async function run(label, action) {
    if (state.running) return;
    closeMenu();
    state.generation++;
    state.running = true;
    const busy = $('busy');
    one('span', busy).textContent = label;
    busy.showModal();
    try {
      await action();
    } catch (error) {
      message(t('Vorgang fehlgeschlagen'), error.message, 'error');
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

  function repositoryLink(repo) {
    // Marketplace and HACS supply a GitHub full_name, never trust arbitrary URLs.
    if (!repo || !/^[a-z0-9][a-z0-9-]*\/(?!\.{1,2}$)[a-z0-9_.-]+$/i.test(repo)) return repo;
    const link = element('a', repo, 'repository');
    link.href = 'https://github.com/' + repo;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.title = t('{repo} auf GitHub in einem neuen Tab öffnen', { repo });
    link.setAttribute('aria-label', link.title);
    link.append(icon('external'));
    return link;
  }

  function showDetails(item) {
    closeMenu();
    $('details').dataset.itemId = item.id;
    fillDetails(item);
    $('details').showModal();
  }

  function fillDetails(item) {
    $('detailTitle').textContent = item.name;
    const list = one('dl', $('details'));
    list.replaceChildren();
    for (const [label, value] of [
      [t('Kategorie'), type(item)], [t('Quelle'), source(item)], ['Version', item.version],
      ['Domain', item.domain], ['Repository', repositoryLink(item.repository)], [t('Pfad'), item.relative_path],
      [t('Größe'), bytes(item.size)], [t('Geändert'), date(item.modified, true)],
      [t('Hinweis'), item.protected ? t('Vor dem Löschen geschützt') : ''],
      [t('Neustart'), needsRestart(item) ? t('Erforderlich') : ''],
    ]) {
      if (!value) continue;
      const detail = element('dd', null);
      detail.append(value);
      list.append(element('dt', label), detail);
    }
  }

  function renderRow(item) {
    const row = element('tr', null);
    const name = element('td', null, 'name');
    const line = element('div', null, 'line');
    const kind = ['integration', 'plugin', 'theme'].includes(item.category) ? item.category : 'script';
    const picture = element('span', null, 'type-icon ' + kind);
    if (kind === 'integration' && item.domain === 'hacs_manager_bridge') {
      const logo = element('img', null);
      logo.alt = '';
      logo.src = one('.top img').src;
      picture.append(logo);
    } else {
      picture.append(icon(kind === 'script' ? 'code' : kind));
    }
    const text = element('div', null);
    const title = element('button', item.name, 'item-title');
    title.setAttribute('aria-label', t('Details zu {name}', { name: item.name }));
    title.setAttribute('aria-haspopup', 'dialog');
    title.setAttribute('aria-controls', 'details');
    text.append(title,
      element('span', item.domain || item.repository || item.relative_path, 'subtitle'),
      element('span', type(item) + ' · ' + source(item), 'subtitle mobileMeta'));
    if (needsRestart(item)) text.append(element('span', t('Neustart ausstehend'), 'needs'));
    line.append(picture, text);
    name.append(line);
    const origin = element('td', null, 'source');
    const originText = element('span', null, 'origin' + (local(item) ? '' : ' remote'));
    originText.append(icon(local(item) ? 'local' : 'store'), source(item));
    origin.append(originText);
    const actions = element('td', null);
    const button = element('button', null, 'plain square');
    button.setAttribute('aria-label', t('Aktionen für {name}', { name: item.name }));
    button.setAttribute('aria-controls', 'menu');
    button.setAttribute('aria-expanded', 'false');
    button.append(icon('more'));
    button.addEventListener('click', () => openMenu(item, button));
    row.addEventListener('click', event => {
      if (button.contains(event.target)) return;
      const selection = window.getSelection();
      if (event.detail && selection && !selection.isCollapsed && row.contains(selection.anchorNode)) return;
      showDetails(item);
    });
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
    const terms = $('search').value.toLocaleLowerCase(locale).trim().split(/\s+/);
    const category = $('categoryFilter').value;
    const filtered = state.items.filter(item => {
      if (category && item.category !== category) return false;
      if (state.source !== 'all' && local(item) !== (state.source === 'local')) return false;
      const corpus = [item.name, item.domain, item.relative_path, item.repository, item.version,
        type(item), source(item)].join(' ').toLocaleLowerCase(locale);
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
      : t('{shown} von {total}', { shown: filtered.length, total: state.items.length });
    $('rows').replaceChildren(...filtered.map(renderRow));
    $('empty').hidden = filtered.length > 0;
    $('empty').textContent = state.items.length ? t('Keine Treffer für diese Auswahl.') : t('Noch keine Erweiterungen installiert.');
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
    last.setAttribute('aria-label', t('Aktionen'));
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
    one('span', status).textContent = connected ? t('{provider} verbunden', { provider }) : t('Nur lokale Dateien');
    status.title = one('span', status).textContent;
    $('sourceMessage').textContent = connected ? data.hacs.message + '. ' + t('Lokale ZIPs werden nicht im Katalog registriert.')
      : t('Nur Dateien vor Ort sind sichtbar. Die Quelle kann nicht verifiziert werden.') + ' ' + (data.hacs?.message || '');
    one('[data-source="remote"]').textContent = provider;
    const bridgeMessages = {
      active: t('Verbunden · Version {version}. Geeignete Integrationen sind nach der ZIP-Installation direkt einrichtbar.', { version: state.bridge.version }),
      inactive: t('Nach dem ersten Core-Neustart unter Einstellungen → Geräte & Dienste → Integration hinzufügen nach „HACS Manager Bridge“ suchen und die Einrichtung bestätigen. Falls bereits eingerichtet, prüfen Sie den Eintrag und die Protokolle.'),
      absent: t('Optional ab Core 2026.12.2. Die Bridge erkennt neue Integrationen ohne weiteren Neustart. Einmalig sind ein Core-Neustart und die Einrichtung unter Geräte & Dienste nötig.'),
      unknown: t('Die Bridge ist momentan nicht erreichbar. Bitte prüfen Sie Home Assistant und aktualisieren Sie die Liste.'),
    };
    $('bridgeText').textContent = bridgeMessages[state.bridge.state] || bridgeMessages.unknown;
    $('installBridge').hidden = state.bridge.state !== 'absent';
    $('bridgeLink').textContent = ({
      active: t('Bridge verbunden'), absent: t('Bridge einrichten'), inactive: t('Bridge aktivieren'),
    })[state.bridge.state] || t('Bridge prüfen');
    const queue = Object.values(state.pending);
    $('pending').hidden = !queue.length && !state.marketPending;
    one('span', $('pending')).textContent = t('Neustart von Home Assistant erforderlich');
    const list = one('ul', $('restart'));
    list.replaceChildren();
    for (const entry of queue) {
      const row = element('li', null);
      row.append(element('strong', entry.name), ' – ' + entry.message);
      list.append(row);
    }
    if (state.marketPending) list.append(element('li', t('{provider} meldet ausstehende Änderungen.', { provider })));
    if ($('pending').hidden && $('restart').open) $('restart').close();
    for (const node of all('[data-pending-path]')) {
      if (state.pending[node.dataset.pendingPath]) continue;
      if (node === $('result') && state.backup) {
        one('p', node).textContent = '';
        node.className = 'banner ok';
      } else {
        node.hidden = true;
      }
      delete node.dataset.pendingPath;
    }
    if ($('details').open) {
      const item = state.items.find(entry => entry.id === $('details').dataset.itemId);
      if (item) fillDetails(item);
      else $('details').close();
    }
  }

  async function load() {
    applyList(await api('api/extensions'));
  }

  function applyList(data) {
    state.generation++;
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

  async function afterChange(title, result, path = result.destination) {
    const warning = result.warning || '';
    const description = [result.message, warning].filter(Boolean).join(' ');
    const kind = result.restart_required || warning ? 'warn' : 'ok';
    try {
      await load();
      message(title, description, kind, result.safety_archive);
    } catch (error) {
      message(title, description + ' ' + t('Aktualisieren der Liste fehlgeschlagen.') + ' ' + error.message, 'warn', result.safety_archive);
    }
    if (result.restart_required && path) $('result').dataset.pendingPath = path;
  }

  function downloadBackup(path) {
    const filename = path.split('/').pop();
    return run(t('Sicherung wird geladen …'), () =>
      api('api/backups/' + encodeURIComponent(filename), 'POST', undefined, true));
  }

  async function uploadFile(file) {
    if (!/\.zip$/i.test(file.name)) throw new Error(t('Bitte wählen Sie eine ZIP-Datei aus.'));
    const limit = Number($('zipFile').dataset.limit);
    if (file.size > limit * 1024 * 1024) throw new Error(t('Maximal {limit} MB pro ZIP-Datei.', { limit }));
    const form = new FormData();
    form.set('file', file);
    const result = await api('api/install', 'POST', form);
    const name = result.name + (result.version ? ' ' + result.version : '');
    const title = result.replaced ? t('{name} wurde aktualisiert.', { name }) : t('{name} wurde installiert.', { name });
    return { title, result };
  }

  function addBatchResult(file, text, result) {
    const row = element('li', null, result ? 'success' : 'failure');
    row.append(icon(result ? 'check' : 'info'));
    const body = element('div', null);
    body.append(element('strong', file.name), element('p', text));
    if (result?.message) {
      const note = element('p', result.message);
      if (result.restart_required) note.dataset.pendingPath = result.destination;
      body.append(note);
    }
    if (result?.warning) body.append(element('p', result.warning));
    if (result?.safety_archive) {
      const save = element('button', t('Sicherheitskopie herunterladen'), 'link');
      save.addEventListener('click', () => downloadBackup(result.safety_archive));
      body.append(save);
    }
    row.append(body);
    one('ul', $('batch')).append(row);
  }

  function install(files) {
    if (!files.length || state.running) return;
    $('result').hidden = true;
    $('batch').hidden = true;
    one('ul', $('batch')).replaceChildren();
    run(t('ZIP wird geprüft und installiert …'), async () => {
      if (files.length === 1) {
        const { title, result } = await uploadFile(files[0]);
        await afterChange(title, result);
        return;
      }
      let errors = 0;
      // Preserve FileList order, including several releases of the same domain.
      for (const [index, file] of files.entries()) {
        one('span', $('busy')).textContent = t('Datei {current} von {total} · {name}', {
          current: index + 1, total: files.length, name: file.name,
        });
        try {
          const { title, result } = await uploadFile(file);
          addBatchResult(file, title, result);
        } catch (error) {
          errors++;
          addBatchResult(file, error.message || t('Datei konnte nicht installiert werden.'));
        }
      }
      $('batchTitle').textContent = t('{ok} erfolgreich, {errors} fehlgeschlagen', { ok: files.length - errors, errors });
      $('batch').hidden = false;
      try { await load(); }
      catch (error) { message(t('Aktualisieren der Liste fehlgeschlagen.'), error.message, 'warn'); }
    });
  }

  async function itemAction(item, action) {
    if (action === 'details') return showDetails(item);
    const save = () => api(apiPath(item, 'archive'), 'POST', undefined, true);
    if (action === 'save') {
      return run(t('Sicherung wird erstellt …'), async () => {
        await save();
        message(t('ZIP-Download gestartet'), item.name);
      });
    }
    if (item.protected || !['delete', 'both'].includes(action)) return;
    const both = action === 'both';
    const note = both ? t('Vor dem Löschen wird der ZIP-Download gestartet.') + ' ' : '';
    const safety = state.safety ? t('Eine interne Sicherheitskopie wird angelegt.') : t('Interne Sicherungen sind für Löschungen deaktiviert.');
    if (!await ask(t('„{name}“ löschen?', { name: item.name }),
      note + t('Die Erweiterung unter {path} wird entfernt.', { path: item.relative_path }) + ' ' + safety, both ? t('Sichern & löschen') : t('Löschen'))) return;
    await run(t('Erweiterung wird entfernt …'), async () => {
      if (both) await save();
      const result = await api(apiPath(item, 'delete'), 'POST');
      await afterChange(t('{name} wurde entfernt.', { name: item.name }), result, item.relative_path);
    });
  }

  let updateTimer;
  async function updates(force = false) {
    clearTimeout(updateTimer);
    let next = 300000;
    try {
      const data = await api(force ? 'api/update-status/check' : 'api/update-status', force ? 'POST' : 'GET');
      const status = data.message || t('Noch keine Versionsdaten verfügbar.');
      $('updateText').textContent = status + (data.checked_at ? ' ' + t('Geprüft am {time}.', { time: date(data.checked_at, true) }) : '');
      $('updateBanner').hidden = !data.update_available;
      one('span', $('updateBanner')).textContent = t('App-Update auf {version} unter Einstellungen → Apps verfügbar.', { version: data.latest_version });
      if (data.checking || (data.enabled && data.available && !data.checked_at)) next = 5000;
      if (force) message(t('Prüfung der App-Version'), status, data.error ? 'warn' : 'ok');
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
  $('backup').addEventListener('click', () => downloadBackup(state.backup));
  $('refresh').addEventListener('click', () => run(t('Liste wird aktualisiert …'), load));
  $('drop').addEventListener('click', () => $('zipFile').click());
  $('dismissBatch').addEventListener('click', () => { $('batch').hidden = true; });
  $('zipFile').addEventListener('change', event => {
    const files = [...event.target.files];
    event.target.value = '';
    install(files);
  });
  const drop = $('drop');
  for (const name of ['dragenter', 'dragover', 'dragleave', 'drop']) {
    drop.addEventListener(name, event => {
      event.preventDefault();
      if (name === 'dragleave' && drop.contains(event.relatedTarget)) return;
      drop.classList.toggle('drag', name === 'dragenter' || name === 'dragover');
      if (name === 'drop') {
        install([...event.dataTransfer.files]);
      }
    });
  }
  for (const name of ['drop', 'dragover']) document.addEventListener(name, event => event.preventDefault());
  for (const id of ['manage', 'bridgeLink', 'updateDetails']) {
    $(id).addEventListener('click', () => $('admin').showModal());
  }
  $('installBridge').addEventListener('click', async () => {
    $('admin').close();
    if (!await ask(t('Bridge installieren?'), t('Die App kopiert die mitgelieferte Integration nach custom_components/hacs_manager_bridge. Starten Sie Core anschließend neu und fügen Sie die Bridge unter Geräte & Dienste hinzu.'), t('Installieren'), false)) return;
    run(t('Bridge wird installiert …'), async () => {
      const result = await api('api/bridge/install', 'POST');
      await afterChange(t('HACS Manager Bridge installiert.'), result, 'custom_components/hacs_manager_bridge');
    });
  });
  $('check').addEventListener('click', () => {
    $('admin').close();
    run(t('App-Store wird geprüft …'), () => updates(true));
  });
  $('repair').addEventListener('click', () => {
    $('admin').close();
    run(t('Dashboard-Ressourcen werden geprüft …'), async () => {
      const result = await api('api/dashboard-resources/repair', 'POST');
      const errors = result.results.filter(r => r.status === 'error').map(r => r.name + ' – ' + r.message);
      message(t('Dashboard-Ressourcen'), [
        t('{checked} geprüft, {added} ergänzt, {updated} aktualisiert.', result),
        ...errors,
      ].join(' '), errors.length ? 'warn' : 'ok');
    });
  });
  $('review').addEventListener('click', () => $('restart').showModal());
  $('restartNow').addEventListener('click', () => {
    $('restart').close();
    run(t('Neustart wird angefordert …'), async () => {
      const result = await api('api/restart', 'POST');
      $('pending').hidden = true;
      state.pending = {};
      state.marketPending = 0;
      for (const node of all('#batch [data-pending-path]')) node.hidden = true;
      state.items.forEach(item => { item.pending_restart = false; });
      render();
      message(result.message, t('Aktualisieren Sie die Liste, sobald Home Assistant wieder erreichbar ist.'), 'info');
      $('connection').className = 'connection push';
      one('span', $('connection')).textContent = t('Neustart angefordert');
    });
  });

  // Only watch for a restart while a local or Marketplace change is pending.
  let checkingRestart = false;
  async function checkRestart() {
    if (checkingRestart || state.running || document.hidden || $('pending').hidden) return;
    checkingRestart = true;
    const generation = state.generation;
    try {
      const status = await api('api/restart/status' + (state.marketPending ? '?marketplace=1' : ''));
      if (state.running || generation !== state.generation) return;
      const changed = Object.keys(state.pending).some(path => !(path in status.pending))
        || (status.market_pending !== null && status.market_pending !== state.marketPending);
      if (changed) {
        const data = await api('api/extensions');
        if (!state.running && state.generation === generation) applyList(data);
      }
    } catch {
      // Temporary loss of the Supervisor, Core or Ingress is not proof of a restart.
    } finally {
      checkingRestart = false;
    }
  }
  window.setInterval(checkRestart, 15000);
  document.addEventListener('visibilitychange', checkRestart);
  window.addEventListener('focus', checkRestart);
  window.addEventListener('pageshow', checkRestart);

  setupTable();
  updates();
  run(t('Erweiterungen werden eingelesen …'), async () => {
    try { await load(); }
    catch (error) {
      $('empty').textContent = t('Bitte aktualisieren Sie die Liste.');
      throw error;
    }
  });
})();
