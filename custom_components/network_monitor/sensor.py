"""Sensors: internet speed and quality, the FortiGate's load, the devices, licenses, outages and the switch ports."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfDataRate, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .coordinator import NetworkConfigEntry, NetworkCoordinator, NetworkData
from .entity import HubEntity, SwitchEntity
from .models import iso, network_label, next_expiry

PARALLEL_UPDATES = 0


def _online(coordinator: NetworkCoordinator) -> int | None:
    data = coordinator.data
    if data is None or not data.devices_read:
        return None
    return sum(1 for device in data.devices.values() if device.online)


def _online_attrs(coordinator: NetworkCoordinator) -> dict[str, Any]:
    data = coordinator.data
    if data is None:
        return {}
    per_network: dict[str, int] = {}
    for device in data.devices.values():
        if device.online:
            label = network_label(data.networks, device.network) or "?"
            per_network[label] = per_network.get(label, 0) + 1
    return {"total": len(data.devices), "networks": dict(sorted(per_network.items()))}


def _new(coordinator: NetworkCoordinator) -> int | None:
    watch = coordinator.watch
    data = coordinator.data
    if watch is None or data is None or not data.devices_read:
        return None
    return len(watch.new)


def _new_attrs(coordinator: NetworkCoordinator) -> dict[str, Any]:
    watch, data = coordinator.watch, coordinator.data
    if watch is None or data is None:
        return {}
    names = [
        data.devices[mac].label(watch.names) if mac in data.devices else mac
        for mac, _info in sorted(watch.new.items(), key=lambda item: -item[1]["first"])
    ]
    return {"devices": names[:20]}


def _expiry(coordinator: NetworkCoordinator) -> datetime | None:
    data = coordinator.data
    if data is None:
        return None
    upcoming = next_expiry(data.licenses, dt_util.utcnow().timestamp())
    return dt_util.utc_from_timestamp(upcoming.expires) if upcoming else None


def _expiry_attrs(coordinator: NetworkCoordinator) -> dict[str, Any]:
    data = coordinator.data
    if data is None:
        return {}
    return {
        "services": [
            {"name": item.name, "status": item.status, "expires": iso(item.expires)} for item in data.licenses
        ]
    }


def _last_outage(coordinator: NetworkCoordinator) -> datetime | None:
    watch = coordinator.watch
    if watch is None or not watch.outages:
        return None
    return dt_util.parse_datetime(str(watch.outages[-1].get("end")))


def _outage_attrs(coordinator: NetworkCoordinator) -> dict[str, Any]:
    watch = coordinator.watch
    if watch is None:
        return {}
    attrs: dict[str, Any] = {"outages": len(watch.outages)}
    if watch.outages:
        last = watch.outages[-1]
        attrs["started"] = last.get("start")
        attrs["minutes"] = round(float(last.get("seconds") or 0) / 60, 1)
    if watch.outage_start is not None:
        attrs["down_since"] = iso(watch.outage_start)
    return attrs


def _has_quality(data: NetworkData) -> bool:
    return data.internet.source in ("health_check", "link_monitor")


@dataclass(frozen=True, kw_only=True)
class HubSensorDescription(SensorEntityDescription):
    """A sensor of the FortiGate."""

    value: Callable[[NetworkCoordinator], StateType | datetime]
    attrs: Callable[[NetworkCoordinator], dict[str, Any]] | None = None
    exists: Callable[[NetworkData], bool] = lambda data: True


HUB_SENSORS: tuple[HubSensorDescription, ...] = (
    HubSensorDescription(
        key="download",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=lambda c: c.data.download if c.data else None,
    ),
    HubSensorDescription(
        key="upload",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=lambda c: c.data.upload if c.data else None,
    ),
    HubSensorDescription(
        key="latency",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value=lambda c: c.data.internet.latency if c.data else None,
        exists=_has_quality,
    ),
    HubSensorDescription(
        key="jitter",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=lambda c: c.data.internet.jitter if c.data else None,
        exists=_has_quality,
    ),
    HubSensorDescription(
        key="packet_loss",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=lambda c: c.data.internet.loss if c.data else None,
        exists=_has_quality,
    ),
    HubSensorDescription(
        key="devices_online",
        state_class=SensorStateClass.MEASUREMENT,
        value=_online,
        attrs=_online_attrs,
    ),
    HubSensorDescription(
        key="new_devices",
        value=_new,
        attrs=_new_attrs,
    ),
    HubSensorDescription(
        key="last_outage",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=_last_outage,
        attrs=_outage_attrs,
    ),
    HubSensorDescription(
        key="license_expiry",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=_expiry,
        attrs=_expiry_attrs,
        exists=lambda data: bool(data.licenses),
    ),
    HubSensorDescription(
        key="cpu",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=0,
        value=lambda c: c.data.cpu if c.data else None,
    ),
    HubSensorDescription(
        key="memory",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=0,
        value=lambda c: c.data.memory if c.data else None,
    ),
    HubSensorDescription(
        key="sessions",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda c: int(c.data.sessions) if c.data and c.data.sessions is not None else None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: NetworkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """The FortiGate's sensors, and the port count of every switch, also of a switch that joins later."""
    coordinator = entry.runtime_data
    data = coordinator.data
    async_add_entities(
        HubSensor(coordinator, description) for description in HUB_SENSORS if data is None or description.exists(data)
    )
    added: set[str] = set()

    @callback
    def _add_switches() -> None:
        current = coordinator.data.switches if coordinator.data else []
        fresh = [switch for switch in current if switch.id not in added]
        if fresh:
            added.update(switch.id for switch in fresh)
            async_add_entities(PortsSensor(coordinator, switch) for switch in fresh)

    _add_switches()
    entry.async_on_unload(coordinator.async_add_listener(_add_switches))


class HubSensor(HubEntity, SensorEntity):
    """A sensor of the FortiGate."""

    entity_description: HubSensorDescription

    def __init__(self, coordinator: NetworkCoordinator, description: HubSensorDescription) -> None:
        """Set the description."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> StateType | datetime:
        """The value."""
        return self.entity_description.value(self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The details."""
        attrs = self.entity_description.attrs
        return attrs(self.coordinator) if attrs else None


class PortsSensor(SwitchEntity, SensorEntity):
    """How many ports of a FortiSwitch have a link."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: NetworkCoordinator, switch: Any) -> None:
        """Set the switch."""
        super().__init__(coordinator, switch, "ports_up")

    @property
    def native_value(self) -> int | None:
        """The ports with a link."""
        switch = self.switch
        return switch.ports_up if switch else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """All ports, and which are up."""
        switch = self.switch
        if switch is None:
            return None
        return {
            "ports": len(switch.ports),
            "up": [port.name for port in switch.ports if port.up],
            "status": switch.status,
        }
