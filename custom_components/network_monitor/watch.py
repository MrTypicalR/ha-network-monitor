"""What Network Monitor remembers, and the messages it sends.

- Devices: the first time the devices are read, every device there is "known". A device that shows up after that
  is "new": the event network_monitor_new_device fires and, when chosen, a push message with a Known button goes
  to your phones. It stays new until you mark it as known (in the card, in the push or with set_known).
- Internet: when the internet goes down the event network_monitor_internet_down fires; when it is back after at
  least a minute, network_monitor_internet_restored fires and a push tells how long it was down. During an
  outage a push cannot reach your phone, so it comes afterwards.
- Firmware: a new FortiOS patch of the branch that runs gives one push per version.
- Licenses: a licensed service that ends within the chosen days gives one push per end date.

The names you give devices are kept here too. Nothing is sent anywhere but to your own phones.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
import logging
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify

from .const import (
    CONF_LICENSE_DAYS,
    CONF_NOTIFICATIONS,
    CONF_NOTIFY_DEVICES,
    CONF_NOTIFY_FIRMWARE,
    CONF_NOTIFY_INTERNET,
    CONF_NOTIFY_NEW_DEVICE,
    CONF_NOTIFY_PATH,
    DEFAULT_LICENSE_DAYS,
    DOMAIN,
    EVENT_FIRMWARE,
    EVENT_INTERNET_DOWN,
    EVENT_INTERNET_RESTORED,
    EVENT_LICENSE,
    EVENT_NEW_DEVICE,
    FORGET_NEW_AFTER,
    KEEP_OUTAGES,
    MIN_OUTAGE,
    PUSH_KNOWN,
)
from .coordinator import NetworkCoordinator, NetworkData
from .models import (
    Device,
    expiring,
    firmware_message,
    from_key,
    iso,
    license_message,
    mac_key,
    network_label,
    new_device_message,
    norm_mac,
    number,
    outage_message,
    release_notes_url,
)

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1


def watch_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """The store of one FortiGate. One per entry, so a reload right after a change reads what is not on disk yet."""
    stores: dict[str, Store[dict[str, Any]]] = hass.data.setdefault(f"{DOMAIN}_stores", {})
    if entry_id not in stores:
        stores[entry_id] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")
    return stores[entry_id]


def notification_options(options: dict[str, Any]) -> dict[str, Any]:
    """The notification options; they live in a folded section of the options form."""
    section = options.get(CONF_NOTIFICATIONS)
    return dict(section) if isinstance(section, dict) else {}


def notify_services(hass: HomeAssistant, device_ids: Iterable[str]) -> list[str]:
    """The notify services (mobile_app_...) of the chosen phones."""
    registry = dr.async_get(hass)
    services: list[str] = []
    for device_id in device_ids:
        device = registry.async_get(device_id)
        if device is None:
            continue
        # Since Home Assistant 2026.12 a device has one config entry; older versions only know the set.
        entry_ids = [device.config_entry_id] if getattr(device, "config_entry_id", None) else device.config_entries
        for entry_id in entry_ids:
            entry = hass.config_entries.async_get_entry(entry_id)
            if entry is None or entry.domain != "mobile_app":
                continue
            service = f"mobile_app_{slugify(str(entry.data.get('device_name') or device.name or ''))}"
            if not hass.services.has_service("notify", service):
                _LOGGER.warning("The phone %s has no notify service %s", device.name, service)
            elif service not in services:
                services.append(service)
    return services


class Watch:
    """Known and new devices, outages, firmware and licenses of one FortiGate."""

    def __init__(self, hass: HomeAssistant, coordinator: NetworkCoordinator) -> None:
        """Read the options."""
        self.hass = hass
        self.coordinator = coordinator
        entry = coordinator.config_entry
        notify = notification_options(dict(entry.options))
        self.device_ids: list[str] = list(notify.get(CONF_NOTIFY_DEVICES) or [])
        self.push_new = bool(notify.get(CONF_NOTIFY_NEW_DEVICE, True))
        self.push_internet = bool(notify.get(CONF_NOTIFY_INTERNET, True))
        self.push_firmware = bool(notify.get(CONF_NOTIFY_FIRMWARE, True))
        try:
            self.license_days = int(notify.get(CONF_LICENSE_DAYS, DEFAULT_LICENSE_DAYS))
        except (TypeError, ValueError):
            self.license_days = DEFAULT_LICENSE_DAYS
        self.open_path = str(notify.get(CONF_NOTIFY_PATH) or "").strip()
        self._store = watch_store(hass, entry.entry_id)
        self.known: dict[str, float] = {}
        self.new: dict[str, dict[str, float]] = {}
        self.names: dict[str, str] = {}
        self.baseline = False
        self.outage_start: float | None = None
        self.outages: list[dict[str, Any]] = []
        self.firmware_told: str | None = None
        self.licenses_told: set[str] = set()

    # ------------------------------------------------------------ setup and storage

    async def async_setup(self) -> list[CALLBACK_TYPE]:
        """Load what was remembered and start watching; returns what stops it."""
        # A copy: the store hands out the data it is about to write.
        stored = dict(await self._store.async_load() or {})
        self.known = {mac: float(ts) for key, ts in (stored.get("known") or {}).items() if (mac := norm_mac(key))
                      and number(ts) is not None}
        self.new = {
            mac: {"first": float(info.get("first", 0)), "last": float(info.get("last", 0))}
            for key, info in (stored.get("new") or {}).items()
            if (mac := norm_mac(key)) and isinstance(info, dict) and mac not in self.known
        }
        self.names = {mac: str(name) for key, name in (stored.get("names") or {}).items() if (mac := norm_mac(key))
                      and name}
        self.baseline = bool(stored.get("baseline"))
        self.outage_start = number(stored.get("outage_start"))
        self.outages = [item for item in stored.get("outages") or [] if isinstance(item, dict)][-KEEP_OUTAGES:]
        self.firmware_told = stored.get("firmware_told") or None
        self.licenses_told = {str(item) for item in stored.get("licenses_told") or []}
        stop = [
            self.coordinator.async_add_listener(self._async_updated),
            self.hass.bus.async_listen("mobile_app_notification_action", self._async_push_action),
        ]
        self._async_updated()
        return stop

    def _save(self) -> None:
        self._store.async_delay_save(self._to_store, 5)

    def _to_store(self) -> dict[str, Any]:
        return {
            "known": dict(sorted(self.known.items())),
            "new": dict(sorted(self.new.items())),
            "names": dict(sorted(self.names.items())),
            "baseline": self.baseline,
            "outage_start": self.outage_start,
            "outages": self.outages[-KEEP_OUTAGES:],
            "firmware_told": self.firmware_told,
            "licenses_told": sorted(self.licenses_told),
        }

    # ------------------------------------------------------------ what you change

    async def async_set_known(self, mac: str, known: bool = True) -> None:
        """Mark a device as known, or as new again (without a push)."""
        now = dt_util.utcnow().timestamp()
        if known:
            info = self.new.pop(mac, None)
            self.known.setdefault(mac, info["first"] if info else now)
        else:
            first = self.known.pop(mac, now)
            self.new.setdefault(mac, {"first": first, "last": now})
        self._save()
        self.coordinator.async_update_listeners()

    async def async_set_name(self, mac: str, name: str | None) -> None:
        """Give a device your own name; an empty name takes it away."""
        name = (name or "").strip()
        if name:
            self.names[mac] = name[:64]
        else:
            self.names.pop(mac, None)
        self._save()
        self.coordinator.async_update_listeners()

    async def async_mark_all_known(self) -> int:
        """Mark every new device as known; returns how many."""
        count = len(self.new)
        for mac in list(self.new):
            info = self.new.pop(mac)
            self.known.setdefault(mac, info["first"])
        if count:
            self._save()
            self.coordinator.async_update_listeners()
        return count

    # ------------------------------------------------------------ watching

    @callback
    def _async_updated(self) -> None:
        coordinator = self.coordinator
        data = coordinator.data
        if data is None or not coordinator.last_update_success:
            return
        now = dt_util.utcnow()
        changed = self._check_devices(data, now.timestamp())
        changed = self._check_internet(data, now) or changed
        changed = self._check_firmware(data) or changed
        changed = self._check_licenses(data, now.timestamp()) or changed
        if changed:
            self._save()

    def _check_devices(self, data: NetworkData, now: float) -> bool:
        if not data.devices_fresh or not data.devices:
            return False
        if not self.baseline:
            for mac in data.devices:
                self.known.setdefault(mac, now)
            self.baseline = True
            return True
        changed = False
        for mac, device in data.devices.items():
            if mac in self.known:
                continue
            info = self.new.get(mac)
            if info is not None:
                if device.online and now - info["last"] > 3600:
                    info["last"] = now
                    changed = True
                continue
            self.new[mac] = {"first": now, "last": now}
            changed = True
            self._announce_device(device)
        for mac, info in list(self.new.items()):
            if mac not in data.devices and now - info["last"] > FORGET_NEW_AFTER.total_seconds():
                del self.new[mac]
                changed = True
        return changed

    def _announce_device(self, device: Device) -> None:
        data = self.coordinator.data
        entry = self.coordinator.config_entry
        networks = data.networks if data else {}
        self.hass.bus.async_fire(
            EVENT_NEW_DEVICE,
            {
                "config_entry_id": entry.entry_id,
                "mac": device.mac,
                "name": device.label(self.names),
                "hostname": device.hostname,
                "ip": device.ip,
                "vendor": device.vendor,
                "type": device.kind,
                "network": device.network,
                "network_label": network_label(networks, device.network),
                "private_address": device.private,
            },
        )
        if self.push_new and self.device_ids:
            message = new_device_message(device, networks, self.names)
            key = mac_key(device.mac)
            data_push = self._push_data(f"{DOMAIN}_new_{key}")
            data_push["actions"] = [{"action": f"{PUSH_KNOWN}_{entry.entry_id}_{key}", "title": "Known"}]
            self._send({**message, "data": data_push})

    def _check_internet(self, data: NetworkData, now: datetime) -> bool:
        up = data.internet.up
        if up is None:
            return False
        entry = self.coordinator.config_entry
        if not up and self.outage_start is None:
            self.outage_start = now.timestamp()
            self.hass.bus.async_fire(
                EVENT_INTERNET_DOWN, {"config_entry_id": entry.entry_id, "started": now.isoformat()}
            )
            return True
        if up and self.outage_start is not None:
            start = dt_util.utc_from_timestamp(self.outage_start)
            self.outage_start = None
            seconds = (now - start).total_seconds()
            if seconds < MIN_OUTAGE.total_seconds():
                return True
            outage = {"start": start.isoformat(), "end": now.isoformat(), "seconds": round(seconds)}
            self.outages = [*self.outages, outage][-KEEP_OUTAGES:]
            self.hass.bus.async_fire(EVENT_INTERNET_RESTORED, {"config_entry_id": entry.entry_id, **outage})
            if self.push_internet and self.device_ids:
                message = outage_message(dt_util.as_local(start), dt_util.as_local(now))
                self._send({**message, "data": self._push_data(f"{DOMAIN}_internet")})
            return True
        return False

    def _check_firmware(self, data: NetworkData) -> bool:
        firmware = data.firmware
        if not firmware.checked or not firmware.latest or firmware.latest == firmware.installed:
            return False
        if self.firmware_told == firmware.latest:
            return False
        self.firmware_told = firmware.latest
        notes = release_notes_url(firmware.latest)
        self.hass.bus.async_fire(
            EVENT_FIRMWARE,
            {
                "config_entry_id": self.coordinator.config_entry.entry_id,
                "installed": firmware.installed,
                "latest": firmware.latest,
                "newest": firmware.newest,
                "release_notes": notes,
            },
        )
        if self.push_firmware and self.device_ids:
            push = self._push_data(f"{DOMAIN}_firmware")
            if notes:
                push["actions"] = [{"action": "URI", "title": "Release notes", "uri": notes}]
            self._send({**firmware_message(firmware), "data": push})
        return True

    def _check_licenses(self, data: NetworkData, now: float) -> bool:
        if not data.licenses_read:
            return False
        changed = False
        for key in list(self.licenses_told):
            expires = number(key)
            if expires is None or expires < now:
                self.licenses_told.discard(key)
                changed = True
        for expires, items in sorted(expiring(data.licenses, now, self.license_days).items()):
            key = str(int(expires))
            if key in self.licenses_told:
                continue
            self.licenses_told.add(key)
            changed = True
            self.hass.bus.async_fire(
                EVENT_LICENSE,
                {
                    "config_entry_id": self.coordinator.config_entry.entry_id,
                    "expires": iso(expires),
                    "services": sorted({item.name for item in items}),
                },
            )
            if self.device_ids:
                message = license_message(items, expires, now, dt_util.get_default_time_zone())
                self._send({**message, "data": self._push_data(f"{DOMAIN}_license_{key}")})
        return changed

    # ------------------------------------------------------------ push

    @callback
    def _async_push_action(self, event: Event) -> None:
        """The Known button in a new-device push."""
        action = str(event.data.get("action") or "")
        prefix = f"{PUSH_KNOWN}_{self.coordinator.config_entry.entry_id}_"
        if not action.startswith(prefix):
            return
        mac = from_key(action[len(prefix) :])
        if mac is None or mac in self.known:
            return
        self.coordinator.config_entry.async_create_task(
            self.hass, self.async_set_known(mac, True), "network_monitor_known_button"
        )

    def _push_data(self, tag: str) -> dict[str, Any]:
        data: dict[str, Any] = {"tag": tag, "group": DOMAIN}
        if self.open_path:
            data["url"] = self.open_path
            data["clickAction"] = self.open_path
        return data

    def _send(self, message: dict[str, Any]) -> None:
        self.coordinator.config_entry.async_create_task(self.hass, self.async_send(message), "network_monitor_push")

    async def async_send(self, message: dict[str, Any]) -> None:
        """Send a push message to the chosen phones."""
        for service in notify_services(self.hass, self.device_ids):
            try:
                await self.hass.services.async_call("notify", service, message, blocking=True)
            except HomeAssistantError as err:
                _LOGGER.warning("Could not send the message with notify.%s: %s", service, err)
