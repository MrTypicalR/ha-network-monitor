/*
 * Network Monitor card for Home Assistant.
 *
 * Comes with the Network Monitor integration, which loads it on every dashboard: no resource has to be added.
 * It asks the integration for its overview (the network_monitor.get_overview action) every 30 seconds while
 * the card is on screen.
 *
 *   type: custom:network-monitor-card
 *   title: Network          (optional; empty hides it)
 *   entry_id: ...           (optional) which FortiGate, when there are several
 *   max_items: 12           (optional) devices before "Show more"
 *   filter: online | all    (optional) which devices to start with
 *   show_switch: true       (optional) the ports of the FortiSwitches
 *   show_status: true       (optional) internet, speed, load and firmware at the top
 *
 * Everything you change here (known, your own names, following) is kept in Home Assistant. The card and the
 * integration never change anything on the FortiGate.
 */

const VERSION = '0.1.0';
const DOMAIN = 'network_monitor';
const POLL_SECONDS = 30;

const STRINGS = {
  en: {
    title: 'Network',
    internet: 'Internet',
    online: 'Online',
    offline: 'Offline',
    unknown: 'Unknown',
    speed: 'Now',
    fortigate: 'FortiGate',
    firmware: 'Firmware',
    up_to_date: 'Up to date',
    update: '{version} available',
    newer_branch: 'branch {version} also out',
    not_checked: 'Not checked',
    cpu_mem: 'CPU {cpu} · RAM {mem}',
    latency: '{ms} ms',
    loss: '{pct}% loss',
    down_since: 'down since {time}',
    last_outage: 'Last outage: {duration}, {when}',
    new_banner_one: '1 new device on your network',
    new_banner: '{n} new devices on your network',
    all_known: 'All known',
    search: 'Search name, IP, MAC or maker',
    f_online: 'Online',
    f_all: 'All',
    f_new: 'New',
    f_followed: 'Followed',
    none: 'No devices match.',
    no_devices: 'The FortiGate has not listed any devices yet.',
    more: 'Show more ({n})',
    new_badge: 'new',
    reserved: 'fixed IP',
    seen: 'seen {ago}',
    port: 'port {port}',
    known: 'Known',
    mark_new: 'Show as new',
    rename: 'Name',
    follow: 'Follow {name}',
    unfollow: 'Stop following {name}',
    followed_toast: 'Following {name}: it has its own online sensor now',
    unfollowed_toast: 'No longer following {name}',
    known_toast: '{name} is known now',
    all_known_toast_one: '1 device marked as known',
    all_known_toast: '{n} devices marked as known',
    named_toast: 'Name saved',
    failed: 'That did not work: {error}',
    d_mac: 'MAC address',
    d_ip: 'IP address',
    d_network: 'Network',
    d_maker: 'Maker',
    d_type: 'Type',
    d_os: 'Software',
    d_since: 'Online since',
    d_first: 'First seen',
    d_last: 'Last seen',
    d_switch: 'Switch port',
    d_private: 'Private Wi-Fi address: a phone or tablet that hides its real address.',
    dialog_title: 'Name for {name}',
    dialog_hint: 'Only kept in Home Assistant. Empty brings back the name the FortiGate knows.',
    save: 'Save',
    cancel: 'Cancel',
    clear: 'Clear',
    switches: 'Switch',
    connected: 'Connected',
    disconnected: 'Not connected',
    ports_up: '{up} of {total} ports in use',
    port_down: 'no link',
    port_uplink: 'link to the FortiGate',
    port_devices_none: 'No device known on this port.',
    updated: 'Updated {time}',
    refresh: 'Update now',
    not_found: 'Network Monitor was not found. Add the Network Monitor integration first.',
    loading: 'Reading the FortiGate…',
    cfg_title: 'Title',
    cfg_entry_id: 'FortiGate',
    cfg_max_items: 'Devices before "Show more"',
    cfg_filter: 'Start with',
    cfg_show_switch: 'Switch ports',
    cfg_show_status: 'Internet and FortiGate at the top',
  },
  nl: {
    title: 'Netwerk',
    internet: 'Internet',
    online: 'Online',
    offline: 'Offline',
    unknown: 'Onbekend',
    speed: 'Nu',
    fortigate: 'FortiGate',
    firmware: 'Firmware',
    up_to_date: 'Up-to-date',
    update: '{version} beschikbaar',
    newer_branch: 'ook tak {version} uit',
    not_checked: 'Niet gecontroleerd',
    cpu_mem: 'CPU {cpu} · RAM {mem}',
    latency: '{ms} ms',
    loss: '{pct}% verlies',
    down_since: 'weg sinds {time}',
    last_outage: 'Laatste storing: {duration}, {when}',
    new_banner_one: '1 nieuw apparaat op je netwerk',
    new_banner: '{n} nieuwe apparaten op je netwerk',
    all_known: 'Alles bekend',
    search: 'Zoek op naam, IP, MAC of merk',
    f_online: 'Online',
    f_all: 'Alles',
    f_new: 'Nieuw',
    f_followed: 'Gevolgd',
    none: 'Geen apparaten gevonden.',
    no_devices: 'De FortiGate heeft nog geen apparaten gemeld.',
    more: 'Meer tonen ({n})',
    new_badge: 'nieuw',
    reserved: 'vast IP',
    seen: 'gezien {ago}',
    port: 'poort {port}',
    known: 'Bekend',
    mark_new: 'Weer als nieuw',
    rename: 'Naam',
    follow: '{name} volgen',
    unfollow: '{name} niet meer volgen',
    followed_toast: 'Je volgt {name}: het heeft nu een eigen online-sensor',
    unfollowed_toast: 'Je volgt {name} niet meer',
    known_toast: '{name} is nu bekend',
    all_known_toast_one: '1 apparaat als bekend gemarkeerd',
    all_known_toast: '{n} apparaten als bekend gemarkeerd',
    named_toast: 'Naam bewaard',
    failed: 'Dat lukte niet: {error}',
    d_mac: 'MAC-adres',
    d_ip: 'IP-adres',
    d_network: 'Netwerk',
    d_maker: 'Merk',
    d_type: 'Soort',
    d_os: 'Software',
    d_since: 'Online sinds',
    d_first: 'Voor het eerst gezien',
    d_last: 'Laatst gezien',
    d_switch: 'Switchpoort',
    d_private: 'Privé-wifiadres: een telefoon of tablet die zijn echte adres verbergt.',
    dialog_title: 'Naam voor {name}',
    dialog_hint: 'Alleen bewaard in Home Assistant. Leeg zet de naam terug die de FortiGate kent.',
    save: 'Bewaren',
    cancel: 'Annuleren',
    clear: 'Wissen',
    switches: 'Switch',
    connected: 'Verbonden',
    disconnected: 'Niet verbonden',
    ports_up: '{up} van {total} poorten in gebruik',
    port_down: 'geen verbinding',
    port_uplink: 'verbinding met de FortiGate',
    port_devices_none: 'Geen apparaat bekend op deze poort.',
    updated: 'Bijgewerkt {time}',
    refresh: 'Nu bijwerken',
    not_found: 'Network Monitor is niet gevonden. Voeg eerst de integratie Network Monitor toe.',
    loading: 'De FortiGate wordt gelezen…',
    cfg_title: 'Titel',
    cfg_entry_id: 'FortiGate',
    cfg_max_items: 'Apparaten voor "Meer tonen"',
    cfg_filter: 'Begin met',
    cfg_show_switch: 'Switchpoorten',
    cfg_show_status: 'Internet en FortiGate bovenaan',
  },
};

function strings(lang) {
  const base = String(lang || 'en').toLowerCase().split('-')[0];
  return { ...STRINGS.en, ...(STRINGS[base] || {}) };
}

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}

function fill(text, values) {
  return String(text).replace(/\{(\w+)\}/g, (_, key) => (values[key] ?? ''));
}

const ICONS = {
  refresh: 'M17.65,6.35C16.2,4.9 14.21,4 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20C15.73,20 18.84,17.45 19.73,14H17.65C16.83,16.33 14.61,18 12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6C13.66,6 15.14,6.69 16.22,7.78L13,11H20V4L17.65,6.35Z',
  star: 'M12,17.27L18.18,21L16.54,13.97L22,9.24L14.81,8.62L12,2L9.19,8.62L2,9.24L7.45,13.97L5.82,21L12,17.27Z',
  starOff: 'M12,15.39L8.24,17.66L9.23,13.38L5.91,10.5L10.29,10.13L12,6.09L13.71,10.13L18.09,10.5L14.77,13.38L15.76,17.66M22,9.24L14.81,8.63L12,2L9.19,8.63L2,9.24L7.45,13.97L5.82,21L12,17.27L18.18,21L16.54,13.97L22,9.24Z',
  pencil: 'M20.71,7.04C21.1,6.65 21.1,6 20.71,5.63L18.37,3.29C18,2.9 17.35,2.9 16.96,3.29L15.12,5.12L18.87,8.87M3,17.25V21H6.75L17.81,9.93L14.06,6.18L3,17.25Z',
  web: 'M16.36,14C16.44,13.34 16.5,12.68 16.5,12C16.5,11.32 16.44,10.66 16.36,10H19.74C19.9,10.64 20,11.31 20,12C20,12.69 19.9,13.36 19.74,14M14.59,19.56C15.19,18.45 15.65,17.25 15.97,16H18.92C17.96,17.65 16.43,18.93 14.59,19.56M14.34,14H9.66C9.56,13.34 9.5,12.68 9.5,12C9.5,11.32 9.56,10.65 9.66,10H14.34C14.43,10.65 14.5,11.32 14.5,12C14.5,12.68 14.43,13.34 14.34,14M12,19.96C11.17,18.76 10.5,17.43 10.09,16H13.91C13.5,17.43 12.83,18.76 12,19.96M8,8H5.08C6.03,6.34 7.57,5.06 9.4,4.44C8.8,5.55 8.35,6.75 8,8M5.08,16H8C8.35,17.25 8.8,18.45 9.4,19.56C7.57,18.93 6.03,17.65 5.08,16M4.26,14C4.1,13.36 4,12.69 4,12C4,11.31 4.1,10.64 4.26,10H7.64C7.56,10.66 7.5,11.32 7.5,12C7.5,12.68 7.56,13.34 7.64,14M12,4.03C12.83,5.23 13.5,6.57 13.91,8H10.09C10.5,6.57 11.17,5.23 12,4.03M18.92,8H15.97C15.65,6.75 15.19,5.55 14.59,4.44C16.43,5.07 17.96,6.34 18.92,8M12,2C6.47,2 2,6.5 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2Z',
};

function icon(path, size = 20) {
  return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true"><path fill="currentColor" d="${path}"/></svg>`;
}

const CSS = `
  :host { display: block; }
  ha-card { overflow: hidden; }
  .wrap { padding: 12px 16px 12px; display: flex; flex-direction: column; gap: 12px; }
  .head { display: flex; align-items: center; gap: 8px; min-height: 32px; }
  .head h2 { margin: 0; font-size: 20px; font-weight: 500; flex: 1; }
  .head h2:empty { display: none; }
  .head .spacer { flex: 1; }
  .icon-btn { border: none; background: none; border-radius: 50%; width: 36px; height: 36px; padding: 0; cursor: pointer;
    display: grid; place-items: center; color: var(--secondary-text-color); flex: none; }
  .icon-btn:hover { background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); }
  .icon-btn:focus-visible, .chip:focus-visible, .row-main:focus-visible, .port:focus-visible, .btn:focus-visible {
    outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .icon-btn.on { color: var(--primary-color); }
  .icon-btn[disabled] { opacity: 0.4; cursor: default; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; }
  .tile { border-radius: 12px; padding: 8px 12px; background: color-mix(in srgb, var(--primary-text-color) 5%, transparent);
    display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .tile .label { font-size: 12px; color: var(--secondary-text-color); }
  .tile .value { font-size: 16px; font-weight: 500; display: flex; align-items: center; gap: 6px; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; }
  .tile .sub { font-size: 12px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tile.bad { background: color-mix(in srgb, var(--error-color, #db4437) 14%, transparent); }
  .tile.warn { background: color-mix(in srgb, var(--warning-color, #ffa600) 16%, transparent); }
  .tile a { color: inherit; }
  .dot { width: 10px; height: 10px; border-radius: 50%; flex: none; background: var(--disabled-text-color, #9e9e9e); }
  .dot.on { background: var(--success-color, #43a047); }
  .dot.off { background: var(--disabled-text-color, #9e9e9e); }
  .dot.bad { background: var(--error-color, #db4437); }
  .note { font-size: 13px; color: var(--secondary-text-color); }
  .banner { display: flex; align-items: center; gap: 8px; border-radius: 12px; padding: 8px 12px;
    background: color-mix(in srgb, var(--warning-color, #ffa600) 15%, transparent); font-size: 14px; }
  .banner span { flex: 1; }
  .btn { border: 1px solid var(--divider-color); background: var(--card-background-color, transparent); color: var(--primary-text-color);
    border-radius: 999px; padding: 4px 12px; min-height: 32px; font: inherit; font-size: 13px; cursor: pointer; flex: none; }
  .btn.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
  .btn[disabled] { opacity: 0.5; cursor: default; }
  .search { width: 100%; box-sizing: border-box; border: 1px solid var(--divider-color); border-radius: 10px; padding: 8px 12px;
    font: inherit; font-size: 14px; background: none; color: var(--primary-text-color); min-height: 40px; }
  .search:focus { outline: 2px solid var(--primary-color); outline-offset: -1px; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chip { border: 1px solid var(--divider-color); border-radius: 999px; padding: 4px 12px; min-height: 32px; font: inherit;
    font-size: 13px; background: none; color: var(--primary-text-color); cursor: pointer; }
  .chip[aria-pressed="true"] { background: color-mix(in srgb, var(--primary-color) 14%, transparent); border-color: var(--primary-color); }
  .chip .n { color: var(--secondary-text-color); margin-left: 4px; }
  .list { display: flex; flex-direction: column; }
  .row { border-top: 1px solid var(--divider-color); }
  .row:first-child { border-top: none; }
  .row-line { display: flex; align-items: center; gap: 8px; }
  .row-main { flex: 1; min-width: 0; display: flex; align-items: center; gap: 10px; padding: 8px 0; background: none; border: none;
    color: inherit; font: inherit; text-align: left; cursor: pointer; }
  .row-text { min-width: 0; flex: 1; }
  .name { font-size: 15px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: flex; gap: 6px; align-items: center; }
  .name span.t { overflow: hidden; text-overflow: ellipsis; }
  .badge { font-size: 11px; border-radius: 999px; padding: 1px 8px; flex: none; font-weight: 500;
    background: color-mix(in srgb, var(--warning-color, #ffa600) 22%, transparent); color: var(--primary-text-color); }
  .meta { font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .detail { padding: 0 0 10px 20px; display: flex; flex-direction: column; gap: 8px; }
  .detail dl { margin: 0; display: grid; grid-template-columns: max-content 1fr; column-gap: 12px; row-gap: 2px; font-size: 13px; }
  .detail dt { color: var(--secondary-text-color); }
  .detail dd { margin: 0; overflow-wrap: anywhere; }
  .detail .actions { display: flex; flex-wrap: wrap; gap: 6px; }
  .empty { font-size: 14px; color: var(--secondary-text-color); padding: 6px 0; }
  .more { align-self: flex-start; }
  .section-title { font-size: 14px; font-weight: 600; color: var(--secondary-text-color); text-transform: uppercase; letter-spacing: 0.04em; }
  .switch { display: flex; flex-direction: column; gap: 8px; }
  .switch-head { display: flex; align-items: center; gap: 8px; font-size: 14px; }
  .switch-head .what { font-weight: 500; }
  .switch-head .sub { color: var(--secondary-text-color); font-size: 13px; }
  .face { display: grid; grid-auto-flow: column; grid-template-rows: repeat(2, 30px); gap: 4px; overflow-x: auto; padding-bottom: 2px; }
  .port { width: 30px; height: 30px; border-radius: 6px; border: 1px solid var(--divider-color); font-size: 11px; font: inherit;
    font-size: 11px; display: grid; place-items: center; cursor: pointer; background: none; color: var(--secondary-text-color); padding: 0; }
  .port.up { background: color-mix(in srgb, var(--success-color, #43a047) 22%, transparent); color: var(--primary-text-color);
    border-color: color-mix(in srgb, var(--success-color, #43a047) 60%, transparent); }
  .port.uplink { background: color-mix(in srgb, var(--primary-color) 22%, transparent); border-color: var(--primary-color); color: var(--primary-text-color); }
  .port.picked { box-shadow: 0 0 0 2px var(--primary-text-color); }
  .port.gap { margin-left: 8px; }
  .port-info { font-size: 13px; border-radius: 10px; padding: 8px 12px; background: color-mix(in srgb, var(--primary-text-color) 5%, transparent); }
  .port-info b { font-weight: 500; }
  .foot { font-size: 11px; color: var(--secondary-text-color); text-align: right; }
  dialog { border: none; border-radius: 16px; padding: 20px; max-width: 360px; width: calc(100% - 48px);
    background: var(--card-background-color, #fff); color: var(--primary-text-color); box-shadow: var(--ha-card-box-shadow, 0 4px 24px rgba(0,0,0,.3)); }
  dialog::backdrop { background: rgba(0, 0, 0, 0.4); }
  dialog h3 { margin: 0 0 8px; font-size: 18px; font-weight: 500; }
  dialog p { margin: 0 0 12px; font-size: 13px; color: var(--secondary-text-color); }
  dialog .buttons { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; flex-wrap: wrap; }
`;

class NetworkMonitorCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._config = {};
    this._data = null;
    this._error = null;
    this._filter = 'online';
    this._network = null;
    this._query = '';
    this._open = null;
    this._port = null;
    this._shown = 0;
    this._pending = new Set();
    this._timer = null;
    this.shadowRoot.innerHTML = `<style>${CSS}</style>
      <ha-card><div class="wrap">
        <div class="head"></div><div class="status"></div><div class="banner-box"></div>
        <div class="devices"><input class="search" type="search" autocomplete="off"><div class="chips"></div><div class="list"></div></div>
        <div class="switches"></div><div class="foot"></div>
      </div></ha-card>
      <dialog><form method="dialog"><h3></h3><p></p><input class="search" name="name" maxlength="64">
        <div class="buttons"><button class="btn" value="clear" type="submit"></button><button class="btn" value="cancel" type="submit"></button>
        <button class="btn primary" value="save" type="submit"></button></div></form></dialog>`;
    const root = this.shadowRoot;
    this._el = {
      head: root.querySelector('.head'),
      status: root.querySelector('.status'),
      banner: root.querySelector('.banner-box'),
      devices: root.querySelector('.devices'),
      search: root.querySelector('.search'),
      chips: root.querySelector('.chips'),
      list: root.querySelector('.list'),
      switches: root.querySelector('.switches'),
      foot: root.querySelector('.foot'),
      dialog: root.querySelector('dialog'),
    };
    this._el.search.addEventListener('input', () => {
      this._query = this._el.search.value.trim().toLowerCase();
      this._shown = 0;
      this._renderDevices();
    });
    root.addEventListener('click', (event) => this._onClick(event));
    this._el.dialog.addEventListener('close', () => this._onDialogClose());
  }

  static getStubConfig() {
    return {};
  }

  static getConfigForm() {
    const lang = document.querySelector('home-assistant')?.hass?.locale?.language || document.documentElement.lang || navigator.language;
    const t = strings(lang);
    return {
      schema: [
        { name: 'title', default: t.title, selector: { text: {} } },
        { name: 'entry_id', selector: { config_entry: { integration: DOMAIN } } },
        {
          type: 'grid',
          name: '',
          schema: [
            { name: 'max_items', default: 12, selector: { number: { min: 3, max: 100, mode: 'box' } } },
            { name: 'filter', default: 'online', selector: { select: { mode: 'dropdown', options: [
              { value: 'online', label: t.f_online },
              { value: 'all', label: t.f_all },
            ] } } },
            { name: 'show_status', default: true, selector: { boolean: {} } },
            { name: 'show_switch', default: true, selector: { boolean: {} } },
          ],
        },
      ],
      computeLabel: (schema) => t[`cfg_${schema.name}`] || schema.name,
    };
  }

  setConfig(config) {
    this._config = { ...(config || {}) };
    this._filter = this._config.filter === 'all' ? 'all' : 'online';
    this._data = null;
    this._render();
    if (this._hass) this._load();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    this._t = strings(hass?.locale?.language || hass?.language);
    this._lang = hass?.locale?.language || hass?.language || 'en';
    if (first) {
      this._render();
      this._load();
    }
  }

  connectedCallback() {
    this._startTimer();
    if (this._hass && this._data) this._load();
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._timer = null;
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: 'auto' };
  }

  _startTimer() {
    clearInterval(this._timer);
    this._timer = setInterval(() => {
      if (document.visibilityState === 'visible') this._load();
    }, POLL_SECONDS * 1000);
  }

  async _load() {
    if (!this._hass || this._loading) return;
    this._loading = true;
    try {
      const data = this._config.entry_id ? { entry_id: this._config.entry_id } : {};
      const result = await this._hass.callWS({
        type: 'call_service', domain: DOMAIN, service: 'get_overview', service_data: data, return_response: true,
      });
      this._data = result?.response || null;
      this._error = null;
    } catch (err) {
      this._error = err?.message || String(err);
      if (!this._hass.services?.[DOMAIN]) this._error = 'not_found';
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _call(service, data, done) {
    const key = `${service}:${data.mac || ''}`;
    if (this._pending.has(key)) return;
    this._pending.add(key);
    this._render();
    try {
      const target = this._data?.entry_id ? { entry_id: this._data.entry_id } : {};
      await this._hass.callService(DOMAIN, service, { ...target, ...data });
      if (done) this._toast(done);
    } catch (err) {
      this._toast(fill(this._t.failed, { error: err?.message || err }));
    } finally {
      this._pending.delete(key);
      await this._load();
    }
  }

  _toast(message) {
    this.dispatchEvent(new CustomEvent('hass-notification', { bubbles: true, composed: true, detail: { message } }));
  }

  // ------------------------------------------------------------ formatting

  _time(iso) {
    if (!iso) return '';
    return new Date(iso).toLocaleTimeString(this._lang, { hour: '2-digit', minute: '2-digit' });
  }

  _when(iso) {
    if (!iso) return '';
    const date = new Date(iso);
    const days = Math.floor((Date.now() - date.getTime()) / 86400000);
    if (days < 1 && new Date().getDate() === date.getDate()) return this._time(iso);
    return date.toLocaleString(this._lang, { weekday: days < 7 ? 'short' : undefined, day: days >= 7 ? 'numeric' : undefined,
      month: days >= 7 ? 'short' : undefined, hour: '2-digit', minute: '2-digit' });
  }

  _ago(iso) {
    if (!iso) return '';
    const seconds = (new Date(iso).getTime() - Date.now()) / 1000;
    const rtf = new Intl.RelativeTimeFormat(this._lang, { numeric: 'auto' });
    const abs = Math.abs(seconds);
    if (abs < 3600) return rtf.format(Math.round(seconds / 60), 'minute');
    if (abs < 86400) return rtf.format(Math.round(seconds / 3600), 'hour');
    return rtf.format(Math.round(seconds / 86400), 'day');
  }

  _num(value, digits = 0) {
    if (value === null || value === undefined) return '–';
    return Number(value).toLocaleString(this._lang, { maximumFractionDigits: digits, minimumFractionDigits: digits });
  }

  _mbit(value) {
    if (value === null || value === undefined) return '–';
    return value >= 100 ? this._num(value, 0) : this._num(value, 1);
  }

  _duration(seconds) {
    const minutes = Math.max(1, Math.round((seconds || 0) / 60));
    if (minutes < 60) return `${minutes} min`;
    const hours = Math.floor(minutes / 60);
    const rest = minutes % 60;
    return rest ? `${hours} h ${rest} min` : `${hours} h`;
  }

  // ------------------------------------------------------------ rendering

  _render() {
    if (!this._t) return;
    const t = this._t;
    const title = this._config.title ?? t.title;
    this._el.head.innerHTML = `<h2>${esc(title)}</h2>${title ? '' : '<span class="spacer"></span>'}
      <button class="icon-btn" data-act="refresh" title="${esc(t.refresh)}" aria-label="${esc(t.refresh)}">${icon(ICONS.refresh)}</button>`;
    this._el.search.placeholder = t.search;
    this._el.search.setAttribute('aria-label', t.search);
    const data = this._data;
    if (!data || !data.ready) {
      const message = this._error === 'not_found' ? t.not_found : this._error ? fill(t.failed, { error: this._error }) : t.loading;
      this._el.status.innerHTML = `<div class="note">${esc(message)}</div>`;
      this._el.banner.innerHTML = '';
      this._el.devices.hidden = true;
      this._el.switches.innerHTML = '';
      this._el.foot.textContent = '';
      return;
    }
    this._el.devices.hidden = false;
    this._renderStatus();
    this._renderBanner();
    this._renderDevices();
    this._renderSwitches();
    this._el.foot.textContent = fill(t.updated, { time: this._time(data.updated) });
  }

  _renderStatus() {
    const t = this._t;
    const d = this._data;
    if (this._config.show_status === false) {
      this._el.status.innerHTML = '';
      return;
    }
    const net = d.internet || {};
    const up = net.up;
    const netSub = up === false
      ? fill(t.down_since, { time: this._time(net.down_since) })
      : [net.latency != null ? fill(t.latency, { ms: this._num(net.latency) }) : null,
        net.loss ? fill(t.loss, { pct: this._num(net.loss, 1) }) : null].filter(Boolean).join(' · ');
    const fw = d.firmware || {};
    let fwValue = fw.installed ? `FortiOS ${esc(fw.installed)}` : '–';
    let fwSub = t.not_checked;
    let fwClass = '';
    if (fw.checked) {
      if (fw.latest && fw.latest !== fw.installed) {
        fwSub = fw.release_notes
          ? `<a href="${esc(fw.release_notes)}" target="_blank" rel="noopener noreferrer">${esc(fill(t.update, { version: fw.latest }))}</a>`
          : esc(fill(t.update, { version: fw.latest }));
        fwClass = 'warn';
      } else {
        fwSub = esc(t.up_to_date);
        if (fw.newest && fw.newest !== fw.installed) fwSub += ` · ${esc(fill(t.newer_branch, { version: fw.newest }))}`;
      }
    } else {
      fwSub = esc(fwSub);
    }
    const pct = (value) => (value === null || value === undefined ? '–' : `${this._num(value)}%`);
    const tiles = [
      `<div class="tile ${up === false ? 'bad' : ''}"><span class="label">${esc(t.internet)}</span>
        <span class="value"><span class="dot ${up ? 'on' : up === false ? 'bad' : ''}"></span>${esc(up ? t.online : up === false ? t.offline : t.unknown)}</span>
        <span class="sub">${esc(netSub || ' ')}</span></div>`,
      `<div class="tile"><span class="label">${esc(t.speed)}</span>
        <span class="value">↓ ${this._mbit(d.download)} <span class="sub">Mbit/s</span></span>
        <span class="sub">↑ ${this._mbit(d.upload)} Mbit/s</span></div>`,
      `<div class="tile"><span class="label">${esc(d.model || t.fortigate)}</span>
        <span class="value">${esc(d.hostname || d.title || '')}</span>
        <span class="sub">${esc(fill(t.cpu_mem, { cpu: pct(d.cpu), mem: pct(d.memory) }))}</span></div>`,
      `<div class="tile ${fwClass}"><span class="label">${esc(t.firmware)}</span>
        <span class="value">${fwValue}</span><span class="sub">${fwSub}</span></div>`,
    ];
    let outage = '';
    const last = d.last_outage;
    if (last && Date.now() - new Date(last.end).getTime() < 7 * 86400000) {
      outage = `<div class="note">${esc(fill(t.last_outage, { duration: this._duration(last.seconds), when: this._when(last.start) }))}</div>`;
    }
    this._el.status.innerHTML = `<div class="tiles">${tiles.join('')}</div>${outage}`;
  }

  _renderBanner() {
    const t = this._t;
    const n = this._data.new || 0;
    if (!n) {
      this._el.banner.innerHTML = '';
      return;
    }
    const busy = this._pending.has('mark_all_known:');
    this._el.banner.innerHTML = `<div class="banner"><span>${esc(n === 1 ? t.new_banner_one : fill(t.new_banner, { n }))}</span>
      <button class="btn" data-act="all-known" ${busy ? 'disabled' : ''}>${esc(t.all_known)}</button></div>`;
  }

  _matches(row) {
    if (this._filter === 'online' && !row.online && !row.new) return false;
    if (this._filter === 'new' && !row.new) return false;
    if (this._filter === 'followed' && !row.followed) return false;
    if (this._network !== null && (row.network || '') !== this._network) return false;
    if (!this._query) return true;
    const hay = [row.name, row.hostname, row.ip, row.mac, row.vendor, row.family, row.type, row.network_label, row.own_name]
      .filter(Boolean).join(' ').toLowerCase();
    return hay.includes(this._query);
  }

  _renderDevices() {
    if (!this._data?.ready) return;
    const t = this._t;
    const rows = this._data.devices || [];
    const count = (filter) => rows.filter((row) => (filter === 'online' ? row.online || row.new : filter === 'new' ? row.new
      : filter === 'followed' ? row.followed : true)).length;
    const filters = ['online', 'all', ...(this._data.new ? ['new'] : []), ...(this._data.followed ? ['followed'] : [])];
    const chips = filters.map((filter) => `<button class="chip" data-act="filter" data-value="${filter}" aria-pressed="${this._filter === filter}">
      ${esc(t[`f_${filter}`])}<span class="n">${count(filter)}</span></button>`);
    const networks = (this._data.networks || []).filter((network) => network.total > 0);
    if (networks.length > 1) {
      for (const network of networks) {
        chips.push(`<button class="chip" data-act="network" data-value="${esc(network.name)}" aria-pressed="${this._network === network.name}">
          ${esc(network.label)}<span class="n">${network.online}</span></button>`);
      }
    }
    this._el.chips.innerHTML = chips.join('');
    if (!rows.length) {
      this._el.list.innerHTML = `<div class="empty">${esc(t.no_devices)}</div>`;
      return;
    }
    const matching = rows.filter((row) => this._matches(row));
    const max = Math.max(3, Number(this._config.max_items) || 12);
    const limit = this._shown || max;
    const html = matching.slice(0, limit).map((row) => this._rowHtml(row));
    if (!matching.length) html.push(`<div class="empty">${esc(t.none)}</div>`);
    if (matching.length > limit) {
      html.push(`<button class="btn more" data-act="more">${esc(fill(t.more, { n: matching.length - limit }))}</button>`);
    }
    this._el.list.innerHTML = html.join('');
  }

  _rowHtml(row) {
    const t = this._t;
    const what = [row.vendor, row.family || row.type].filter(Boolean).join(' ');
    const meta = [];
    if (what && what !== row.name) meta.push(what);
    if (row.network_label) meta.push(row.network_label);
    if (row.ip) meta.push(row.ip);
    if (row.port) meta.push(fill(t.port, { port: row.port.replace(/^port/, '') }));
    if (!row.online && row.last_seen) meta.push(fill(t.seen, { ago: this._ago(row.last_seen) }));
    const open = this._open === row.mac;
    const followKey = `${row.followed ? 'unfollow' : 'follow'}:${row.mac}`;
    const star = `<button class="icon-btn ${row.followed ? 'on' : ''}" data-act="${row.followed ? 'unfollow' : 'follow'}" data-mac="${esc(row.mac)}"
      ${this._pending.has(followKey) ? 'disabled' : ''} title="${esc(fill(row.followed ? t.unfollow : t.follow, { name: row.name }))}"
      aria-label="${esc(fill(row.followed ? t.unfollow : t.follow, { name: row.name }))}" aria-pressed="${row.followed}">
      ${icon(row.followed ? ICONS.star : ICONS.starOff)}</button>`;
    const known = row.new
      ? `<button class="btn" data-act="known" data-mac="${esc(row.mac)}" ${this._pending.has(`set_known:${row.mac}`) ? 'disabled' : ''}>${esc(t.known)}</button>`
      : '';
    let detail = '';
    if (open) {
      const items = [
        [t.d_mac, row.mac],
        [t.d_ip, row.ip ? `${row.ip}${row.reserved ? ` (${t.reserved})` : ''}` : null],
        [t.d_network, row.network_label],
        [t.d_maker, row.vendor],
        [t.d_type, [row.family, row.type].filter(Boolean).join(' · ')],
        [t.d_os, row.os],
        [t.d_switch, row.port ? `${row.port}${row.vlan ? ` · VLAN ${row.vlan}` : ''}` : null],
        [t.d_since, row.online && row.since ? this._when(row.since) : null],
        [t.d_last, !row.online && row.last_seen ? this._when(row.last_seen) : null],
        [t.d_first, row.first_seen ? this._when(row.first_seen) : null],
      ].filter(([, value]) => value);
      detail = `<div class="detail"><dl>${items.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>
        ${row.private ? `<div class="note">${esc(t.d_private)}</div>` : ''}
        <div class="actions"><button class="btn" data-act="rename" data-mac="${esc(row.mac)}">${icon(ICONS.pencil, 14)} ${esc(t.rename)}</button>
        ${row.new ? '' : `<button class="btn" data-act="unknown" data-mac="${esc(row.mac)}">${esc(t.mark_new)}</button>`}</div></div>`;
    }
    return `<div class="row"><div class="row-line">
      <button class="row-main" data-act="open" data-mac="${esc(row.mac)}" aria-expanded="${open}">
        <span class="dot ${row.online ? 'on' : 'off'}" title="${esc(row.online ? t.online : t.offline)}"></span>
        <span class="row-text"><span class="name"><span class="t">${esc(row.name)}</span>${row.new ? `<span class="badge">${esc(t.new_badge)}</span>` : ''}</span>
        <span class="meta">${esc(meta.join(' · '))}</span></span></button>${known}${star}</div>${detail}</div>`;
  }

  _renderSwitches() {
    const t = this._t;
    const switches = this._config.show_switch === false ? [] : this._data.switches || [];
    if (!switches.length) {
      this._el.switches.innerHTML = '';
      return;
    }
    const html = [`<div class="section-title">${esc(t.switches)}</div>`];
    for (const sw of switches) {
      const ports = sw.ports || [];
      const cells = ports.map((port, index) => {
        const number = Number((port.name.match(/(\d+)$/) || [])[1]);
        const column = Math.floor(index / 2) + 1;
        const row = (index % 2) + 1;
        const picked = this._port && this._port.sw === sw.id && this._port.name === port.name;
        const label = Number.isFinite(number) ? number : port.name;
        const cls = ['port', port.uplink ? 'uplink' : port.up ? 'up' : '', picked ? 'picked' : ''].join(' ');
        return `<button class="${cls}" style="grid-column:${column};grid-row:${row}" data-act="port" data-sw="${esc(sw.id)}"
          data-port="${esc(port.name)}" aria-pressed="${picked}" title="${esc(port.name)}">${esc(label)}</button>`;
      });
      let info = '';
      if (this._port && this._port.sw === sw.id) {
        const port = ports.find((item) => item.name === this._port.name);
        if (port) {
          const facts = [port.name];
          if (port.up && port.speed) facts.push(port.speed >= 1000 ? `${this._num(port.speed / 1000, port.speed % 1000 ? 1 : 0)} Gbit/s` : `${port.speed} Mbit/s`);
          if (!port.up) facts.push(t.port_down);
          if (port.uplink) facts.push(t.port_uplink);
          if (port.vlan) facts.push(`VLAN ${port.vlan}`);
          const devices = (port.devices || []).map((device) => `<span class="dot ${device.online ? 'on' : 'off'}" style="display:inline-block"></span> ${esc(device.name)}`);
          info = `<div class="port-info"><b>${esc(facts.join(' · '))}</b><br>${devices.length ? devices.join('<br>') : esc(t.port_devices_none)}</div>`;
        }
      }
      html.push(`<div class="switch"><div class="switch-head"><span class="dot ${sw.connected ? 'on' : 'bad'}"></span>
        <span class="what">${esc(sw.id)}</span><span class="sub">${esc(sw.connected ? t.connected : t.disconnected)} · ${esc(fill(t.ports_up, { up: sw.ports_up, total: ports.length }))}</span></div>
        <div class="face" role="group" aria-label="${esc(sw.id)}">${cells.join('')}</div>${info}</div>`);
    }
    this._el.switches.innerHTML = html.join('');
  }

  // ------------------------------------------------------------ actions

  _row(mac) {
    return (this._data?.devices || []).find((row) => row.mac === mac);
  }

  _onClick(event) {
    const target = event.target.closest('[data-act]');
    if (!target || target.disabled) return;
    const t = this._t;
    const act = target.dataset.act;
    const mac = target.dataset.mac;
    const row = mac ? this._row(mac) : null;
    switch (act) {
      case 'refresh':
        this._call('refresh', {});
        break;
      case 'filter':
        this._filter = this._filter === target.dataset.value && target.dataset.value !== 'online' ? 'online' : target.dataset.value;
        this._shown = 0;
        this._renderDevices();
        break;
      case 'network':
        this._network = this._network === target.dataset.value ? null : target.dataset.value;
        this._shown = 0;
        this._renderDevices();
        break;
      case 'more':
        this._shown = (this._shown || Math.max(3, Number(this._config.max_items) || 12)) * 2;
        this._renderDevices();
        break;
      case 'open':
        this._open = this._open === mac ? null : mac;
        this._renderDevices();
        break;
      case 'known':
        this._call('set_known', { mac, known: true }, fill(t.known_toast, { name: row?.name || mac }));
        break;
      case 'unknown':
        this._call('set_known', { mac, known: false });
        break;
      case 'all-known':
        this._callAllKnown();
        break;
      case 'follow':
        this._call('follow', { mac }, fill(t.followed_toast, { name: row?.name || mac }));
        break;
      case 'unfollow':
        this._call('unfollow', { mac }, fill(t.unfollowed_toast, { name: row?.name || mac }));
        break;
      case 'rename':
        this._openDialog(row);
        break;
      case 'port': {
        const same = this._port && this._port.sw === target.dataset.sw && this._port.name === target.dataset.port;
        this._port = same ? null : { sw: target.dataset.sw, name: target.dataset.port };
        this._renderSwitches();
        break;
      }
      default:
        break;
    }
  }

  async _callAllKnown() {
    const key = 'mark_all_known:';
    this._pending.add(key);
    this._renderBanner();
    try {
      const target = this._data?.entry_id ? { entry_id: this._data.entry_id } : {};
      const result = await this._hass.callWS({
        type: 'call_service', domain: DOMAIN, service: 'mark_all_known', service_data: target, return_response: true,
      });
      const marked = result?.response?.marked ?? 0;
      this._toast(marked === 1 ? this._t.all_known_toast_one : fill(this._t.all_known_toast, { n: marked }));
      if (this._filter === 'new') this._filter = 'online';
    } catch (err) {
      this._toast(fill(this._t.failed, { error: err?.message || err }));
    } finally {
      this._pending.delete(key);
      await this._load();
    }
  }

  _openDialog(row) {
    if (!row) return;
    const t = this._t;
    const dialog = this._el.dialog;
    this._dialogMac = row.mac;
    dialog.querySelector('h3').textContent = fill(t.dialog_title, { name: row.name });
    dialog.querySelector('p').textContent = t.dialog_hint;
    const input = dialog.querySelector('input');
    input.value = row.own_name || '';
    input.placeholder = row.hostname || row.mac;
    const [clear, cancel, save] = dialog.querySelectorAll('.buttons button');
    clear.textContent = t.clear;
    cancel.textContent = t.cancel;
    save.textContent = t.save;
    dialog.returnValue = '';
    dialog.showModal();
    input.focus();
  }

  _onDialogClose() {
    const dialog = this._el.dialog;
    const mac = this._dialogMac;
    this._dialogMac = null;
    if (!mac) return;
    const value = dialog.returnValue;
    if (value === 'save') {
      this._call('set_name', { mac, name: dialog.querySelector('input').value.trim() }, this._t.named_toast);
    } else if (value === 'clear') {
      this._call('set_name', { mac, name: '' }, this._t.named_toast);
    }
  }
}

if (!customElements.get('network-monitor-card')) {
  customElements.define('network-monitor-card', NetworkMonitorCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: 'network-monitor-card',
    name: 'Network Monitor',
    description: 'Internet, speed and firmware of your FortiGate, the devices on your network and the ports of your FortiSwitch.',
    preview: false,
  });
  console.info(`%c NETWORK-MONITOR-CARD %c ${VERSION} `, 'color:#fff;background:#0b6e4f;font-weight:700', 'color:#0b6e4f;background:#fff');
}
