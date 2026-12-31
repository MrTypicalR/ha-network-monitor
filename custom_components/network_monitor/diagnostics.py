"""Diagnostics: what could be read and in what shape, without addresses, names, keys or serial numbers.

The shapes hold only field names and types, so a diagnostics file shows how this FortiOS version answers without
showing anything about the devices on your network.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from homeassistant.const import CONF_API_KEY, CONF_HOST
from homeassistant.core import HomeAssistant

from .const import CONF_FINGERPRINT, CONF_FOLLOWED, CONF_NOTIFICATIONS, CONF_SCAN_INTERVAL
from .coordinator import NetworkConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: NetworkConfigEntry) -> dict[str, Any]:
    """The diagnostics of one FortiGate."""
    coordinator = entry.runtime_data
    data = coordinator.data
    connection = {
        key: ("**redacted**" if key in (CONF_API_KEY, CONF_HOST, CONF_FINGERPRINT) else value)
        for key, value in entry.data.items()
    }
    notifications = dict(entry.options.get(CONF_NOTIFICATIONS) or {})
    notifications["notify_devices"] = len(notifications.get("notify_devices") or [])
    result: dict[str, Any] = {
        "connection": connection,
        "options": {
            CONF_SCAN_INTERVAL: entry.options.get(CONF_SCAN_INTERVAL),
            "followed": len(entry.options.get(CONF_FOLLOWED) or {}),
            CONF_NOTIFICATIONS: notifications,
        },
        "parts": {
            part: {
                "read_at": coordinator._read_at.get(part).isoformat() if coordinator._read_at.get(part) else None,  # noqa: SLF001
                "path": coordinator._paths.get(part),  # noqa: SLF001
                "error": coordinator.errors.get(part),
            }
            for part in sorted({*coordinator.shapes, *coordinator.errors})
        },
        "shapes": coordinator.shapes,
    }
    if data is not None:
        watch = coordinator.watch
        result["fortigate"] = {"model": data.model, "version": data.version, "build": data.build}
        result["counts"] = {
            "devices": len(data.devices),
            "online": sum(1 for device in data.devices.values() if device.online),
            "private_addresses": sum(1 for device in data.devices.values() if device.private),
            "with_switch_port": sum(1 for device in data.devices.values() if device.port),
            "networks": len(data.networks),
            "wan": len(data.wans),
            "switches": len(data.switches),
            "switch_ports": sum(len(switch.ports) for switch in data.switches),
            "switch_ports_with_traffic": sum(1 for rate in data.port_rates.values() if rate[0] is not None),
            "fortigate_ports": len(data.gate_ports),
            "licenses": len(data.licenses),
            "known": len(watch.known) if watch else None,
            "new": len(watch.new) if watch else None,
            "own_names": len(watch.names) if watch else None,
            "outages": len(watch.outages) if watch else None,
        }
        result["sources"] = dict(
            Counter("+".join(sorted(device.sources)) for device in data.devices.values()).most_common()
        )
        result["internet"] = {
            "up": data.internet.up,
            "checked_by": data.internet.source,
            "probes": len(data.internet.checks),
            "has_latency": data.internet.latency is not None,
            "speeds": data.download is not None,
        }
        result["firmware"] = {
            "installed": data.firmware.installed,
            "latest": data.firmware.latest,
            "newest": data.firmware.newest,
            "checked": data.firmware.checked,
        }
        result["license_statuses"] = dict(Counter(item.status for item in data.licenses))
    return result
