"""Reads the FortiGate.

The fast part (load, internet, traffic, the FortiSwitches) is read every scan interval, the devices every minute,
the interface configuration every ten minutes and the firmware and licenses every six hours. A part that this
FortiGate does not have (no SD-WAN, no FortiSwitch) is skipped and tried again after six hours.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
import time
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    FortiOSAuthError,
    FortiOSCertificateError,
    FortiOSClient,
    FortiOSError,
    FortiOSNotFound,
    FortiOSPermissionError,
)
from .const import (
    CONF_FOLLOWED,
    CONF_SCAN_INTERVAL,
    CONFIG_EVERY,
    DEFAULT_SCAN_INTERVAL,
    DEVICES_EVERY,
    DOMAIN,
    RETRY_MISSING_EVERY,
    SLOW_EVERY,
)
from .models import (
    Counter,
    Device,
    Firmware,
    GatePort,
    Internet,
    License,
    Network,
    PortRates,
    Switch,
    Uplinks,
    as_list,
    current_usage,
    firmware_info,
    gate_port_names,
    gate_ports,
    internet_status,
    merge_devices,
    norm_mac,
    parse_licenses,
    parse_networks,
    parse_switches,
    parse_version,
    read_counters,
    shape,
    speeds,
    switch_counters,
    text,
    version_text,
    wan_names,
)

if TYPE_CHECKING:
    from .watch import Watch

_LOGGER = logging.getLogger(__name__)

type NetworkConfigEntry = ConfigEntry[NetworkCoordinator]

# Every part: the paths to try (older FortiOS versions use the later ones) and the query.
ENDPOINTS: dict[str, tuple[tuple[str, ...], dict[str, str] | None]] = {
    "resources": (("monitor/system/resource/usage",), {"interval": "1-min", "scope": "global"}),
    "interfaces": (("monitor/system/interface", "monitor/system/interface/select"), {"include_vlan": "true"}),
    "health_check": (("monitor/virtual-wan/health-check",), None),
    "link_monitor": (("monitor/system/link-monitor",), None),
    "switches": (("monitor/switch-controller/managed-switch/status",), {"port_stats": "true", "poe": "true"}),
    # The traffic of every switch port; FortiOS 7.x keeps it apart from the status.
    "port_stats": (("monitor/switch-controller/managed-switch/port-stats",), None),
    "inventory": (("monitor/user/device/query", "monitor/user/device"), None),
    "dhcp": (("monitor/system/dhcp",), None),
    "arp": (("monitor/network/arp",), None),
    "switch_macs": (("monitor/switch-controller/detected-device",), None),
    "config": (
        ("cmdb/system/interface",),
        {"format": "name|alias|role|type|vlanid|interface|description|member|fortilink"},
    ),
    "firmware": (("monitor/system/firmware",), None),
    "licenses": (("monitor/license/status", "monitor/license/status/select"), None),
}
FAST = ("resources", "interfaces", "health_check", "link_monitor", "switches", "port_stats")
DEVICES = ("inventory", "dhcp", "arp", "switch_macs")
CONFIG = ("config",)
SLOW = ("firmware", "licenses")
# Parts whose absence is normal (no SD-WAN, no FortiSwitch): no warning in the log.
QUIET = {"health_check", "link_monitor", "switches", "port_stats", "switch_macs", "inventory", "firmware", "licenses"}


@dataclass
class NetworkData:
    """Everything one round read, with the slower parts as last read."""

    hostname: str | None
    model: str | None
    serial: str
    version: str | None
    build: int | None
    cpu: float | None = None
    memory: float | None = None
    sessions: float | None = None
    internet: Internet = field(default_factory=Internet)
    download: float | None = None
    upload: float | None = None
    wans: list[str] = field(default_factory=list)
    networks: dict[str, Network] = field(default_factory=dict)
    devices: dict[str, Device] = field(default_factory=dict)
    devices_read: bool = False
    devices_fresh: bool = False
    gate_ports: list[GatePort] = field(default_factory=list)
    switches: list[Switch] = field(default_factory=list)
    port_rates: dict[str, tuple[float | None, float | None]] = field(default_factory=dict)
    switches_read: bool = False
    firmware: Firmware = field(default_factory=lambda: Firmware(None, None, None, False))
    licenses: list[License] = field(default_factory=list)
    licenses_read: bool = False
    updated: datetime | None = None


def followed_options(entry: ConfigEntry) -> dict[str, str]:
    """The devices you follow: MAC address -> name."""
    followed = entry.options.get(CONF_FOLLOWED) or {}
    result: dict[str, str] = {}
    if isinstance(followed, dict):
        for mac, name in followed.items():
            clean = norm_mac(mac)
            if clean:
                result[clean] = str(name or clean)
    return result


def model_name(status: dict[str, Any]) -> str | None:
    """FortiGate 40F from model_name and model_number."""
    name, number = text(status.get("model_name")), text(status.get("model_number"))
    if name and number:
        return f"{name} {number}"
    return name or text(status.get("model"))


class NetworkCoordinator(DataUpdateCoordinator[NetworkData]):
    """Reads one FortiGate."""

    config_entry: NetworkConfigEntry

    def __init__(self, hass: HomeAssistant, entry: NetworkConfigEntry, client: FortiOSClient) -> None:
        """Set the scan interval from the options."""
        try:
            seconds = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
        except (TypeError, ValueError):
            seconds = DEFAULT_SCAN_INTERVAL
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(seconds=seconds))
        self.client = client
        self.watch: Watch | None = None
        # The device registry ID of the FortiGate, set when the entry is set up.
        self.hub_device_id: str | None = None
        self.followed = followed_options(entry)
        self._cache: dict[str, Any] = {}
        self._read_at: dict[str, datetime] = {}
        self._missing: dict[str, datetime] = {}
        self._paths: dict[str, str] = {}
        self._warned: set[str] = set()
        self._counters: dict[str, Counter] = {}
        self._port_rates = PortRates()
        self._uplinks = Uplinks()
        # For the diagnostics: the shape of every answer (no values) and why a part could not be read.
        self.shapes: dict[str, Any] = {}
        self.errors: dict[str, str] = {}

    @property
    def url(self) -> str:
        """The FortiGate's own pages."""
        return self.client.url

    def _due(self, part: str, every: timedelta, now: datetime) -> bool:
        last = self._read_at.get(part)
        return last is None or now - last >= every

    async def _read(self, part: str, now: datetime) -> tuple[bool, Any]:
        """Read one part: (read, results). Not read when it is missing, not allowed or failed."""
        paths, params = ENDPOINTS[part]
        missing_since = self._missing.get(part)
        if missing_since is not None and now - missing_since < RETRY_MISSING_EVERY:
            return False, None
        for path in [self._paths[part]] if part in self._paths else paths:
            try:
                reply = await self.client.get(path, params)
            except FortiOSNotFound:
                continue
            except (FortiOSAuthError, FortiOSCertificateError):
                raise
            except FortiOSPermissionError as err:
                self.errors[part] = "The admin profile of the API key may not read this"
                if part not in self._warned:
                    self._warned.add(part)
                    _LOGGER.warning("%s; give the REST API admin read access to it", err)
                return False, None
            except FortiOSError as err:
                self.errors[part] = str(err)
                if part not in self._warned and part not in QUIET:
                    self._warned.add(part)
                    _LOGGER.warning("Could not read %s: %s", part, err)
                else:
                    _LOGGER.debug("Could not read %s: %s", part, err)
                return False, None
            self._paths[part] = path
            self._missing.pop(part, None)
            self.errors.pop(part, None)
            self._warned.discard(part)
            results = reply.results
            if part == "port_stats" and isinstance(results, dict):
                results = list(results.values())  # The keys can be the names you gave your switches.
            self.shapes[part] = {"path": path, "results": shape(results), "meta": reply.meta}
            self._cache[part] = reply.results
            self._read_at[part] = now
            return True, reply.results
        self._paths.pop(part, None)
        self._missing[part] = now
        self.errors[part] = "Not on this FortiGate"
        self._cache.pop(part, None)
        return False, None

    async def _async_update_data(self) -> NetworkData:
        now = dt_util.utcnow()
        try:
            status_reply = await self.client.get("monitor/system/status")
        except FortiOSAuthError as err:
            raise ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="auth_failed") from err
        except FortiOSCertificateError as err:
            raise ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="certificate_changed") from err
        except FortiOSError as err:
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="unreachable") from err

        parts = list(FAST)
        if self._due("devices", DEVICES_EVERY, now):
            parts.extend(DEVICES)
        if self._due("config", CONFIG_EVERY, now) or "config" not in self._cache:
            parts.extend(CONFIG)
        if self._due("slow", SLOW_EVERY, now):
            parts.extend(SLOW)
        try:
            answers = await asyncio.gather(*(self._read(part, now) for part in parts))
        except FortiOSAuthError as err:
            raise ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="auth_failed") from err
        except FortiOSCertificateError as err:
            raise ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="certificate_changed") from err
        read = {part: answer for part, answer in zip(parts, answers, strict=True)}
        if any(part in read for part in DEVICES):
            self._read_at["devices"] = now
        if "firmware" in read:
            self._read_at["slow"] = now
        return self._build(status_reply, read, now)

    def _build(self, status_reply: Any, read: dict[str, tuple[bool, Any]], now: datetime) -> NetworkData:
        status = status_reply.results if isinstance(status_reply.results, dict) else {}
        cache = self._cache
        version = version_text(parse_version(status_reply.version))
        data = NetworkData(
            hostname=text(status.get("hostname")),
            model=model_name(status),
            serial=status_reply.serial or self.config_entry.unique_id or self.config_entry.entry_id,
            version=version,
            build=status_reply.build,
            updated=now,
        )
        resources = cache.get("resources") if read.get("resources", (False,))[0] else None
        data.cpu = current_usage(resources, "cpu")
        data.memory = current_usage(resources, "mem")
        data.sessions = current_usage(resources, "session")

        data.networks = parse_networks(cache.get("config"))
        interfaces_read, interfaces = read.get("interfaces", (False, None))
        interfaces = interfaces if interfaces_read and isinstance(interfaces, dict) else {}
        if interfaces and not all(isinstance(value, dict) for value in interfaces.values()):
            interfaces = {item["name"]: item for item in as_list(interfaces) if item.get("name")}
        data.wans = wan_names(data.networks, interfaces)
        data.internet = internet_status(
            cache.get("health_check") if read.get("health_check", (False,))[0] else None,
            cache.get("link_monitor") if read.get("link_monitor", (False,))[0] else None,
            interfaces,
            data.wans,
        )
        at = time.monotonic()
        counters = read_counters(interfaces, {*data.wans, *gate_port_names(data.networks, interfaces)}, at)
        internet = {name: counter for name, counter in counters.items() if name in data.wans}
        data.download, data.upload = speeds(self._counters, internet)
        data.gate_ports = gate_ports(data.networks, interfaces, data.wans, self._counters, counters)
        if counters:
            self._counters = counters

        data.devices_fresh = any(read.get(part, (False,))[0] for part in ("inventory", "dhcp", "arp"))
        data.devices_read = data.devices_fresh or any(part in cache for part in ("inventory", "dhcp", "arp"))
        data.devices = merge_devices(
            as_list(cache.get("inventory")),
            as_list(cache.get("dhcp")),
            as_list(cache.get("arp")),
            as_list(cache.get("switch_macs")),
            now.timestamp(),
        )
        data.switches_read = read.get("switches", (False,))[0]
        port_stats = cache.get("port_stats") if read.get("port_stats", (False,))[0] else None
        data.switches = parse_switches(cache.get("switches"), port_stats) if data.switches_read else []
        self._uplinks.update(data.switches, at)
        data.port_rates = self._port_rates.update(switch_counters(data.switches, at))
        data.firmware = firmware_info(cache.get("firmware"), status_reply.version)
        data.licenses = parse_licenses(cache.get("licenses"))
        data.licenses_read = "licenses" in cache
        return data
