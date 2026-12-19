"""Network Monitor: what your FortiGate knows about your network, read over its local REST API.

Unofficial; not made by or affiliated with Fortinet. The integration only reads: it never changes the FortiGate.
"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .config_flow import make_client
from .const import CARD_FILENAME, CONF_FOLLOWED, DOMAIN, FRONTEND_URL_BASE
from .coordinator import NetworkConfigEntry, NetworkCoordinator, followed_options
from .entity import followed_identifier, hub_fields, hub_id, switch_identifier
from .services import async_setup_services
from .watch import Watch, watch_store

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR, Platform.UPDATE]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and register the actions."""
    integration = await async_get_integration(hass, DOMAIN)
    if hass.http is not None:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(FRONTEND_URL_BASE, str(Path(__file__).parent / "frontend"), cache_headers=False)]
        )
    if "frontend" in hass.config.components:
        add_extra_js_url(hass, f"{FRONTEND_URL_BASE}/{CARD_FILENAME}?v={integration.version}")
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NetworkConfigEntry) -> bool:
    """Set up a FortiGate."""
    coordinator = NetworkCoordinator(hass, entry, make_client(hass, entry.data))
    await coordinator.async_config_entry_first_refresh()
    coordinator.watch = Watch(hass, coordinator)
    entry.runtime_data = coordinator
    for stop in await coordinator.watch.async_setup():
        entry.async_on_unload(stop)

    # The FortiGate's device comes first, so the switches and followed devices can point to it.
    hub = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, **hub_fields(coordinator))
    coordinator.hub_device_id = hub.id
    _remove_old_devices(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


def _remove_old_devices(hass: HomeAssistant, entry: NetworkConfigEntry) -> None:
    """Remove the devices you no longer follow. Switches stay: one that is away for a while comes back."""
    registry = dr.async_get(hass)
    coordinator = entry.runtime_data
    keep = {followed_identifier(coordinator, mac) for mac in coordinator.followed}
    keep.add(hub_id(coordinator))
    switch_prefix = switch_identifier(coordinator, "")
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        identifiers = [identifier for domain, identifier in device.identifiers if domain == DOMAIN]
        if any(identifier in keep or identifier.startswith(switch_prefix) for identifier in identifiers):
            continue
        registry.async_update_device(device.id, remove_config_entry_id=entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: NetworkConfigEntry) -> bool:
    """Unload a FortiGate."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Forget the known devices, names and outages of a FortiGate that was removed."""
    await watch_store(hass, entry.entry_id).async_remove()
    hass.data.get(f"{DOMAIN}_stores", {}).pop(entry.entry_id, None)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: NetworkConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Deleting a followed device stops following it; the FortiGate itself cannot be deleted this way."""
    coordinator = entry.runtime_data
    followed = followed_options(entry)
    for domain, identifier in device.identifiers:
        if domain != DOMAIN:
            continue
        if identifier == hub_id(coordinator):
            return False
        for mac in followed:
            if identifier == followed_identifier(coordinator, mac):
                hass.config_entries.async_update_entry(
                    entry, options={**entry.options, CONF_FOLLOWED: {k: v for k, v in followed.items() if k != mac}}
                )
                hass.config_entries.async_schedule_reload(entry.entry_id)
                return True
    return True
