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
 *   show_switch: true       (optional) the drawing of the FortiGate and the FortiSwitches with their ports
 *   show_status: true       (optional) internet, speed, load and firmware at the top
 *
 * Everything you change here (known, your own names, following) is kept in Home Assistant. The card and the
 * integration never change anything on the FortiGate.
 */

const VERSION = '0.2.1';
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
    connected: 'Connected',
    disconnected: 'Not connected',
    ports_up: '{up} of {total} ports in use',
    back: 'back',
    port_title: 'Port {port}',
    port_free: 'Nothing connected',
    port_full: 'full duplex',
    port_half: 'half duplex',
    port_hint: 'Tap a port to see what is on it.',
    port_uplink: 'Cable to the FortiGate',
    port_link: 'Cable to the FortiSwitch',
    port_isl: 'Cable to another FortiSwitch',
    port_network: 'Network',
    port_traffic: 'Traffic now',
    port_errors: 'Errors',
    port_power: 'Power over Ethernet',
    port_devices_none: 'No device known on this port.',
    port_devices_one: '1 device on this port',
    port_devices: '{n} devices on this port',
    port_devices_many: '{n} devices on this port, so there is probably an access point or another switch behind it',
    port_shared: 'This port shares its connection with {slot}. The FortiGate does not say which of the two has the cable.',
    port_prev: 'Previous port',
    port_next: 'Next port',
    close: 'Close',
    updated: 'Updated {time}',
    refresh: 'Update now',
    not_found: 'Network Monitor was not found. Add the Network Monitor integration first.',
    loading: 'Reading the FortiGate…',
    cfg_title: 'Title',
    cfg_entry_id: 'FortiGate',
    cfg_max_items: 'Devices before "Show more"',
    cfg_filter: 'Start with',
    cfg_show_switch: 'Drawing with the ports',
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
    connected: 'Verbonden',
    disconnected: 'Niet verbonden',
    ports_up: '{up} van {total} poorten in gebruik',
    back: 'achterkant',
    port_title: 'Poort {port}',
    port_free: 'Niets aangesloten',
    port_full: 'full duplex',
    port_half: 'half duplex',
    port_hint: 'Tik op een poort om te zien wat erop zit.',
    port_uplink: 'Kabel naar de FortiGate',
    port_link: 'Kabel naar de FortiSwitch',
    port_isl: 'Kabel naar een andere FortiSwitch',
    port_network: 'Netwerk',
    port_traffic: 'Verkeer nu',
    port_errors: 'Fouten',
    port_power: 'Stroom via de kabel (PoE)',
    port_devices_none: 'Geen apparaat bekend op deze poort.',
    port_devices_one: '1 apparaat op deze poort',
    port_devices: '{n} apparaten op deze poort',
    port_devices_many: '{n} apparaten op deze poort, dus er zit waarschijnlijk een accesspoint of andere switch achter',
    port_shared: 'Deze poort deelt zijn aansluiting met {slot}. De FortiGate zegt niet in welke van de twee de kabel zit.',
    port_prev: 'Vorige poort',
    port_next: 'Volgende poort',
    close: 'Sluiten',
    updated: 'Bijgewerkt {time}',
    refresh: 'Nu bijwerken',
    not_found: 'Network Monitor is niet gevonden. Voeg eerst de integratie Network Monitor toe.',
    loading: 'De FortiGate wordt gelezen…',
    cfg_title: 'Titel',
    cfg_entry_id: 'FortiGate',
    cfg_max_items: 'Apparaten voor "Meer tonen"',
    cfg_filter: 'Begin met',
    cfg_show_switch: 'Tekening met de poorten',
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
  prev: 'M15.41,16.58L10.83,12L15.41,7.41L14,6L8,12L14,18L15.41,16.58Z',
  next: 'M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z',
  close: 'M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z',
  web: 'M16.36,14C16.44,13.34 16.5,12.68 16.5,12C16.5,11.32 16.44,10.66 16.36,10H19.74C19.9,10.64 20,11.31 20,12C20,12.69 19.9,13.36 19.74,14M14.59,19.56C15.19,18.45 15.65,17.25 15.97,16H18.92C17.96,17.65 16.43,18.93 14.59,19.56M14.34,14H9.66C9.56,13.34 9.5,12.68 9.5,12C9.5,11.32 9.56,10.65 9.66,10H14.34C14.43,10.65 14.5,11.32 14.5,12C14.5,12.68 14.43,13.34 14.34,14M12,19.96C11.17,18.76 10.5,17.43 10.09,16H13.91C13.5,17.43 12.83,18.76 12,19.96M8,8H5.08C6.03,6.34 7.57,5.06 9.4,4.44C8.8,5.55 8.35,6.75 8,8M5.08,16H8C8.35,17.25 8.8,18.45 9.4,19.56C7.57,18.93 6.03,17.65 5.08,16M4.26,14C4.1,13.36 4,12.69 4,12C4,11.31 4.1,10.64 4.26,10H7.64C7.56,10.66 7.5,11.32 7.5,12C7.5,12.68 7.56,13.34 7.64,14M12,4.03C12.83,5.23 13.5,6.57 13.91,8H10.09C10.5,6.57 11.17,5.23 12,4.03M18.92,8H15.97C15.65,6.75 15.19,5.55 14.59,4.44C16.43,5.07 17.96,6.34 18.92,8M12,2C6.47,2 2,6.5 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2Z',
};

function icon(path, size = 20) {
  return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true"><path fill="currentColor" d="${path}"/></svg>`;
}

// ------------------------------------------------------------ the drawings of the devices

/*
 * Our own line drawings, to scale (4 units = 1 mm), without anyone's logo or picture. A device is drawn on the side
 * where its ports are: the back of most small FortiGates, the front of the others and of every FortiSwitch. The
 * models below have their own layout; any other model gets a plain panel with all its ports.
 */
const JACK = 0.64; // The jacks are drawn 75 x 62 and scaled by this.
const COLUMN = 56;
const CAGE = 60;
const COPPER = [48, 24, 16, 8];
const FRAME = 'fill="url(#metal)" stroke="#4b4f53" stroke-width="1.5"';

const DEFS = `<defs>
  <linearGradient id="chassis" x1="0" y1="0" x2="0" y2="1"><stop offset="0" class="c1"/><stop offset="1" class="c2"/></linearGradient>
  <linearGradient id="metal" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3f5f6"/><stop offset=".5" stop-color="#d5d9dc"/><stop offset="1" stop-color="#a9afb4"/></linearGradient>
  <linearGradient id="hole" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b1d1f"/><stop offset="1" stop-color="#303337"/></linearGradient>
  <linearGradient id="plug" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9eef2"/><stop offset="1" stop-color="#aeb9c3"/></linearGradient>
  <linearGradient id="plug-link" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6db7f2"/><stop offset="1" stop-color="#2a7fc4"/></linearGradient>
  <filter id="lift" x="-5%" y="-10%" width="110%" height="140%"><feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="#000" flood-opacity=".28"/></filter>
</defs>`;

const box = (x, y, w, h, r, attrs) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" ${attrs}/>`;
const caption = (x, y, value, cls = '') => `<text x="${x}" y="${y}" class="${cls}">${esc(value)}</text>`;

/* A network jack, 75 x 62, with its latch up. With lights: speed on the left, link on the right. */
function jack(port, lights) {
  const pins = Array.from({ length: 8 }, (_, i) => `M${15 + i * 6.4} 51v11`).join('');
  const busy = port.up && ((port.download || 0) + (port.upload || 0)) > 0.005;
  const light = (x, cls) => box(x, 0, 21, 11, 2, `class="led ${cls}"`);
  return `<path d="${lights ? 'M0 13H20V3H55V13H75V62H0Z' : 'M0 13H15V6H24V0H51V6H60V13H75V62H0Z'}" fill="url(#hole)"/><path d="${pins}" class="pins"/>
    ${port.up ? `<g>${box(27, 5, 21, 14, 2, 'fill="#8d99a4"')}${box(9, 15, 57, 44, 6, `fill="url(#${port.uplink ? 'plug-link' : 'plug'})" stroke="#0004"`)}
      ${box(20, 22, 35, 30, 9, 'fill="#0000001f"')}<circle cx="37.5" cy="37" r="10.5" class="cord${port.uplink ? ' link' : ''}"/></g>` : ''}
    ${lights ? light(-2, port.up ? 'on' : '') + light(56, port.up ? `on${busy ? ' busy' : ''}` : '') : ''}`;
}

/* An SFP slot, 94 x 62, with its opening down. */
function slot(port) {
  return `${box(3, 2, 88, 58, 3, 'fill="url(#hole)"')}<path d="M22 44v10M29 44v10M36 44v10M43 44v10M50 44v10M57 44v10M64 44v10M71 44v10" class="pins"/>
    ${port.up ? `${box(10, 8, 74, 46, 4, `fill="url(#${port.uplink ? 'plug-link' : 'plug'})" stroke="#0004"`)}${box(20, 18, 24, 24, 3, 'fill="#25282b"')}${box(50, 18, 24, 24, 3, 'fill="#25282b"')}`
    : `${box(18, 10, 22, 9, 1, 'fill="#4a4e52"')}${box(54, 10, 22, 9, 1, 'fill="#4a4e52"')}`}`;
}

/* A jack or slot in its place on the panel; `flip` turns it upside down. */
function drawPort(place, port) {
  const drawing = place.kind === 'slot' ? slot(port) : jack(port, place.kind === 'jack');
  return `<g transform="translate(${place.x} ${place.flip ? place.y + place.h : place.y}) scale(${JACK} ${place.flip ? -JACK : JACK})">${drawing}</g>`;
}

/* One side of a device. Every part puts its art on the panel, and the ports also remember where they are. */
class Panel {
  constructor(width, height, front, inlay = front) {
    this.width = width;
    this.height = height;
    this.back = !front;
    this.holes = [];
    this.art = box(0, 0, width, height, 3, 'fill="url(#chassis)" class="edge" filter="url(#lift)"')
      + (inlay ? box(13, 10, width - 26, height - 20, 9, 'fill="none" class="inlay"') : '');
  }

  add(...parts) {
    this.art += parts.join('');
    return this;
  }

  name(value, x = 32, y = 34, small = false) {
    return this.add(caption(x, y, value, `model${small ? ' small' : ''}`));
  }

  note(x, y, value) {
    return this.add(caption(x, y, value, 'tiny'));
  }

  leds(x, y, labels, step = 16) {
    return this.add(...labels.map(([label, state], i) => box(x, y + i * step, 10, 6, 1, `class="led ${state || ''}"`) + caption(x + 15, y + 7 + i * step, label, 'tiny start')));
  }

  screw(x, y) {
    return this.add(`<circle cx="${x}" cy="${y}" r="12" fill="url(#metal)" stroke="#33363a" stroke-width="1.5"/><path d="M${x - 5} ${y - 5}l10 10M${x + 5} ${y - 5}l-10 10" stroke="#33363a" stroke-width="3"/>`);
  }

  reset(x, y) {
    return this.add(`<circle cx="${x}" cy="${y}" r="4" fill="#222527"/>`, caption(x, y + 17, 'RESET', 'tiny'));
  }

  vents(x, y, columns, rows = 2, step = 32, gap = 16, width = 20) {
    return this.add(...Array.from({ length: columns * rows }, (_, i) => box(x + (i % columns) * step, y + Math.floor(i / columns) * gap, width, Math.min(8, gap / 2), 4, 'class="vent"')));
  }

  dc(x, y, label = 'DC 12V') {
    return this.add(box(x, y, 25, 67, 3, 'fill="#4b4f53"'), ...[28, 47].map((dy) => box(x + 4, y + dy, 17, 16, 2, 'fill="#1f2123"') + box(x + 10, y + dy + 6, 5, 5, 0, 'fill="#e8eaec"')),
      caption(x + 13, y + 86, label, 'tiny'));
  }

  usb(x, y, above) {
    return this.add(box(x, y, 26, 56, 4, 'fill="#26292b"'), box(x + 13, y + 6, 8, 44, 1, 'fill="#2b86cc"'), caption(x + 13, above ? y - 5 : y + 77, 'USB', 'tiny'));
  }

  console(x, y, above) {
    return this.add(box(x, y, 70, 55, 2, FRAME), `<g transform="translate(${x + 11} ${y + 7}) scale(${JACK})">${jack({}, false)}</g>`, caption(x + 35, above ? y - 5 : y + 75, 'CONSOLE', 'tiny'));
  }

  /* The console port with a USB port under it. */
  tower(x, y) {
    return this.add(box(x, y, 67, 86, 2, FRAME), `<g transform="translate(${x + 9} ${y + 5}) scale(${JACK})">${jack({}, false)}</g>`,
      box(x + 7, y + 58, 54, 23, 3, 'fill="#1d1f21"'), box(x + 12, y + 63, 44, 8, 1, 'fill="#e8eaec"'), caption(x + 33, y - 5, 'CONSOLE', 'tiny'), caption(x + 33, y + 98, 'USB', 'tiny'));
  }

  /* The little tab for signed firmware on the newer models. */
  tab(x, y) {
    return this.add(box(x, y, 30, 74, 4, 'fill="url(#metal)" class="inlay"')).screw(x + 15, y + 17);
  }

  /* A line over the ports that give power. */
  poe(x, y, width) {
    const middle = x + width / 2;
    return this.add(`<path d="M${x} ${y + 5}v-5H${middle - 15}M${middle + 15} ${y}H${x + width}v5" class="mark"/>`, caption(middle, y + 3, 'PoE', 'tiny'));
  }

  /* A row of jacks, latch down, numbers under them (or over them). */
  row(x, y, labels, { step = COLUMN, kind = 'plain', above = false } = {}) {
    this.add(box(x, y, labels.length * step + 16, 58, 2, 'fill="url(#metal)" stroke="#33363a" stroke-width="2"'));
    this.holes.push(...labels.map((label, i) => ({ label, x: x + 8 + (step - 48) / 2 + i * step, y: y + 9, w: 48, h: 40, flip: true, labelY: above ? y - 7 : y + 77, kind })));
    return this;
  }

  /* Jacks two high: the numbers over and under them. */
  pairs(x, y, columns, { step = COLUMN, kind = 'jack', shared } = {}) {
    this.add(box(x, y, columns.length * step + 14, 103, 2, FRAME));
    columns.forEach((labels, i) => labels.forEach((label, low) => this.holes.push({ label, x: x + 7 + (step - 48) / 2 + i * step, y: y + (low ? 57 : 6), w: 48, h: 40,
      flip: Boolean(low), labelY: low ? y + 122 : y - 7, kind, shared: shared?.[low] })));
    return this;
  }

  /* SFP slots two high. `spare`: the same ports as the jacks beside them. `lights`: speed and link on the left of each slot. `grid`: where their link lights are. */
  cages(x, y, columns, { spare = false, lights = false, grid } = {}) {
    if (grid) this.note(grid[0] + columns.length * 9 - 4, grid[1] - 6, 'LINK');
    this.add(box(x, y, columns.length * CAGE + 2, 103, 2, FRAME));
    columns.forEach((labels, i) => labels.forEach((label, low) => this.holes.push({ label, x: x + 1 + i * CAGE, y: y + (low ? 62 : 1), w: CAGE, h: 40, flip: Boolean(low),
      labelY: low ? y + 122 : y - 7, kind: 'slot', spare, lights: lights ? [x - 27, y + 20 + low * 41] : null, light: grid ? [grid[0] + i * 18, grid[1] + low * 14] : null })));
    return this;
  }

  /* SFP slots next to each other. */
  cageRow(x, y, labels, above = true) {
    this.add(box(x, y, labels.length * CAGE + 2, 42, 2, FRAME));
    this.holes.push(...labels.map((label, i) => ({ label, x: x + 1 + i * CAGE, y: y + 1, w: CAGE, h: 40, flip: false, labelY: above ? y - 7 : y + 61, kind: 'slot' })));
    return this;
  }

  /* Give every port its place. Null when a port has none: then this is another model than it looks. */
  fit(ports, matches) {
    const left = [...ports];
    const places = [];
    for (const hole of this.holes) {
      const at = hole.spare ? -1 : left.findIndex((port) => matches(hole.label, port.name));
      const port = at < 0 ? null : left.splice(at, 1)[0];
      if (hole.lights) {
        const [x, y] = hole.lights;
        this.add(box(x, y, 10, 6, 1, `class="led ${port?.up ? (port.speed >= 10000 ? 'on' : 'slow') : ''}"`), box(x, y + 20, 10, 6, 1, `class="led ${port?.up ? 'on' : ''}"`),
          caption(x + 5, y - 4, 'SPEED', 'tiny'), caption(x + 5, y + 16, 'LINK', 'tiny'));
      }
      if (hole.light) this.add(box(...hole.light, 10, 6, 1, `class="led ${port?.up ? 'on' : ''}"`));
      if (port) places.push({ ...hole, port });
      else this.add(drawPort(hole, {}), caption(hole.x + hole.w / 2, hole.labelY, hole.label, 'spare'));
    }
    return left.length || !places.length ? null : { width: this.width, height: this.height, back: this.back, art: this.art, places };
  }
}

/* [[1, 2], [3, 4], …]: the numbers of ports that are two high. */
const twos = (first, columns) => Array.from({ length: columns }, (_, i) => [String(first + i * 2), String(first + i * 2 + 1)]);

const desktop = () => new Panel(864, 146).screw(32, 77);
const GATES = {
  '30G': (name) => new Panel(600, 152, true).name(name, 76, 46).reset(40, 98).console(86, 64).leds(204, 84, [['STATUS', 'on'], ['PWR', 'on']], 18).leds(252, 102, [['HA']])
    .vents(326, 20, 6, 2, 34, 17).row(298, 58, ['WAN', '1', '2', 'A']),
  '40F': () => desktop().vents(104, 13, 10).vents(456, 13, 11).vents(233, 62, 9, 3).reset(36, 105).dc(59, 44).usb(99, 53).console(139, 55).row(529, 54, ['WAN', 'A', '3', '2', '1']),
  '50G': () => desktop().vents(70, 13, 13, 2, 26).vents(459, 13, 13, 2, 26).dc(59, 44).usb(99, 53).console(139, 55).tab(223, 68)
    .add(box(269, 58, 144, 62, 0, 'fill="none" class="inlay"')).vents(279, 69, 5, 3, 26).row(529, 54, ['WAN', 'A', '3', '2', '1']),
  '50G-SFP': () => desktop().vents(70, 13, 13, 2, 26).vents(459, 13, 13, 2, 26).dc(59, 44).usb(99, 53).console(139, 55).tab(223, 68)
    .add(box(269, 58, 144, 62, 0, 'fill="none" class="inlay"')).vents(279, 69, 5, 3, 26).cageRow(437, 70, ['SFP'], false).row(529, 54, ['WAN', 'A', '3', '2', '1']),
  '60F': () => desktop().vents(104, 13, 10).vents(456, 13, 11).reset(36, 105).dc(59, 44).usb(99, 53).console(139, 55)
    .row(227, 54, ['WAN2', 'WAN1', 'DMZ', 'B', 'A']).row(528, 54, ['5', '4', '3', '2', '1']),
  '70G': () => new Panel(864, 146).screw(28, 77).tab(49, 64).dc(99, 44).tower(145, 28).vents(233, 13, 6).vents(456, 13, 12)
    .row(227, 54, ['WAN2', 'WAN1', 'B', 'A', '6']).row(528, 54, ['5', '4', '3', '2', '1']),
  '70G-POE': () => new Panel(864, 166).screw(28, 88).tab(49, 76).tower(122, 46).pairs(210, 34, [['WAN1', 'WAN2']], { kind: 'plain' }).pairs(300, 34, [['A', 'B'], ['5', '6']], { kind: 'plain' })
    .poe(486, 10, 120).pairs(483, 34, [['3', '4'], ['1', '2']], { kind: 'plain' }).vents(643, 32, 3, 7).dc(757, 68, 'DC 54V'),
  '80F': () => new Panel(864, 160).screw(45, 82).tower(98, 40).cages(186, 28, [['SFP1', 'SFP2']], { spare: true }).note(269, 21, 'SHARED').note(269, 150, 'SHARED')
    .pairs(290, 28, [['WAN1', 'WAN2']], { kind: 'plain', shared: ['SFP1', 'SFP2'] }).pairs(435, 28, [...twos(1, 3), ['A', 'B']], { kind: 'plain' }).dc(710, 62).dc(761, 62),
  '90G': (name) => new Panel(864, 160, true, false).add(box(14, 16, 122, 44, 9, 'fill="none" class="inlay"')).name(name, 28, 42, true).leds(66, 88, [['HA'], ['POWER', 'on'], ['STATUS', 'on']]).reset(34, 104).tower(158, 40)
    .cages(246, 28, [['SFP+1', 'SFP+2']], { spare: true }).note(326, 21, 'SHARED').note(326, 150, 'SHARED').pairs(345, 28, [['WAN1', 'WAN2']], { shared: ['SFP+1', 'SFP+2'] })
    .pairs(449, 28, [...twos(1, 3), ['A', 'B']]).add('<circle cx="804" cy="68" r="17" fill="none" stroke="#b9962f" stroke-width="4"/>').note(804, 104, 'BLE'),
  '100F': (name) => new Panel(1728, 173, true).name(name).reset(296, 122).leds(329, 80, [['STATUS', 'on'], ['ALARM'], ['HA'], ['POWER', 'on']]).usb(398, 84, true).console(441, 84, true)
    .pairs(527, 38, [['DMZ', 'MGMT']]).pairs(616, 38, [['WAN1', 'WAN2'], ['HA1', 'HA2'], ...twos(1, 2)]).pairs(872, 38, twos(5, 4)).cages(1128, 38, [['X1', 'X2']])
    .cages(1206, 38, twos(13, 2)).cages(1327, 38, twos(17, 2), { spare: true }).note(1452, 24, 'SHARED')
    .pairs(1460, 38, twos(17, 1), { shared: ['SFP 17', 'SFP 18'] }).pairs(1545, 38, twos(19, 1), { shared: ['SFP 19', 'SFP 20'] }),
  '120G': (name) => new Panel(1728, 173, true).name(name).reset(307, 122).leds(340, 80, [['STATUS', 'on'], ['ALARM'], ['HA'], ['POWER', 'on']]).usb(396, 84, true).console(435, 84, true)
    .pairs(521, 38, [['HA', 'MGMT']]).pairs(608, 38, twos(1, 4)).vents(858, 42, 2, 8, 16, 13, 11).pairs(897, 38, twos(9, 4)).cages(1156, 38, [['X1', 'X2'], ['X3', 'X4']])
    .cages(1292, 38, twos(17, 4)),
};
GATES['70F'] = GATES['60F'];
GATES['80F-POE'] = GATES['80F'];

/* Does this number or word on the panel belong to this interface? 1 is internal1, lan1 or port1; WAN is wan. */
function isGatePort(label, name) {
  const key = label.toLowerCase();
  if (/^\d+$/.test(key)) return new RegExp(`^(port|internal|lan)${key}$`, 'i').test(name);
  return name.toLowerCase() === key || (/^(wan|ha|mgmt|sfp)$/.test(key) && name.toLowerCase() === `${key}1`);
}

/* A FortiGate: its own layout (a 61F is a 60F with a disk), or a plain panel. */
function drawGate(gate) {
  const ports = gate.ports || [];
  const name = gate.model || 'FortiGate';
  const match = String(name).match(/(?:^|\D)(\d{2,3})([A-Z])((?:-[A-Z0-9]+)*)$/i);
  const layout = match && GATES[`${match[1].replace(/1$/, '0')}${match[2]}${match[3]}`.toUpperCase()];
  const drawn = layout?.(name).fit(ports, isGatePort);
  if (drawn) return drawn;
  const perRow = Math.max(1, Math.min(12, ports.length));
  const rows = Math.ceil(ports.length / perRow);
  const panel = new Panel(Math.max(560, perRow * 66 + 250), 62 + rows * 82, true).name(name);
  for (let i = 0; i < rows; i += 1) panel.row(panel.width - perRow * 66 - 42, 24 + i * 82, ports.slice(i * perRow, (i + 1) * perRow).map((port) => port.name), { step: 66 });
  return panel.fit(ports, (label, port) => label === port);
}

const SWITCHES = {
  '108F': (name, on, power) => (power
    ? new Panel(1000, 176, true).name(name).reset(48, 104).leds(80, 82, [...on, ['PoE MAX']]).console(154, 82, true).poe(246, 52, 522)
      .row(238, 80, ['1', '2', '3', '4'], { step: 62, kind: 'jack', above: true }).row(512, 80, ['5', '6', '7', '8'], { step: 62, kind: 'jack', above: true }).cageRow(814, 90, ['9', '10'])
    : new Panel(720, 120, true).name(name, 562, 27, true).reset(36, 78).leds(30, 40, on).row(83, 40, ['1', '2', '3', '4'], { above: true }).row(328, 40, ['5', '6', '7', '8'], { above: true })
      .cageRow(577, 56, ['9', '10'])),
  '110G': (name, on, power) => new Panel(912, 173, true).name(name).reset(196, 122).leds(222, 80, power ? [...on, ['BT/BLE'], ['PoE MAX']] : [...on, ['BT/BLE']]).console(288, 84, true).usb(372, 84, true)
    .pairs(412, 38, twos(1, 4), { step: 54 }).pairs(651, 38, twos(9, 1), { step: 54 }).cages(761, 38, twos(11, 2), { grid: [724, 88] }),
  '124F': (name, on, power) => (power
    ? new Panel(1760, 173, true).name(name).tower(32, 55).leds(150, 78, [...on, ['PoE MAX']]).reset(373, 118)
      .poe(716, 14, power === 'F' ? 716 : 344).pairs(713, 38, twos(1, 6)).pairs(1082, 38, twos(13, 6)).cages(1495, 38, twos(25, 1), { lights: true }).cages(1620, 38, twos(27, 1), { lights: true })
    : new Panel(1320, 173, true).name(name).tower(145, 55).leds(233, 88, on, 20).pairs(294, 38, twos(1, 6)).pairs(663, 38, twos(13, 6))
      .cages(1100, 38, twos(25, 1), { lights: true }).cages(1214, 38, twos(27, 1), { lights: true })),
  '124G': (name, on, power) => new Panel(1760, 173, true).name(name).console(341, 84, true).leds(426, 80, power ? [...on, ['BT/BLE'], ['PoE MAX']] : [...on, ['BT/BLE']]).reset(498, 122)
    .poe(528, power ? 14 : -99, 798).pairs(525, 38, twos(1, 4), { step: 62 }).pairs(796, 38, twos(9, 4), { step: 62 }).pairs(1067, 38, twos(17, 4), { step: 62 }).usb(1367, 84, true)
    .cages(1530, 38, twos(25, 3), { grid: [1452, 88] }),
  '148F': (name, on, power) => new Panel(1760, 173, true).name(name, 26, 31, true).tower(33, 55).leds(122, 50, power ? [...on, ['PoE MAX']] : on, 14).reset(150, 122)
    .poe(183, power ? 14 : -99, power === 'F' ? 1398 : 680).pairs(180, 38, twos(1, 12)).pairs(884, 38, twos(25, 12)).cages(1606, 38, twos(49, 2)),
};

/* A FortiSwitch: its own layout, or blocks of 12 copper ports with the rest as SFP slots. */
function drawSwitch(sw) {
  const ports = sw.ports || [];
  const name = switchModel(sw.model);
  const on = [['POWER', sw.connected ? 'on' : ''], ['ALARM', sw.connected ? '' : 'slow']];
  const number = (port) => (port.match(/(\d+)$/) || [])[1] || port;
  const match = String(sw.model || '').match(/^S(\d{3}[A-Z])([A-Z])?/);
  const drawn = match && SWITCHES[match[1]]?.(name, on, { P: 'P', F: 'F' }[match[2]]).fit(ports, (label, port) => label === number(port));
  if (drawn) return drawn;
  const copper = COPPER.find((count) => count <= ports.length) || ports.length;
  const labels = ports.map((port) => number(port.name));
  const columns = (from, to) => Array.from({ length: Math.ceil((to - from) / 2) }, (_, i) => labels.slice(from + i * 2, Math.min(to, from + i * 2 + 2)));
  const blocks = Array.from({ length: Math.ceil(copper / 12) }, (_, i) => columns(i * 12, Math.min(copper, i * 12 + 12)));
  const slots = columns(copper, ports.length);
  const wide = blocks.reduce((sum, block) => sum + block.length * COLUMN + 33, 294);
  const panel = new Panel(Math.max(560, wide + (slots.length ? slots.length * CAGE + 24 : 0)), 173, true).name(name).tower(145, 55).leds(233, 88, on, 20);
  let x = 294;
  for (const block of blocks) {
    panel.pairs(x, 38, block);
    x += block.length * COLUMN + 33;
  }
  if (slots.length) panel.cages(x, 38, slots);
  return panel.fit(ports, (label, port) => label === number(port));
}

/* S124FN -> FortiSwitch 124F; the last letter says how it gives power over Ethernet. */
function switchModel(code) {
  const match = String(code || '').match(/^S(\d{3,4})([A-Z])([A-Z])?/);
  if (!match) return code || 'FortiSwitch';
  return `FortiSwitch ${match[1]}${match[2]}${{ P: '-POE', F: '-FPOE' }[match[3]] || ''}`;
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
  .icon-btn:focus-visible, .chip:focus-visible, .row-main:focus-visible, .btn:focus-visible, .port-device:focus-visible {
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
  .devices { display: flex; flex-direction: column; gap: 8px; }
  .devices[hidden] { display: none; }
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
  .panels { display: flex; flex-direction: column; gap: 8px; }
  .units { display: flex; flex-wrap: wrap; gap: 4px 20px; }
  .unit { display: flex; align-items: center; gap: 8px; font-size: 14px; }
  .unit b { font-weight: 500; white-space: nowrap; }
  .unit span:last-child { color: var(--secondary-text-color); font-size: 13px; }
  .rack { overflow-x: auto; border-radius: 14px; background: color-mix(in srgb, var(--primary-text-color) 6%, transparent);
    scrollbar-width: thin; -webkit-overflow-scrolling: touch; }
  .rack svg { display: block; width: 100%; margin: 0 auto; height: auto; --c1: #fafbfb; --c2: #e2e5e7; --edge: #aeb4b9; --ink: #3a4046; }
  .rack.dark svg { --c1: #d5d9dc; --c2: #b4babf; --edge: #7f868c; --ink: #23282d; }
  .rack text { font-family: Arial, Helvetica, sans-serif; text-anchor: middle; fill: var(--ink); }
  .rack .c1 { stop-color: var(--c1); } .rack .c2 { stop-color: var(--c2); }
  .rack .edge { stroke: var(--edge); stroke-width: 1.5; }
  .rack .inlay { stroke: var(--edge); stroke-width: 1; }
  .rack .model { text-anchor: start; font-size: 17px; } .rack .model.small { font-size: 12.5px; }
  .rack .tiny { font-size: 7.5px; font-weight: 700; } .rack .tiny.start { text-anchor: start; }
  .rack .vent { fill: #26292c; }
  .rack .mark { stroke: var(--ink); stroke-width: 1; fill: none; opacity: 0.6; }
  .rack .spare { font-size: 15px; opacity: 0.45; }
  .rack .pins { stroke: #cfae57; stroke-width: 2; fill: none; }
  .rack .cord { fill: #65727e; stroke: #46515b; stroke-width: 2; } .rack .cord.link { fill: #1f6fb5; stroke: #165489; }
  .rack .cable { fill: none; stroke: #1f6fb5; stroke-width: 8; stroke-linecap: round; stroke-linejoin: round; pointer-events: none; }
  .rack .cable.shine { stroke: #63aeea; stroke-width: 2.5; }
  .rack .led { fill: #8b9298; } .rack .led.on { fill: #22c04a; } .rack .led.slow { fill: #ffab1a; }
  .rack .led.busy { animation: busy 1.1s steps(2, jump-none) infinite; }
  @keyframes busy { 0% { opacity: 1; } 45% { opacity: 0.35; } 60% { opacity: 1; } 80% { opacity: 0.35; } 100% { opacity: 1; } }
  @media (prefers-reduced-motion: reduce) { .rack .led.busy { animation: none; } }
  .rack .port { cursor: pointer; outline: none; }
  .rack .port .num { font-size: 15px; opacity: 0.75; } .rack .port.up .num { font-weight: 700; opacity: 1; }
  .rack .port .ring { fill: none; stroke: none; stroke-width: 4; }
  .rack .port:hover .ring { stroke: color-mix(in srgb, var(--primary-color) 55%, transparent); }
  .rack .port:focus-visible .ring, .rack .port.picked .ring { stroke: var(--primary-color); }
  .rack .port.picked .tag { fill: var(--primary-color); } .rack .port .tag { fill: none; }
  .rack .port.picked .num { fill: var(--text-primary-color, #fff); font-weight: 700; opacity: 1; }
  .port-info { border-radius: 14px; padding: 12px 14px; background: color-mix(in srgb, var(--primary-text-color) 5%, transparent);
    display: flex; flex-direction: column; gap: 10px; }
  .port-head { display: flex; align-items: center; gap: 4px; }
  .port-head .titles { flex: 1; min-width: 0; }
  .port-head .name { font-size: 16px; }
  .facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px 16px; margin: 0; }
  .facts dt { font-size: 12px; color: var(--secondary-text-color); } .facts dd { margin: 0; font-size: 14px; font-weight: 500; overflow-wrap: anywhere; }
  .port-devices { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 0 16px; }
  .port-device { display: flex; align-items: center; gap: 10px; border: none; background: none; color: inherit; font: inherit; text-align: left;
    padding: 6px 0; min-height: 40px; cursor: pointer; min-width: 0; }
  .port-device .t { min-width: 0; } .port-device .t span { display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 14px; }
  .port-device .t span + span { font-size: 12px; color: var(--secondary-text-color); }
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
    this._portAll = false;
    this._panelHtml = null;
    this._shown = 0;
    this._pending = new Set();
    this._timer = null;
    this.shadowRoot.innerHTML = `<style>${CSS}</style>
      <ha-card><div class="wrap">
        <div class="head"></div><div class="status"></div><div class="banner-box"></div>
        <div class="panels"></div>
        <div class="devices"><input class="search" type="search" autocomplete="off"><div class="chips"></div><div class="list"></div></div>
        <div class="foot"></div>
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
      panels: root.querySelector('.panels'),
      foot: root.querySelector('.foot'),
      dialog: root.querySelector('dialog'),
    };
    this._el.search.addEventListener('input', () => {
      this._query = this._el.search.value.trim().toLowerCase();
      this._shown = 0;
      this._renderDevices();
    });
    root.addEventListener('click', (event) => this._onClick(event));
    root.addEventListener('keydown', (event) => this._onKey(event));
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
      this._el.panels.innerHTML = '';
      this._panelHtml = null;
      this._el.foot.textContent = '';
      return;
    }
    this._el.devices.hidden = false;
    this._renderStatus();
    this._renderBanner();
    this._renderDevices();
    this._renderPanels();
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

  /* The FortiGate and its switches, each with its drawing. */
  _units() {
    if (this._config.show_switch === false) return [];
    const units = [];
    const gate = this._data.gate;
    if (gate?.ports?.length) {
      const name = gate.model || this._data.model || this._t.fortigate;
      units.push({ id: 'gate', gate: true, name, on: true, ports: gate.ports, ...drawGate({ ...gate, model: name }) });
    }
    for (const sw of this._data.switches || []) {
      if (sw.ports?.length) units.push({ id: sw.id, name: switchModel(sw.model), on: sw.connected, ports: sw.ports, ...drawSwitch(sw) });
    }
    return units;
  }

  _renderPanels() {
    const t = this._t;
    const el = this._el.panels;
    const units = this._units();
    if (!units.length) {
      el.innerHTML = '';
      this._panelHtml = null;
      return;
    }
    const pad = 22;
    const width = Math.max(...units.map((unit) => unit.width)) + pad * 2;
    let y = pad;
    let art = '';
    const picked = this._port && units.some((unit) => unit.id === this._port.unit && unit.places.some((place) => place.port.name === this._port.name));
    if (!picked) this._port = null;
    let first = !this._port;
    for (const unit of units) {
      unit.left = (width - unit.width) / 2;
      unit.top = y;
      y += unit.height + 34;
      art += `<g transform="translate(${unit.left} ${unit.top})">${unit.art}${unit.places.map((place) => {
        const { port } = place;
        const chosen = this._port && this._port.unit === unit.id && this._port.name === port.name;
        const { label } = place;
        const said = [fill(t.port_title, { port: label }), unit.name, port.up ? this._rate(port.speed) || t.connected : t.port_free].join(', ');
        const above = place.labelY < place.y;
        const hit = above ? [place.labelY - 18, place.y + place.h + 4] : [place.y - 4, place.labelY + 8];
        const wide = Math.max(24, label.length * 10 + 8);
        const tab = chosen || (first && place === unit.places[0]);
        if (tab) first = false;
        return `<g class="port ${port.up ? 'up' : ''} ${chosen ? 'picked' : ''}" role="button" tabindex="${tab ? 0 : -1}" data-act="port" data-unit="${esc(unit.id)}"
          data-port="${esc(port.name)}" aria-pressed="${Boolean(chosen)}" aria-label="${esc(said)}"><title>${esc(said)}</title>
          ${drawPort(place, port)}${box(place.x - 3, place.y - 3, place.w + 6, place.h + 6, 5, 'class="ring"')}
          ${box(place.x + place.w / 2 - wide / 2, place.labelY - 15, wide, 20, 10, 'class="tag"')}${caption(place.x + place.w / 2, place.labelY, label, 'num')}
          ${box(place.x - 4, hit[0], place.w + 8, hit[1] - hit[0], 0, 'fill="transparent"')}</g>`;
      }).join('')}</g>`;
    }
    // A port stays big enough to tap; what does not fit scrolls sideways.
    const size = `min-width:${Math.round(width * 0.52)}px;max-width:${Math.round(Math.min(width, Math.max(1040, width * 0.8)))}px`;
    const html = `<svg viewBox="0 0 ${width} ${y - 34 + pad}" style="${size}" role="group">${DEFS}${art}${this._cable(units)}</svg>`;
    if (html !== this._panelHtml) {
      const old = el.querySelector('.rack');
      const left = old?.scrollLeft;
      const focused = this.shadowRoot.activeElement?.closest?.('.port');
      const focus = focused && [focused.dataset.unit, focused.dataset.port];
      el.innerHTML = `<div class="units"></div><div class="rack">${html}</div><div class="port-box"></div>`;
      this._panelHtml = html;
      const rack = el.querySelector('.rack');
      if (left !== undefined) rack.scrollLeft = left;
      else this._scrollToUse(units, width);
      if (focus) [...el.querySelectorAll('.port')].find((port) => port.dataset.unit === focus[0] && port.dataset.port === focus[1])?.focus();
    }
    el.querySelector('.rack').classList.toggle('dark', Boolean(this._hass?.themes?.darkMode));
    el.querySelector('.units').innerHTML = units.map((unit) => {
      const facts = [unit.gate ? (unit.back ? t.back : null) : unit.on ? t.connected : t.disconnected,
        fill(t.ports_up, { up: unit.ports.filter((port) => port.up).length, total: unit.ports.length })].filter(Boolean);
      return `<div class="unit"><span class="dot ${unit.on ? 'on' : 'bad'}"></span><b>${esc(unit.name)}</b><span>${esc(facts.join(' · '))}</span></div>`;
    }).join('');
    el.querySelector('.port-box').innerHTML = this._portHtml(units);
  }

  /* On a small screen the drawing scrolls sideways: start where the cables are. */
  _scrollToUse(units, width) {
    const rack = this._el.panels.querySelector('.rack');
    const used = units.flatMap((unit) => unit.places.filter((place) => place.port.up).map((place) => unit.left + place.x + place.w / 2));
    requestAnimationFrame(() => {
      if (!used.length || rack.scrollWidth <= rack.clientWidth) return;
      const middle = (Math.min(...used) + Math.max(...used)) / 2 / width;
      rack.scrollLeft = middle * rack.scrollWidth - rack.clientWidth / 2;
    });
  }

  /* The cable between the FortiGate and the switch, when it is clear which one it is. */
  _cable(units) {
    const gate = units.find((unit) => unit.gate);
    const switches = units.filter((unit) => !unit.gate);
    const from = gate?.places.filter((place) => place.port.uplink && place.port.up) || [];
    const to = switches.length === 1 ? switches[0].places.filter((place) => place.port.uplink && place.port.up) : [];
    if (from.length !== 1 || to.length !== 1) return '';
    const x1 = gate.left + from[0].x + from[0].w / 2;
    const y1 = gate.top + from[0].y + from[0].h / 2;
    const x2 = switches[0].left + to[0].x + to[0].w / 2;
    const y2 = switches[0].top + to[0].y + to[0].h / 2;
    // Down between two ports, so it hides no port number.
    const down = x1 + from[0].w / 2 + 4;
    const lane = x2 + to[0].w / 2 + 5;
    const turn = gate.top + gate.height + 17;
    const right = lane >= down ? 1 : -1;
    const bend = Math.min(14, Math.abs(lane - down) / 2);
    const path = `M${x1} ${y1}H${down - 10}Q${down} ${y1} ${down} ${y1 + 10}V${turn - bend}Q${down} ${turn} ${down + bend * right} ${turn}H${lane - bend * right}Q${lane} ${turn} ${lane} ${turn + bend}V${y2 - 12}Q${lane} ${y2} ${lane - 12} ${y2}H${x2}`;
    return `<path class="cable" d="${path}"/><path class="cable shine" d="${path}"/>`;
  }

  _rate(speed) {
    if (!speed) return '';
    return speed >= 1000 ? `${this._num(speed / 1000, speed % 1000 ? 1 : 0)} Gbit/s` : `${this._num(speed)} Mbit/s`;
  }

  _portHtml(units) {
    const t = this._t;
    if (!this._port) return `<div class="note">${esc(t.port_hint)}</div>`;
    const unit = units.find((item) => item.id === this._port.unit);
    const place = unit.places.find((item) => item.port.name === this._port.name);
    const { port } = place;
    const state = port.up
      ? [t.connected, this._rate(port.speed), port.duplex === 'full' ? t.port_full : port.duplex === 'half' ? t.port_half : null]
      : [t.port_free];
    const link = port.uplink && port.up ? (unit.gate ? t.port_link : port.isl ? t.port_isl : t.port_uplink) : null;
    const network = port.network_label || port.vlan;
    const facts = [
      [t.port_network, network ? `${network}${port.vlan_id ? ` · VLAN ${port.vlan_id}` : ''}` : null],
      [t.port_traffic, port.up && port.download != null ? `↓ ${this._mbit(port.download)}  ↑ ${this._mbit(port.upload)} Mbit/s` : null],
      [t.port_errors, port.up && port.errors != null ? this._num(port.errors) : null],
      [t.port_power, port.power ? `${this._num(port.power, 1)} W` : null],
    ].filter(([, value]) => value);
    const rows = (port.devices || []).map((device) => ({ ...device, ...(this._row(device.mac) || {}) }))
      .sort((a, b) => (a.online === b.online ? String(a.name).localeCompare(String(b.name), this._lang, { numeric: true }) : a.online ? -1 : 1));
    const shown = this._portAll || rows.length <= 8 ? rows : rows.slice(0, 6);
    const count = rows.length === 1 ? t.port_devices_one : fill(rows.length > 3 ? t.port_devices_many : t.port_devices, { n: rows.length });
    const devices = rows.length
      ? `<div class="note">${esc(count)}</div><div class="port-devices">${shown.map((row) => `<button class="port-device" data-act="port-device" data-mac="${esc(row.mac)}">
          <span class="dot ${row.online ? 'on' : 'off'}" title="${esc(row.online ? t.online : t.offline)}"></span>
          <span class="t"><span>${esc(row.name)}</span><span>${esc([row.ip, row.vendor, row.online ? null : fill(t.seen, { ago: this._ago(row.last_seen) })].filter(Boolean).join(' · '))}</span></span></button>`).join('')}</div>
        ${shown.length < rows.length ? `<button class="btn more" data-act="port-more">${esc(fill(t.more, { n: rows.length - shown.length }))}</button>` : ''}`
      : port.up && !unit.gate && !port.uplink ? `<div class="note">${esc(t.port_devices_none)}</div>` : '';
    const shared = place.shared ? `<div class="note">${esc(fill(t.port_shared, { slot: place.shared }))}</div>` : '';
    const step = (value, path, label) => `<button class="icon-btn" data-act="port-step" data-value="${value}" title="${esc(label)}" aria-label="${esc(label)}">${icon(path)}</button>`;
    return `<div class="port-info"><div class="port-head"><div class="titles"><div class="name">${esc(fill(t.port_title, { port: place.label }))}
      <span class="note">${esc(unit.name)}</span></div><div class="meta"><span class="dot ${port.up ? 'on' : 'off'}" style="display:inline-block;margin-right:6px"></span>${esc([...state, link].filter(Boolean).join(' · '))}</div></div>
      ${step(-1, ICONS.prev, t.port_prev)}${step(1, ICONS.next, t.port_next)}
      <button class="icon-btn" data-act="port-close" title="${esc(t.close)}" aria-label="${esc(t.close)}">${icon(ICONS.close)}</button></div>
      ${facts.length ? `<dl class="facts">${facts.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>` : ''}${shared}${devices}</div>`;
  }

  _pickPort(port, focus = false) {
    this._port = port;
    this._portAll = false;
    this._renderPanels();
    if (!port) return;
    const node = [...this._el.panels.querySelectorAll('.port')].find((item) => item.dataset.unit === port.unit && item.dataset.port === port.name);
    if (focus) node?.focus();
    const rack = this._el.panels.querySelector('.rack');
    const [a, b] = [node?.getBoundingClientRect(), rack.getBoundingClientRect()];
    if (a && (a.left < b.left + 8 || a.right > b.right - 8)) rack.scrollBy({ left: a.left + a.width / 2 - b.left - b.width / 2, behavior: 'smooth' });
  }

  /* The next port, from left to right on the FortiGate and by number on a switch; from the last to the next device. */
  _stepPort(by, focus = false) {
    const all = this._units().flatMap((unit) => unit.places.map((place) => ({ unit: unit.id, name: place.port.name })));
    const at = all.findIndex((item) => this._port && item.unit === this._port.unit && item.name === this._port.name);
    if (all.length) this._pickPort(all[(at + by + all.length) % all.length], focus);
  }

  _onKey(event) {
    if (!event.target.closest?.('.port')) return;
    const { unit, port } = event.target.closest('.port').dataset;
    if (event.key === 'Enter' || event.key === ' ') {
      const same = this._port && this._port.unit === unit && this._port.name === port;
      this._pickPort(same ? null : { unit, name: port }, true);
    } else if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      if (!this._port) this._port = { unit, name: port };
      this._stepPort(event.key === 'ArrowRight' ? 1 : -1, true);
    } else if (event.key === 'Escape' && this._port) {
      this._pickPort(null);
    } else {
      return;
    }
    event.preventDefault();
  }

  /* From a port to the device in the list below. */
  _showDevice(mac) {
    const row = this._row(mac);
    if (!row) return;
    this._query = '';
    this._el.search.value = '';
    this._network = null;
    this._filter = row.online || row.new ? 'online' : 'all';
    this._open = mac;
    this._shown = Math.max(this._shown, this._data.devices.filter((item) => this._matches(item)).indexOf(row) + 1);
    this._renderDevices();
    [...this._el.list.querySelectorAll('.row-main')].find((item) => item.dataset.mac === mac)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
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
        const same = this._port && this._port.unit === target.dataset.unit && this._port.name === target.dataset.port;
        this._pickPort(same ? null : { unit: target.dataset.unit, name: target.dataset.port });
        break;
      }
      case 'port-step':
        this._stepPort(Number(target.dataset.value));
        break;
      case 'port-close':
        this._pickPort(null);
        break;
      case 'port-more':
        this._portAll = true;
        this._renderPanels();
        break;
      case 'port-device':
        this._showDevice(mac);
        break;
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
