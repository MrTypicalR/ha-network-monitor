"""Binary sensors: whether the internet works, whether each FortiSwitch is connected, and each device you follow."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import NetworkConfigEntry, NetworkCoordinator
from .entity import FollowedEntity, HubEntity, SwitchEntity
from .models import Switch, iso, network_label

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: NetworkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Internet, the followed devices, and every switch, also one that joins later."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            InternetSensor(coordinator),
            *(OnlineSensor(coordinator, mac, name) for mac, name in coordinator.followed.items()),
        ]
    )
    added: set[str] = set()

    @callback
    def _add_switches() -> None:
        current = coordinator.data.switches if coordinator.data else []
        fresh = [switch for switch in current if switch.id not in added]
        if fresh:
            added.update(switch.id for switch in fresh)
            async_add_entities(SwitchConnected(coordinator, switch) for switch in fresh)

    _add_switches()
    entry.async_on_unload(coordinator.async_add_listener(_add_switches))


class InternetSensor(HubEntity, BinarySensorEntity):
    """Whether the internet works."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: NetworkCoordinator) -> None:
        """Set the key."""
        super().__init__(coordinator, "internet")

    @property
    def is_on(self) -> bool | None:
        """On while the internet works."""
        data = self.coordinator.data
        return data.internet.up if data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """How it is checked, and since when it is down."""
        data = self.coordinator.data
        if data is None:
            return None
        attrs: dict[str, Any] = {"checked_by": data.internet.source, "wan": data.wans}
        if data.internet.member:
            attrs["via"] = data.internet.member
        watch = self.coordinator.watch
        if watch is not None and watch.outage_start is not None:
            attrs["down_since"] = iso(watch.outage_start)
        return attrs


class SwitchConnected(SwitchEntity, BinarySensorEntity):
    """Whether a FortiSwitch is connected to the FortiGate."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: NetworkCoordinator, switch: Switch) -> None:
        """Set the switch."""
        super().__init__(coordinator, switch, "switch_connected")

    @property
    def is_on(self) -> bool | None:
        """On while connected."""
        switch = self.switch
        return switch.connected if switch else None


class OnlineSensor(FollowedEntity, BinarySensorEntity):
    """Whether a device you follow is online."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: NetworkCoordinator, mac: str, name: str) -> None:
        """Set the device."""
        super().__init__(coordinator, mac, name, "online")

    @property
    def is_on(self) -> bool | None:
        """On while the FortiGate sees the device."""
        data = self.coordinator.data
        if data is None or not data.devices_read:
            return None
        device = self.device
        return bool(device and device.online)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Where and when it was seen."""
        device = self.device
        data = self.coordinator.data
        if device is None or data is None:
            return {"mac": self.mac}
        attrs: dict[str, Any] = {
            "mac": device.mac,
            "ip": device.ip,
            "network": network_label(data.networks, device.network),
            "last_seen": iso(device.last_seen),
        }
        if device.port:
            attrs["switch_port"] = device.port
        return attrs
