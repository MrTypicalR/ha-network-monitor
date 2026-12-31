# Network Monitor for Home Assistant

<img src="custom_components/network_monitor/brand/icon.png" alt="Network Monitor icon" width="96" align="right">

See your home network the way your **FortiGate** sees it: is the internet up, how fast is it now, which devices are
on your network, which one is new, and which FortiSwitch port each device uses. Get a message on your phone when a
new device joins, when the internet is back after an outage, when a new FortiOS patch is out, or before a license
ends.

The integration only **reads**. It never changes anything on the FortiGate: marking a device as known, giving it a
name or following it is all kept in Home Assistant.

> **Unofficial.** This project is not made, endorsed or supported by Fortinet. FortiGate, FortiSwitch, FortiOS and
> FortiCare are trademarks of Fortinet, Inc. They are used here only to say which devices the integration works with.

Tested with a FortiGate 40F on FortiOS 7.6 and a FortiSwitch 124F managed over FortiLink. Other FortiGate models with
FortiOS 7.0 or later should work too; parts that a model or version does not have are skipped.

## What you get

On the FortiGate's device:

| Entity | What it shows |
| --- | --- |
| `binary_sensor.<fortigate>_internet` | Whether the internet works. It uses the SD-WAN health check or link monitor when you have one (with the server it checks), else the link of the WAN port. |
| `sensor.<fortigate>_download` / `_upload` | The speed over the WAN port right now, in Mbit/s. |
| `sensor.<fortigate>_latency` / `_jitter` / `_packet_loss` | From the health check or link monitor; only when you have one. |
| `sensor.<fortigate>_devices_online` | How many devices are online. The attributes count them per network. |
| `sensor.<fortigate>_new_devices` | How many devices are new (not marked as known). The attributes list them. |
| `sensor.<fortigate>_last_outage` | When the last internet outage started (outages of a minute or longer). |
| `sensor.<fortigate>_license_expiry` | When the next license or support contract ends; only when the FortiGate has one. |
| `update.<fortigate>_firmware` | The installed FortiOS and the newest patch of the same branch (7.6.x on 7.6). It links to the release notes. It cannot install: you update the FortiGate yourself. |
| `sensor.<fortigate>_cpu` / `_memory` / `_sessions` | The load of the FortiGate (diagnostic). |

For every managed FortiSwitch: whether it is connected, and how many ports are in use.

For every device you **follow** (a device of its own): `binary_sensor.<name>_online`, with its IP address, network,
last-seen time and switch port.

## The card

The card comes with the integration and is loaded on every dashboard; you do not add a resource. Add it with
**Add card → Network Monitor**, or in YAML:

```yaml
type: custom:network-monitor-card
```

It shows the internet, the speed, the load and the firmware at the top, then the devices: search by name, IP, MAC
address or maker, filter by network, and show only the online, new or followed ones. Tap a device for its details,
to give it your own name, or to mark it as new again. The star follows a device.

Above the devices you see your FortiGate and your FortiSwitches as they are in the rack, with a plug in every port that
is in use and a blue cable between the two. Tap a port to see its speed, its network, the traffic on it right now and
the devices behind it. With the keyboard: Tab to a port, the arrow keys to the next one, Enter to open it. On a phone
the drawing scrolls sideways.

These models have their own drawing, to scale:

- **FortiGate** 30G, 40F, 50G, 50G-SFP, 60F, 70F, 70G, 70G-POE, 80F, 80F-POE, 90G, 100F and 120G, and the same models
  with a disk (31G, 51G, 61F, 71F, 71G, 81F, 91G, 101F and 121G).
- **FortiSwitch** 108F, 110G, 124F, 124G and 148F, with and without PoE.

Any other model gets a plain panel with all its ports. The drawings are our own, made from the layout in the public data
sheets; only the FortiGate 40F and the FortiSwitch 124F were tried with a real device. Does a port of yours sit in
the wrong place? Open an issue with the model and the names of its interfaces.

| Option | Default | |
| --- | --- | --- |
| `title` | Network | Empty hides the title. |
| `entry_id` | | Which FortiGate, when you have more than one. |
| `max_items` | 12 | Devices before "Show more". |
| `filter` | online | `online` or `all`: which devices the card starts with. |
| `show_status` | true | Internet, speed, load and firmware at the top. |
| `show_switch` | true | The drawing of the FortiGate and the FortiSwitches with their ports. |

## Messages

Choose the phones (Home Assistant Companion app) in the options. Every message can be turned off.

- **New device**: "Test-iPhone (Apple iPhone) joined Home." It has a **Known** button. The first time the integration
  reads the devices, it takes all of them as known, so you do not get a message for every device you already have.
- **Internet is back**: after an outage of a minute or longer, with how long it was down. (A message cannot reach
  you while the internet is down; the event `network_monitor_internet_down` fires at the start, for your own
  automations.)
- **New FortiOS patch**: once per version, with a button for the release notes.
- **License ends soon**: a number of days before (30 by default), once per end date.

Events for automations: `network_monitor_new_device`, `network_monitor_internet_down`,
`network_monitor_internet_restored`, `network_monitor_firmware_available` and `network_monitor_license_expiring`.

## Installation

1. In HACS, add this repository as a custom repository (type Integration), install **Network Monitor** and restart
   Home Assistant. Or copy `custom_components/network_monitor` to your configuration folder.
2. Prepare the FortiGate (below).
3. **Settings → Devices & services → Add integration → Network Monitor**. Fill in the address of the FortiGate, the
   port of its admin page (443 unless you changed it) and the API key.

### Prepare the FortiGate

Do this in the FortiGate's own admin page. Give the integration a **read-only** account that only Home Assistant can
use:

1. **System → Admin Profiles → Create New.** Give it a name, for example `read-only`, and set every permission to
   **Read** (none to Read/Write).
2. **System → Administrators → Create New → REST API Admin.**
   - Username: for example `home-assistant`.
   - Administrator profile: the read-only profile from step 1.
   - **Trusted Hosts**: the IP address of Home Assistant only, as `/32`. The key then works from no other place.
   - Click OK. The FortiGate shows the API key **once**: copy it straight into Home Assistant.
3. For the device list: turn on **Device detection** on each LAN and VLAN interface (**Network → Interfaces → edit
   → Device detection**). The integration also reads the DHCP leases and the ARP table, so devices without detection
   still appear, with less detail.

The key is kept in Home Assistant's configuration storage and sent only to your FortiGate, in a header (never in the
web address).

### The certificate

Most FortiGates use a certificate that Home Assistant cannot check. When **The FortiGate has a certificate from a
trusted authority** is off (the default), the
integration shows the certificate's SHA-256 fingerprint; compare it with the FortiGate's certificate (**System →
Certificates**) and tick that you trust it. From then on Home Assistant only talks to a FortiGate with exactly that
certificate. When the certificate changes (a new certificate, or someone in between), the integration stops and asks
you to check and trust the new fingerprint.

If your FortiGate has a certificate that Home Assistant trusts (for example from Let's Encrypt), turn that option
on instead.

## Options

| Option | |
| --- | --- |
| Read the internet and the load every | 30 seconds by default (15–300). Devices are read every minute, the interface settings every 10 minutes, firmware and licenses every 6 hours. |
| Phones | Which phones get the messages. |
| A new device joins / The internet is back / A new FortiOS patch | Turn each message on or off. |
| Days before a license ends | 30 by default; 0 turns the message off. |
| Page to open when you tap a message | For example `/lovelace/network`. |

## Actions

| Action | |
| --- | --- |
| `network_monitor.get_overview` | Everything the card shows, as a response. |
| `network_monitor.set_known` | Mark a device (by MAC address) as known, or as new again with `known: false`. |
| `network_monitor.mark_all_known` | Mark every new device as known. |
| `network_monitor.set_name` | Give a device your own name in Home Assistant; empty brings back its own name. |
| `network_monitor.follow` / `unfollow` | Follow a device (at most 25) or stop following it. |
| `network_monitor.refresh` | Read the FortiGate now. |

## Good to know

- The FortiGate keeps devices it has not seen for a while (28 days by default); they show as offline.
- Phones and tablets often use a **private Wi-Fi address** (a different MAC address per network, sometimes changing
  over time). Such a device can show up as new again. The card and the message say when an address is private.
- A device behind a FortiSwitch shows its port when the FortiGate knows it.
- The traffic of a switch port only shows when your FortiOS version tells it (`managed-switch/port-stats`). The traffic
  of the ports of the FortiGate itself always shows.
- A part the FortiGate does not offer (no SD-WAN, no switch, no licenses) is skipped quietly and tried again every 6
  hours.
- **Diagnostics** (Download diagnostics on the integration) hold only the shape of each answer: which keys and types,
  never values. MAC addresses, IP addresses, names, the FortiCare e-mail address and the WAN IP are not in it.

## Development

```sh
python tests/test_models.py          # the plain logic, no Home Assistant needed
pip install -r requirements_test.txt
python -m pytest tests -q            # in a real Home Assistant, against a made-up FortiGate
```

`tests/card-preview.html` shows the card with made-up data: serve the repository folder with any static web server
and open that page.

## License

MIT. See [LICENSE](LICENSE).
