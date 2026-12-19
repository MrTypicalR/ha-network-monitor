"""Base entities: the FortiGate, each FortiSwitch it manages, and each device you follow."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import NetworkCoordinator
from .models import Device, Switch, mac_key


def hub_id(coordinator: NetworkCoordinator) -> str:
    """The FortiGate's identifier: its serial number, kept as the entry's unique ID."""
    entry = coordinator.config_entry
    return entry.unique_id or entry.entry_id


def hub_fields(coordinator: NetworkCoordinator) -> dict[str, Any]:
    """The fields of the FortiGate's device."""
    data = coordinator.data
    return {
        "identifiers": {(DOMAIN, hub_id(coordinator))},
        "name": coordinator.config_entry.title,
        "manufacturer": "Fortinet",
        "model": data.model if data else None,
        "sw_version": data.version if data else None,
        "serial_number": hub_id(coordinator),
        "configuration_url": coordinator.url,
    }


def hub_device(coordinator: NetworkCoordinator) -> DeviceInfo:
    """The device of the FortiGate."""
    return DeviceInfo(**hub_fields(coordinator))


def _links_by_device_id() -> bool:
    """Whether a device points to its hub by device ID (Home Assistant 2026.8 and later)."""
    fields = getattr(DeviceInfo, "__dataclass_fields__", None)
    if fields is not None:
        return "via_device_id" in fields
    return "via_device_id" in getattr(DeviceInfo, "__annotations__", {})


LINK_BY_DEVICE_ID = _links_by_device_id()


def via_hub(coordinator: NetworkCoordinator) -> dict[str, Any]:
    """How a switch or a followed device points to the FortiGate."""
    if LINK_BY_DEVICE_ID and coordinator.hub_device_id:
        return {"via_device_id": coordinator.hub_device_id}
    return {"via_device": (DOMAIN, hub_id(coordinator))}


def switch_identifier(coordinator: NetworkCoordinator, switch_id: str) -> str:
    """The device identifier of a FortiSwitch."""
    return f"{hub_id(coordinator)}_switch_{switch_id}"


def followed_identifier(coordinator: NetworkCoordinator, mac: str) -> str:
    """The device identifier of a device you follow."""
    return f"{coordinator.config_entry.entry_id}_{mac_key(mac)}"


class HubEntity(CoordinatorEntity[NetworkCoordinator]):
    """An entity of the FortiGate, named through the translations."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NetworkCoordinator, key: str) -> None:
        """Set the unique ID, the name key and the device."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{hub_id(coordinator)}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = hub_device(coordinator)


class SwitchEntity(CoordinatorEntity[NetworkCoordinator]):
    """An entity of a FortiSwitch; unavailable while the FortiGate does not list it."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NetworkCoordinator, switch: Switch, key: str) -> None:
        """Set the unique ID, the name key and the device of the switch."""
        super().__init__(coordinator)
        self.switch_id = switch.id
        self._attr_unique_id = f"{switch_identifier(coordinator, switch.id)}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, switch_identifier(coordinator, switch.id))},
            name=switch.id,
            manufacturer="Fortinet",
            model=switch.model,
            sw_version=switch.version.split("-", 1)[-1] if switch.version else None,
            serial_number=switch.serial,
            **via_hub(coordinator),
        )

    @property
    def switch(self) -> Switch | None:
        """The switch in the latest data."""
        data = self.coordinator.data
        if data is None:
            return None
        return next((switch for switch in data.switches if switch.id == self.switch_id), None)

    @property
    def available(self) -> bool:
        """Available while the FortiGate lists the switch."""
        return super().available and self.switch is not None


class FollowedEntity(CoordinatorEntity[NetworkCoordinator]):
    """An entity of a device you follow."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NetworkCoordinator, mac: str, name: str, key: str) -> None:
        """Set the unique ID, the name key and the device."""
        super().__init__(coordinator)
        self.mac = mac
        self._attr_unique_id = f"{followed_identifier(coordinator, mac)}_{key}"
        self._attr_translation_key = key
        device = coordinator.data.devices.get(mac) if coordinator.data else None
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, followed_identifier(coordinator, mac))},
            name=name,
            manufacturer=device.vendor if device else None,
            model=(device.family or device.kind) if device else None,
            **via_hub(coordinator),
        )

    @property
    def device(self) -> Device | None:
        """The device in the latest data."""
        data = self.coordinator.data
        return data.devices.get(self.mac) if data else None
