"""Actions: the overview for the card, known and new devices, your own names, following a device, refresh.

All of them act in Home Assistant only. Nothing is ever changed on the FortiGate.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import CONF_FOLLOWED, DOMAIN, MAX_FOLLOWED
from .coordinator import NetworkConfigEntry, NetworkCoordinator
from .models import device_row, gate_row, iso, norm_mac, release_notes_url, sort_rows, switch_row

ATTR_ENTRY_ID = "entry_id"
ATTR_MAC = "mac"
ATTR_KNOWN = "known"
ATTR_NAME = "name"

ENTRY_SCHEMA = vol.Schema({vol.Optional(ATTR_ENTRY_ID): cv.string})
MAC_SCHEMA = vol.Schema({vol.Optional(ATTR_ENTRY_ID): cv.string, vol.Required(ATTR_MAC): cv.string})
KNOWN_SCHEMA = MAC_SCHEMA.extend({vol.Optional(ATTR_KNOWN, default=True): cv.boolean})
NAME_SCHEMA = MAC_SCHEMA.extend({vol.Optional(ATTR_NAME, default=""): vol.Any(None, cv.string)})
FOLLOW_SCHEMA = MAC_SCHEMA.extend({vol.Optional(ATTR_NAME): cv.string})


def _loaded(hass: HomeAssistant) -> list[NetworkConfigEntry]:
    return [entry for entry in hass.config_entries.async_entries(DOMAIN) if entry.state is ConfigEntryState.LOADED]


def _entry(hass: HomeAssistant, call: ServiceCall, mac: str | None = None) -> NetworkConfigEntry:
    """The FortiGate the action is for: the one asked, the one that knows the device, or the only one."""
    entries = _loaded(hass)
    wanted = call.data.get(ATTR_ENTRY_ID)
    if wanted:
        for entry in entries:
            if entry.entry_id == wanted:
                return entry
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="entry_not_found")
    if not entries:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
    if mac:
        for entry in entries:
            coordinator = entry.runtime_data
            if (coordinator.data and mac in coordinator.data.devices) or mac in coordinator.followed:
                return entry
    return entries[0]


def _mac(call: ServiceCall) -> str:
    mac = norm_mac(call.data.get(ATTR_MAC))
    if mac is None:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="bad_mac")
    return mac


def overview(coordinator: NetworkCoordinator) -> dict[str, Any]:
    """Everything the card shows."""
    entry = coordinator.config_entry
    data = coordinator.data
    watch = coordinator.watch
    if data is None or watch is None:
        return {"entry_id": entry.entry_id, "title": entry.title, "ready": False}
    rows = sort_rows(
        [
            device_row(device, data.networks, watch.names, watch.known, watch.new, coordinator.followed)
            for device in data.devices.values()
        ]
    )
    networks: dict[str, dict[str, Any]] = {}
    for row in rows:
        name = row["network"] or ""
        network = data.networks.get(name)
        item = networks.setdefault(
            name,
            {
                "name": name,
                "label": row["network_label"] or name or "?",
                "role": network.role if network else None,
                "vlan": network.vlan if network else None,
                "online": 0,
                "total": 0,
            },
        )
        item["total"] += 1
        item["online"] += 1 if row["online"] else 0
    last = watch.outages[-1] if watch.outages else None
    return {
        "entry_id": entry.entry_id,
        "title": entry.title,
        "ready": True,
        "updated": data.updated.isoformat() if data.updated else None,
        "devices_read": data.devices_read,
        "hostname": data.hostname,
        "model": data.model,
        "version": data.version,
        "firmware": {
            "installed": data.firmware.installed or data.version,
            "latest": data.firmware.latest,
            "newest": data.firmware.newest,
            "checked": data.firmware.checked,
            "release_notes": release_notes_url(data.firmware.latest),
        },
        "internet": {
            "up": data.internet.up,
            "checked_by": data.internet.source,
            "latency": data.internet.latency,
            "jitter": data.internet.jitter,
            "loss": data.internet.loss,
            "down_since": iso(watch.outage_start),
        },
        "download": data.download,
        "upload": data.upload,
        "cpu": data.cpu,
        "memory": data.memory,
        "sessions": data.sessions,
        "last_outage": last,
        "networks": sorted(networks.values(), key=lambda item: (-item["total"], item["label"].lower())),
        "devices": rows,
        "online": sum(1 for row in rows if row["online"]),
        "new": sum(1 for row in rows if row["new"]),
        "followed": len(coordinator.followed),
        "followed_max": MAX_FOLLOWED,
        "gate": gate_row(data.model, data.gate_ports),
        "switches": [
            switch_row(switch, data.devices.values(), watch.names, data.networks, data.port_rates)
            for switch in data.switches
        ],
    }


def _save_followed(hass: HomeAssistant, entry: NetworkConfigEntry, followed: dict[str, str]) -> None:
    """Keep the followed devices in the options and reload, so their entities come or go."""
    hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_FOLLOWED: followed})
    hass.config_entries.async_schedule_reload(entry.entry_id)


def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""

    async def get_overview(call: ServiceCall) -> ServiceResponse:
        return overview(_entry(hass, call).runtime_data)

    async def set_known(call: ServiceCall) -> None:
        mac = _mac(call)
        watch = _entry(hass, call, mac).runtime_data.watch
        if watch is not None:
            await watch.async_set_known(mac, bool(call.data[ATTR_KNOWN]))

    async def mark_all_known(call: ServiceCall) -> ServiceResponse:
        watch = _entry(hass, call).runtime_data.watch
        return {"marked": await watch.async_mark_all_known() if watch else 0}

    async def set_name(call: ServiceCall) -> None:
        mac = _mac(call)
        entry = _entry(hass, call, mac)
        coordinator = entry.runtime_data
        name = str(call.data.get(ATTR_NAME) or "").strip()
        if coordinator.watch is not None:
            await coordinator.watch.async_set_name(mac, name)
        if mac in coordinator.followed:
            followed = dict(coordinator.followed)
            device = coordinator.data.devices.get(mac) if coordinator.data else None
            followed[mac] = name or (device.label() if device else mac)
            _save_followed(hass, entry, followed)

    async def follow(call: ServiceCall) -> None:
        mac = _mac(call)
        entry = _entry(hass, call, mac)
        coordinator = entry.runtime_data
        followed = dict(coordinator.followed)
        if mac not in followed and len(followed) >= MAX_FOLLOWED:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="too_many", translation_placeholders={"max": str(MAX_FOLLOWED)}
            )
        device = coordinator.data.devices.get(mac) if coordinator.data else None
        names = coordinator.watch.names if coordinator.watch else {}
        name = str(call.data.get(ATTR_NAME) or "").strip() or (device.label(names) if device else mac)
        if followed.get(mac) == name:
            return
        followed[mac] = name
        _save_followed(hass, entry, followed)

    async def unfollow(call: ServiceCall) -> None:
        mac = _mac(call)
        entry = _entry(hass, call, mac)
        followed = dict(entry.runtime_data.followed)
        if followed.pop(mac, None) is not None:
            _save_followed(hass, entry, followed)

    async def refresh(call: ServiceCall) -> None:
        entries = [_entry(hass, call)] if call.data.get(ATTR_ENTRY_ID) else _loaded(hass)
        for entry in entries:
            await entry.runtime_data.async_request_refresh()

    hass.services.async_register(
        DOMAIN, "get_overview", get_overview, schema=ENTRY_SCHEMA, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(DOMAIN, "set_known", set_known, schema=KNOWN_SCHEMA)
    hass.services.async_register(
        DOMAIN, "mark_all_known", mark_all_known, schema=ENTRY_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, "set_name", set_name, schema=NAME_SCHEMA)
    hass.services.async_register(DOMAIN, "follow", follow, schema=FOLLOW_SCHEMA)
    hass.services.async_register(DOMAIN, "unfollow", unfollow, schema=MAC_SCHEMA)
    hass.services.async_register(DOMAIN, "refresh", refresh, schema=ENTRY_SCHEMA)
