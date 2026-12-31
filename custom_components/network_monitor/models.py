"""The pure part of Network Monitor: turning what FortiOS answers into devices, networks and figures.

Nothing in here talks to Home Assistant or to the FortiGate, so it can be tested on its own. Every reader is
forgiving: a field that is missing or has another shape in this FortiOS version gives None, not an error.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any

_HEX = re.compile(r"[0-9a-f]{12}")
_VERSION = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")
# An ARP entry this many minutes old still counts as online.
ARP_ONLINE_MINUTES = 5
# A last_seen below this is an age in seconds (FortiOS 6.x), above it a Unix time (FortiOS 7.x).
EPOCH_FLOOR = 1_000_000_000


# ---------------------------------------------------------------- small helpers


def norm_mac(value: Any) -> str | None:
    """aa:bb:cc:dd:ee:ff from any way of writing a MAC address; None for no address or an empty one."""
    if not isinstance(value, str):
        return None
    raw = re.sub(r"[^0-9a-f]", "", value.lower())
    if not _HEX.fullmatch(raw) or raw in ("000000000000", "ffffffffffff"):
        return None
    return ":".join(raw[i : i + 2] for i in range(0, 12, 2))


def is_private_mac(mac: str) -> bool:
    """Whether a MAC address is a made-up one (a phone's private Wi-Fi address, for instance)."""
    try:
        return bool(int(mac[1], 16) & 0b10)
    except (ValueError, IndexError):
        return False


def mac_key(mac: str) -> str:
    """The MAC address without colons, for identifiers and push actions."""
    return mac.replace(":", "")


def from_key(key: str) -> str | None:
    """The MAC address back from mac_key."""
    return norm_mac(key)


def parse_version(value: Any) -> tuple[int, int, int] | None:
    """(7, 6, 6) from 'v7.6.6' or '7.6.6 build3652'."""
    if not isinstance(value, str):
        return None
    match = _VERSION.search(value)
    return (int(match[1]), int(match[2]), int(match[3])) if match else None


def version_text(version: tuple[int, int, int] | None) -> str | None:
    """'7.6.6' from (7, 6, 6)."""
    return ".".join(str(part) for part in version) if version else None


def number(value: Any) -> float | None:
    """A number, or None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def text(value: Any) -> str | None:
    """A trimmed string, or None when empty."""
    if value is None or isinstance(value, (dict, list)):
        return None
    value = str(value).strip()
    return value or None


def first(item: Mapping[str, Any], *keys: str) -> Any:
    """The first of these keys that has a value."""
    for key in keys:
        value = item.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def as_list(results: Any) -> list[dict[str, Any]]:
    """The results as a list of dicts, also when FortiOS answered a dict of them."""
    if isinstance(results, list):
        return [item for item in results if isinstance(item, dict)]
    if isinstance(results, dict):
        values = list(results.values())
        if values and all(isinstance(value, dict) for value in values):
            return [{"name": key, **value} for key, value in results.items()]
        flat: list[dict[str, Any]] = []
        for value in values:
            if isinstance(value, list):
                flat.extend(item for item in value if isinstance(item, dict))
        return flat
    return []


def epoch(value: Any, now: float) -> float | None:
    """A last-seen time: a Unix time stays, an age in seconds becomes a time."""
    seconds = number(value)
    if seconds is None or seconds < 0:
        return None
    return seconds if seconds >= EPOCH_FLOOR else now - seconds


def iso(seconds: float | None) -> str | None:
    """A Unix time as ISO 8601 in UTC."""
    if seconds is None:
        return None
    return datetime.fromtimestamp(seconds, tz=timezone.utc).isoformat()


# ---------------------------------------------------------------- networks


@dataclass
class Network:
    """An interface of the FortiGate that devices sit behind: the LAN, a VLAN, the guest network."""

    name: str
    label: str
    role: str | None = None
    vlan: int | None = None
    parent: str | None = None
    kind: str | None = None
    # The interfaces it is made of (an aggregate, such as fortilink), and whether FortiSwitches hang on it.
    members: list[str] = field(default_factory=list)
    fortilink: bool = False


def parse_networks(config: Any) -> dict[str, Network]:
    """The interfaces from cmdb/system/interface, by name."""
    networks: dict[str, Network] = {}
    for item in as_list(config):
        name = text(item.get("name"))
        if not name:
            continue
        vlan = number(item.get("vlanid"))
        networks[name] = Network(
            name=name,
            label=text(item.get("alias")) or text(item.get("description")) or name,
            role=text(item.get("role")),
            vlan=int(vlan) if vlan else None,
            parent=text(item.get("interface")),
            kind=text(item.get("type")),
            members=[member for member in (_member_name(value) for value in _values(item.get("member"))) if member],
            fortilink=text(item.get("fortilink")) == "enable",
        )
    return networks


def _values(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _member_name(value: Any) -> str | None:
    if isinstance(value, dict):
        return text(first(value, "interface-name", "interface_name", "name"))
    return text(value)


def wan_names(networks: Mapping[str, Network], interfaces: Mapping[str, Any]) -> list[str]:
    """The internet interfaces: role wan in the configuration, else the ones named wan…"""
    wans = [name for name, network in networks.items() if network.role == "wan" and name in interfaces]
    if not wans:
        wans = [name for name in interfaces if name.lower().startswith("wan")]
    return sorted(wans)


def network_label(networks: Mapping[str, Network], name: str | None) -> str | None:
    """How a network is called in the card: its alias, else its name."""
    if not name:
        return None
    network = networks.get(name)
    return network.label if network else name


# ---------------------------------------------------------------- devices


@dataclass
class Device:
    """One device on the network, merged from what the FortiGate knows about it."""

    mac: str
    ip: str | None = None
    hostname: str | None = None
    vendor: str | None = None
    kind: str | None = None
    family: str | None = None
    os: str | None = None
    network: str | None = None
    online: bool = False
    last_seen: float | None = None
    since: float | None = None
    switch: str | None = None
    port: str | None = None
    vlan: int | None = None
    reserved: bool = False
    sources: list[str] = field(default_factory=list)

    @property
    def private(self) -> bool:
        """Whether its MAC address is a made-up one."""
        return is_private_mac(self.mac)

    def label(self, names: Mapping[str, str] | None = None) -> str:
        """The name to show: your own name, its host name, what it is, or its MAC address."""
        own = (names or {}).get(self.mac)
        if own:
            return own
        if self.hostname:
            return self.hostname
        what = " ".join(part for part in (self.vendor, self.family or self.kind) if part)
        return what or self.mac


def _add_source(device: Device, source: str) -> None:
    if source not in device.sources:
        device.sources.append(source)


def merge_devices(
    inventory: Iterable[dict[str, Any]] | None,
    dhcp: Iterable[dict[str, Any]] | None,
    arp: Iterable[dict[str, Any]] | None,
    switch_macs: Iterable[dict[str, Any]] | None,
    now: float,
) -> dict[str, Device]:
    """All devices by MAC address.

    The device inventory (user/device/query) knows the most and says whether a device is online. DHCP leases and
    the ARP table add the devices on networks without device detection; a fresh ARP entry also counts as online.
    The FortiSwitch tells on which port a device is.
    """
    devices: dict[str, Device] = {}
    in_inventory: set[str] = set()

    for item in inventory or []:
        mac = norm_mac(item.get("mac"))
        if mac is None or item.get("is_master_device") is False or item.get("is_detected_interface_role_wan"):
            continue
        host = item.get("host") if isinstance(item.get("host"), dict) else {}
        os_info = item.get("os") if isinstance(item.get("os"), dict) else {}
        os_name = text(first(item, "os_name")) or text(os_info.get("name"))
        os_version = text(first(item, "os_version")) or text(os_info.get("version"))
        device = devices.setdefault(mac, Device(mac=mac))
        device.ip = text(first(item, "ipv4_address", "addr", "ip")) or device.ip
        device.hostname = text(first(item, "hostname", "host_name")) or text(host.get("name")) or device.hostname
        device.vendor = text(item.get("hardware_vendor")) or device.vendor
        device.kind = text(item.get("hardware_type")) or device.kind
        device.family = text(item.get("hardware_family")) or device.family
        device.os = " ".join(part for part in (os_name, os_version) if part) or device.os
        device.network = text(first(item, "detected_interface", "interface")) or device.network
        online = item.get("is_online")
        last_seen = epoch(item.get("last_seen"), now)
        if isinstance(online, bool):
            device.online = device.online or online
        elif last_seen is not None:
            device.online = device.online or now - last_seen <= ARP_ONLINE_MINUTES * 60
        if last_seen is not None:
            device.last_seen = max(device.last_seen or 0, last_seen)
        since = epoch(item.get("active_start_time"), now)
        if since:
            device.since = since
        device.switch = text(first(item, "fortiswitch_id", "fortiswitch")) or device.switch
        device.port = text(first(item, "fortiswitch_port_name", "fortiswitch_port")) or device.port
        vlan = number(first(item, "fortiswitch_vlan_id", "vlan_id"))
        if vlan:
            device.vlan = int(vlan)
        _add_source(device, "inventory")
        in_inventory.add(mac)

    for item in dhcp or []:
        mac = norm_mac(item.get("mac"))
        if mac is None:
            continue
        status = text(item.get("status"))
        if status and status not in ("leased", "reserved"):
            continue
        device = devices.setdefault(mac, Device(mac=mac))
        device.ip = device.ip or text(item.get("ip"))
        device.hostname = device.hostname or text(item.get("hostname"))
        device.network = device.network or text(item.get("interface"))
        device.reserved = device.reserved or bool(item.get("reserved"))
        _add_source(device, "dhcp")

    for item in arp or []:
        mac = norm_mac(item.get("mac"))
        if mac is None:
            continue
        device = devices.setdefault(mac, Device(mac=mac))
        device.ip = device.ip or text(item.get("ip"))
        device.network = device.network or text(item.get("interface"))
        age = number(item.get("age"))
        fresh = age is None or age <= ARP_ONLINE_MINUTES
        if mac not in in_inventory and fresh:
            device.online = True
        if fresh:
            seen = now - (age or 0) * 60
            device.last_seen = max(device.last_seen or 0, seen)
        _add_source(device, "arp")

    for item in switch_macs or []:
        mac = norm_mac(item.get("mac"))
        if mac is None or mac not in devices:
            continue
        device = devices[mac]
        device.switch = device.switch or text(first(item, "switch_id", "switch-id", "switch", "serial"))
        device.port = device.port or text(first(item, "port_name", "port", "interface"))
        vlan = number(first(item, "vlan_id", "vlanid", "vlan"))
        if vlan and not device.vlan:
            device.vlan = int(vlan)
        _add_source(device, "switch")

    return devices


def device_row(
    device: Device,
    networks: Mapping[str, Network],
    names: Mapping[str, str],
    known: Mapping[str, Any],
    new: Mapping[str, Any],
    followed: Mapping[str, Any],
) -> dict[str, Any]:
    """A device the way the card gets it."""
    return {
        "mac": device.mac,
        "name": device.label(names),
        "own_name": names.get(device.mac),
        "hostname": device.hostname,
        "ip": device.ip,
        "vendor": device.vendor,
        "type": device.kind,
        "family": device.family,
        "os": device.os,
        "network": device.network,
        "network_label": network_label(networks, device.network),
        "online": device.online,
        "last_seen": iso(device.last_seen),
        "since": iso(device.since),
        "switch": device.switch,
        "port": device.port,
        "vlan": device.vlan,
        "reserved": device.reserved,
        "private": device.private,
        "known": device.mac in known,
        "new": device.mac in new,
        "first_seen": iso(number((new.get(device.mac) or {}).get("first") or known.get(device.mac))),
        "followed": device.mac in followed,
    }


def natural(value: Any) -> list[Any]:
    """A sort key that puts plug-2 before plug-10."""
    return [(0, int(part), "") if part.isdigit() else (1, 0, part) for part in re.split(r"(\d+)", str(value).lower()) if part]


def sort_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """New devices first, then the online ones, then by name."""
    return sorted(rows, key=lambda row: (not row["new"], not row["online"], natural(row["name"])))


# ---------------------------------------------------------------- traffic


@dataclass
class Counter:
    """The byte counters of an interface at a moment."""

    rx: int
    tx: int
    at: float


def read_counters(interfaces: Mapping[str, Any], names: Iterable[str], at: float) -> dict[str, Counter]:
    """The counters of these interfaces."""
    counters: dict[str, Counter] = {}
    for name in names:
        item = interfaces.get(name)
        if not isinstance(item, dict):
            continue
        rx, tx = number(item.get("rx_bytes")), number(item.get("tx_bytes"))
        if rx is not None and tx is not None:
            counters[name] = Counter(int(rx), int(tx), at)
    return counters


def speeds(previous: Mapping[str, Counter], current: Mapping[str, Counter]) -> tuple[float | None, float | None]:
    """Download and upload in Mbit/s over all these interfaces since the previous counters.

    None until there are two readings, and after a counter went back (a restart of the FortiGate).
    """
    down = up = 0.0
    seen = False
    for name, now in current.items():
        before = previous.get(name)
        if before is None:
            continue
        seconds = now.at - before.at
        if seconds <= 0 or now.rx < before.rx or now.tx < before.tx:
            return None, None
        down += (now.rx - before.rx) * 8 / seconds / 1_000_000
        up += (now.tx - before.tx) * 8 / seconds / 1_000_000
        seen = True
    return (round(down, 2), round(up, 2)) if seen else (None, None)


class PortRates:
    """Download and upload of every switch port.

    The FortiGate asks its switches for these counters less often than we ask the FortiGate. While nothing moved, the
    last speeds stay, instead of dropping to zero and jumping up again.
    """

    KEEP_SECONDS = 300

    def __init__(self) -> None:
        """Start without readings."""
        self._last: dict[str, Counter] = {}
        self.rates: dict[str, tuple[float | None, float | None]] = {}

    def update(self, counters: Mapping[str, Counter]) -> dict[str, tuple[float | None, float | None]]:
        """The speeds (received, sent) in Mbit/s by key, after these counters."""
        if not counters:
            return self.rates
        same = counters.keys() == self._last.keys() and all(
            (now.rx, now.tx) == (self._last[key].rx, self._last[key].tx) for key, now in counters.items()
        )
        if same and all(now.at - self._last[key].at < self.KEEP_SECONDS for key, now in counters.items()):
            return self.rates
        self.rates = {key: speeds(self._last, {key: now}) for key, now in counters.items()}
        self._last = dict(counters)
        return self.rates


# ---------------------------------------------------------------- the ports of the FortiGate

# Physical interfaces without a jack.
NOT_PORTS = {"modem", "wwan"}


@dataclass
class GatePort:
    """A network port of the FortiGate itself."""

    name: str
    up: bool
    speed: float | None = None
    network_label: str | None = None
    uplink: bool = False
    errors: float | None = None
    download: float | None = None
    upload: float | None = None


def gate_port_names(networks: Mapping[str, Network], interfaces: Mapping[str, Any]) -> list[str]:
    """The interfaces that are a port on the outside."""
    physical = {name for name, network in networks.items() if network.kind == "physical"} - NOT_PORTS
    return sorted((name for name, item in interfaces.items() if name in physical and isinstance(item, dict)), key=natural)


def _errors(item: Mapping[str, Any]) -> float | None:
    values = [number(first(item, *keys)) for keys in (("rx_errors", "rx-errors"), ("tx_errors", "tx-errors"))]
    values = [value for value in values if value is not None]
    return sum(values) if values else None


def gate_ports(
    networks: Mapping[str, Network],
    interfaces: Mapping[str, Any],
    wans: Iterable[str],
    previous: Mapping[str, Counter],
    current: Mapping[str, Counter],
) -> list[GatePort]:
    """The ports of the FortiGate, with their traffic since the previous counters.

    Download is always the traffic away from the internet: what comes in on a WAN port and goes out on another one.
    """
    parents = {member: network for network in networks.values() for member in network.members}
    wans = set(wans)
    ports: list[GatePort] = []
    for name in gate_port_names(networks, interfaces):
        item, own, parent = interfaces[name], networks[name], parents.get(name)
        up = item.get("link") is True
        received, sent = speeds(previous, {name: current[name]}) if name in current else (None, None)
        label = own.label if own.label != name else parent.label if parent else None
        ports.append(
            GatePort(
                name=name,
                up=up,
                speed=number(item.get("speed")) if up else None,
                network_label=label,
                uplink=own.fortilink or bool(parent and parent.fortilink),
                errors=_errors(item),
                download=received if name in wans else sent,
                upload=sent if name in wans else received,
            )
        )
    return ports


def gate_row(model: str | None, ports: Iterable[GatePort]) -> dict[str, Any]:
    """The FortiGate and its ports the way the card gets them."""
    return {
        "model": model,
        "ports": [
            {
                "name": port.name,
                "up": port.up,
                "speed": port.speed,
                "network_label": port.network_label,
                "uplink": port.uplink,
                "errors": port.errors,
                "download": port.download,
                "upload": port.upload,
            }
            for port in ports
        ],
    }


# ---------------------------------------------------------------- internet


@dataclass
class Internet:
    """Whether the internet works, and how well."""

    up: bool | None = None
    source: str | None = None
    member: str | None = None
    latency: float | None = None
    jitter: float | None = None
    loss: float | None = None
    checks: list[dict[str, Any]] = field(default_factory=list)


def _probes(results: Any, source: str) -> list[dict[str, Any]]:
    """The probes of SD-WAN health checks or link monitors: {check: {interface: {status, latency, ...}}}."""
    probes: list[dict[str, Any]] = []
    if not isinstance(results, dict):
        return probes
    for check, members in results.items():
        if not isinstance(members, dict):
            continue
        for member, values in members.items():
            if not isinstance(values, dict):
                continue
            status = text(values.get("status"))
            if status in (None, "disable", "disabled"):
                continue
            probes.append(
                {
                    "source": source,
                    "check": str(check),
                    "member": str(member),
                    "up": status == "up",
                    "latency": number(values.get("latency")),
                    "jitter": number(values.get("jitter")),
                    "loss": number(values.get("packet_loss")),
                }
            )
    return probes


def internet_status(
    health_check: Any, link_monitor: Any, interfaces: Mapping[str, Any], wans: Iterable[str]
) -> Internet:
    """Internet from the SD-WAN health checks or link monitors; without those, from the link of the WAN port."""
    probes = _probes(health_check, "health_check") + _probes(link_monitor, "link_monitor")
    if probes:
        up = [probe for probe in probes if probe["up"]]
        best = min(up, key=lambda probe: probe["latency"] if probe["latency"] is not None else 1e9) if up else None
        return Internet(
            up=bool(up),
            source=probes[0]["source"],
            member=best["member"] if best else None,
            latency=round(best["latency"], 1) if best and best["latency"] is not None else None,
            jitter=round(best["jitter"], 1) if best and best["jitter"] is not None else None,
            loss=round(best["loss"], 1) if best and best["loss"] is not None else None,
            checks=probes,
        )
    links = [interfaces[name].get("link") for name in wans if isinstance(interfaces.get(name), dict)]
    links = [link for link in links if isinstance(link, bool)]
    if not links:
        return Internet()
    return Internet(up=any(links), source="link")


# ---------------------------------------------------------------- load


def current_usage(resources: Any, key: str) -> float | None:
    """The current value of cpu, mem or session from monitor/system/resource/usage."""
    if not isinstance(resources, dict):
        return None
    value = resources.get(key)
    if isinstance(value, list) and value and isinstance(value[0], dict):
        return number(value[0].get("current"))
    if isinstance(value, dict):
        return number(value.get("current"))
    return number(value)


# ---------------------------------------------------------------- firmware


@dataclass
class Firmware:
    """The FortiOS version that runs, and what FortiGuard offers."""

    installed: str | None
    latest: str | None
    newest: str | None
    checked: bool


def firmware_info(results: Any, running: str | None) -> Firmware:
    """The newest patch of the branch that runs (7.6.x), and the newest version of any branch.

    Moving to another branch is a choice, so only a patch of your own branch counts as an update.
    """
    installed = parse_version(running)
    if not isinstance(results, dict):
        return Firmware(version_text(installed), None, None, False)
    current = results.get("current") if isinstance(results.get("current"), dict) else {}
    installed = parse_version(current.get("version")) or _parts(current) or installed
    offered = [version for version in (_entry_version(item) for item in as_list(results.get("available"))) if version]
    if installed is None:
        return Firmware(None, None, version_text(max(offered)) if offered else None, True)
    branch = [version for version in offered if version[:2] == installed[:2]]
    latest = max([installed, *branch])
    newest = max([installed, *offered])
    return Firmware(version_text(installed), version_text(latest), version_text(newest), True)


def _parts(item: Mapping[str, Any]) -> tuple[int, int, int] | None:
    try:
        return (int(item["major"]), int(item["minor"]), int(item["patch"]))
    except (KeyError, TypeError, ValueError):
        return None


def _entry_version(item: Mapping[str, Any]) -> tuple[int, int, int] | None:
    return parse_version(item.get("version")) or _parts(item)


def release_notes_url(version: str | None) -> str | None:
    """Fortinet's release notes of a FortiOS version."""
    return f"https://docs.fortinet.com/document/fortigate/{version}/fortios-release-notes" if version else None


# ---------------------------------------------------------------- licenses

LICENSE_NAMES = {
    "forticare_hardware": "FortiCare hardware support",
    "forticare_enhanced": "FortiCare support",
    "forticare_comprehensive": "FortiCare support",
    "antivirus": "Antivirus",
    "mobile_malware": "Mobile malware",
    "ips": "IPS",
    "industrial_db": "Industrial database",
    "appctrl": "Application control",
    "web_filtering": "Web filtering",
    "antispam": "Antispam",
    "outbreak_prevention": "Outbreak prevention",
    "botnet_ip": "Botnet IP",
    "botnet_domain": "Botnet domains",
    "iot_detect": "IoT detection",
    "forticloud_sandbox": "Sandbox",
    "blacklisted_certificates": "Malicious certificates",
    "malicious_urls": "Malicious URLs",
    "dlp": "Data leak prevention",
    "security_rating": "Security rating",
    "fortiguard_ai_based_sandbox": "AI-based sandbox",
}


@dataclass
class License:
    """A service with an end date."""

    key: str
    name: str
    status: str
    expires: float


def parse_licenses(results: Any) -> list[License]:
    """The services with an end date from monitor/license/status, the earliest first."""
    found: list[License] = []
    if not isinstance(results, dict):
        return found

    def add(key: str, item: Mapping[str, Any]) -> None:
        expires = number(item.get("expires"))
        status = text(item.get("status"))
        if expires and expires > 0 and status:
            name = LICENSE_NAMES.get(key) or key.replace("_", " ").capitalize()
            found.append(License(key, name, status, expires))

    for key, item in results.items():
        if not isinstance(item, dict):
            continue
        add(key, item)
        support = item.get("support")
        if key == "forticare" and isinstance(support, dict):
            for level, value in support.items():
                if isinstance(value, dict):
                    add(f"forticare_{level}", value)
    return sorted(found, key=lambda item: (item.expires, item.name))


def next_expiry(licenses: Iterable[License], now: float) -> License | None:
    """The licensed service that ends first, from now on."""
    upcoming = [item for item in licenses if item.status == "licensed" and item.expires > now]
    return min(upcoming, key=lambda item: item.expires) if upcoming else None


def expiring(licenses: Iterable[License], now: float, days: int) -> dict[float, list[License]]:
    """The licensed services that end within these days, grouped by their end date."""
    groups: dict[float, list[License]] = {}
    if days <= 0:
        return groups
    for item in licenses:
        if item.status == "licensed" and now < item.expires <= now + days * 86400:
            groups.setdefault(item.expires, []).append(item)
    return groups


def license_message(items: list[License], expires: float, now: float, tz: Any = timezone.utc) -> dict[str, str]:
    """The push message of services that end on the same day."""
    names = sorted({item.name for item in items})
    if len(names) > 3:
        what = f"{', '.join(names[:2])} and {len(names) - 2} more"
    elif len(names) > 1:
        what = f"{', '.join(names[:-1])} and {names[-1]}"
    else:
        what = names[0]
    days = max(0, round((expires - now) / 86400))
    day = datetime.fromtimestamp(expires, tz=tz)
    when = f"{day.day} {day:%b %Y}"
    verb = "expire" if len(names) > 1 else "expires"
    return {
        "title": "License expires soon",
        "message": f"{what} {verb} on {when} (in {days} day{'s' if days != 1 else ''}).",
    }


# ---------------------------------------------------------------- switches


@dataclass
class Port:
    """A port of a FortiSwitch."""

    name: str
    up: bool
    speed: float | None = None
    duplex: str | None = None
    vlan: str | None = None
    uplink: bool = False
    # The uplink goes to another FortiSwitch, not to the FortiGate.
    isl: bool = False
    poe: bool = False
    power: float | None = None
    rx: float | None = None
    tx: float | None = None
    errors: float | None = None


@dataclass
class Switch:
    """A FortiSwitch that the FortiGate manages."""

    id: str
    serial: str | None
    model: str | None
    version: str | None
    connected: bool
    status: str | None
    ports: list[Port] = field(default_factory=list)

    @property
    def ports_up(self) -> int:
        """How many ports have a link."""
        return sum(1 for port in self.ports if port.up)


def _port_key(name: str) -> tuple[int, str]:
    match = re.search(r"(\d+)$", name)
    return (int(match[1]) if match else 10_000, name)


def _is_stat(value: Any) -> bool:
    return isinstance(value, dict) and any(key in value for key in ("rx-bytes", "rx_bytes", "tx-bytes", "tx_bytes"))


def parse_port_stats(results: Any) -> dict[str, dict[str, dict[str, Any]]]:
    """The counters of the switch ports: {switch: {port: counters}}.

    From monitor/switch-controller/managed-switch/port-stats. FortiOS versions differ in how they group the ports, so
    this takes a list or a dict of switches, and a list or a dict of ports. The switch is "" when it is not named.
    """
    found: dict[str, dict[str, dict[str, Any]]] = {}
    for item in as_list(results):
        if _is_stat(item):
            port = text(first(item, "interface", "port_name", "port", "name"))
            if port:
                found.setdefault(text(first(item, "switch-id", "switch_id", "serial")) or "", {})[port] = item
            continue
        switch = text(first(item, "switch-id", "switch_id", "name", "serial")) or ""
        ports = first(item, "port_stats", "ports", "stats")
        if not isinstance(ports, (dict, list)):
            ports = item
        if isinstance(ports, dict):
            stats = {str(name): stat for name, stat in ports.items() if _is_stat(stat)}
        else:
            stats = {
                str(first(stat, "interface", "port_name", "port", "name")): stat for stat in ports if _is_stat(stat)
            }
        for key in {switch, text(item.get("serial")) or switch}:
            if stats:
                found.setdefault(key, {}).update(stats)
    return found


def parse_switches(results: Any, port_stats: Any = None) -> list[Switch]:
    """The managed FortiSwitches from monitor/switch-controller/managed-switch/status, with their port counters."""
    switches: list[Switch] = []
    extra = parse_port_stats(port_stats)
    for item in as_list(results):
        switch_id = text(first(item, "switch-id", "switch_id", "name", "serial"))
        if not switch_id:
            continue
        version = text(item.get("os_version"))
        model = version.split("-v", 1)[0] if version and "-v" in version else None
        stats = item.get("port_stats") if isinstance(item.get("port_stats"), dict) else {}
        stats = {**(extra.get(switch_id) or extra.get(text(item.get("serial")) or "") or {}), **stats}
        ports: list[Port] = []
        for port in item.get("ports") or []:
            if not isinstance(port, dict):
                continue
            name = text(first(port, "interface", "name", "port"))
            if not name:
                continue
            stat = stats.get(name) if isinstance(stats.get(name), dict) else {}
            to_gate = bool(port.get("fortilink_port") or text(port.get("fgt_peer_port_name")))
            to_switch = bool(text(port.get("isl_peer_device_name")))
            ports.append(
                Port(
                    name=name,
                    up=text(port.get("status")) == "up",
                    speed=number(port.get("speed")),
                    duplex=text(port.get("duplex")),
                    vlan=text(port.get("vlan")),
                    uplink=to_gate or to_switch,
                    isl=to_switch and not to_gate,
                    poe=bool(port.get("poe_capable")),
                    power=number(port.get("port_power")),
                    rx=number(first(stat, "rx-bytes", "rx_bytes")),
                    tx=number(first(stat, "tx-bytes", "tx_bytes")),
                    errors=_errors(stat),
                )
            )
        ports.sort(key=lambda port: _port_key(port.name))
        status = text(item.get("status"))
        switches.append(
            Switch(
                id=switch_id,
                serial=text(item.get("serial")),
                model=model,
                version=version,
                connected=(status or "").lower() in ("connected", "up", "online"),
                status=status,
                ports=ports,
            )
        )
    return switches


class Uplinks:
    """Which switch ports are a cable to the FortiGate or to another FortiSwitch.

    FortiOS leaves the neighbour of a port out of many of its answers. So a port that was an uplink stays one while it
    is up, until FortiOS has not called it one for a while.
    """

    KEEP_SECONDS = 3600

    def __init__(self) -> None:
        """Start without uplinks."""
        self._seen: dict[tuple[str, str], tuple[bool, float]] = {}

    def update(self, switches: Iterable[Switch], at: float) -> None:
        """Mark the ports that were an uplink before and that this answer says nothing about."""
        for switch in switches:
            for port in switch.ports:
                key = (switch.id, port.name)
                if port.uplink:
                    self._seen[key] = (port.isl, at)
                elif key in self._seen:
                    isl, seen_at = self._seen[key]
                    if port.up and at - seen_at < self.KEEP_SECONDS:
                        port.uplink, port.isl = True, isl
                    else:
                        del self._seen[key]


def switch_counters(switches: Iterable[Switch], at: float) -> dict[str, Counter]:
    """The counters of all switch ports, by switch/port."""
    return {
        f"{switch.id}/{port.name}": Counter(int(port.rx), int(port.tx), at)
        for switch in switches
        for port in switch.ports
        if port.rx is not None and port.tx is not None
    }


def switch_row(
    switch: Switch,
    devices: Iterable[Device],
    names: Mapping[str, str],
    networks: Mapping[str, Network] | None = None,
    rates: Mapping[str, tuple[float | None, float | None]] | None = None,
) -> dict[str, Any]:
    """A switch the way the card gets it, with on each port its network, its traffic and the devices seen there."""
    networks = networks or {}
    rates = rates or {}

    def traffic(port: Port) -> dict[str, float | None]:
        # Received by the switch is an upload of the device on the port, but a download on the cable to the FortiGate.
        received, sent = rates.get(f"{switch.id}/{port.name}", (None, None))
        inbound = port.uplink and not port.isl
        return {"download": received if inbound else sent, "upload": sent if inbound else received}

    on_port: dict[str, list[dict[str, Any]]] = {}
    for device in devices:
        if device.port and device.switch in (switch.id, switch.serial):
            on_port.setdefault(device.port, []).append(
                {"mac": device.mac, "name": device.label(names), "online": device.online}
            )
    return {
        "id": switch.id,
        "serial": switch.serial,
        "model": switch.model,
        "version": switch.version,
        "connected": switch.connected,
        "status": switch.status,
        "ports_up": switch.ports_up,
        "ports": [
            {
                "name": port.name,
                "up": port.up,
                "speed": port.speed,
                "duplex": port.duplex,
                "vlan": port.vlan,
                "network_label": network_label(networks, port.vlan),
                "vlan_id": networks[port.vlan].vlan if port.vlan in networks else None,
                "uplink": port.uplink,
                "isl": port.isl,
                "poe": port.poe,
                "power": port.power,
                "errors": port.errors,
                **traffic(port),
                "devices": on_port.get(port.name, []),
            }
            for port in switch.ports
        ],
    }


# ---------------------------------------------------------------- messages


def new_device_message(device: Device, networks: Mapping[str, Network], names: Mapping[str, str]) -> dict[str, str]:
    """The push message of a device that is new on the network."""
    name = device.label(names)
    what = " ".join(part for part in (device.vendor, device.family or device.kind) if part)
    where = network_label(networks, device.network)
    parts = [name]
    if what and what != name:
        parts.append(f"({what})")
    sentence = " ".join(parts) + (f" joined {where}." if where else " joined your network.")
    if device.private:
        sentence += " It uses a private Wi-Fi address."
    return {"title": "New device on your network", "message": sentence}


def minutes_text(seconds: float) -> str:
    """12 min, 1 h 5 min."""
    minutes = max(1, round(seconds / 60))
    if minutes < 60:
        return f"{minutes} min"
    hours, rest = divmod(minutes, 60)
    return f"{hours} h {rest} min" if rest else f"{hours} h"


def outage_message(start: datetime, end: datetime) -> dict[str, str]:
    """The push message after an outage; the times in the time zone they were given in."""
    seconds = (end - start).total_seconds()
    span = f"{start:%H:%M}–{end:%H:%M}" if start.date() == end.date() else f"{start:%d %b %H:%M}–{end:%d %b %H:%M}"
    return {"title": "Internet is back", "message": f"The internet was down for {minutes_text(seconds)} ({span})."}


def firmware_message(firmware: Firmware) -> dict[str, str]:
    """The push message of a new FortiOS patch."""
    return {
        "title": f"FortiOS {firmware.latest} is available",
        "message": f"Your FortiGate runs {firmware.installed}. Read the release notes, then update it yourself.",
    }


# ---------------------------------------------------------------- diagnostics


_ADDRESS_KEY = re.compile(r"^([0-9a-f]{2}[:-]){5}[0-9a-f]{2}$|^\d{1,3}(\.\d{1,3}){3}$|@", re.IGNORECASE)
_SERIAL_KEY = re.compile(r"^(?=.*\d)[A-Z0-9]{12,}$")


def _shape_key(key: str) -> str:
    if _ADDRESS_KEY.search(key):
        return "<address>"
    return "<serial>" if _SERIAL_KEY.match(key) else key


def shape(value: Any, depth: int = 0) -> Any:
    """The shape of an answer without its values: keys and types only, one item of each list.

    Keys that are an address (a MAC, an IP, an e-mail address) or a serial number are replaced, so a shape holds
    nothing personal.
    """
    if depth > 6:
        return "…"
    if isinstance(value, dict):
        if len(value) > 40:
            return {"(keys)": len(value), "<key>": shape(next(iter(value.values())), depth + 1)}
        return {_shape_key(str(key)): shape(item, depth + 1) for key, item in value.items()}
    if isinstance(value, list):
        return [len(value), shape(value[0], depth + 1)] if value else [0]
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "str" if value else "str(empty)"
    return "null" if value is None else type(value).__name__
