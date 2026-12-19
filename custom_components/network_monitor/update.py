"""The FortiOS version: shows when a new patch of your branch is out. Updating stays something you do yourself."""

from __future__ import annotations

from homeassistant.components.update import UpdateEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import NetworkConfigEntry, NetworkCoordinator
from .entity import HubEntity
from .models import parse_version, release_notes_url

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: NetworkConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """The firmware of the FortiGate."""
    async_add_entities([FirmwareUpdate(entry.runtime_data)])


class FirmwareUpdate(HubEntity, UpdateEntity):
    """FortiOS on the FortiGate. No install button: the integration only reads."""

    _attr_title = "FortiOS"

    def __init__(self, coordinator: NetworkCoordinator) -> None:
        """Set the key."""
        super().__init__(coordinator, "firmware")

    @property
    def installed_version(self) -> str | None:
        """The version that runs."""
        data = self.coordinator.data
        return (data.firmware.installed or data.version) if data else None

    @property
    def latest_version(self) -> str | None:
        """The newest patch of the branch that runs, once FortiGuard was asked."""
        data = self.coordinator.data
        if data is None or not data.firmware.checked:
            return None
        return data.firmware.latest or self.installed_version

    @property
    def release_url(self) -> str | None:
        """Fortinet's release notes of that version."""
        return release_notes_url(self.latest_version)

    @property
    def release_summary(self) -> str | None:
        """A word about a newer branch, which is a choice and not an update."""
        data = self.coordinator.data
        if data is None:
            return None
        newest, latest = parse_version(data.firmware.newest), parse_version(self.latest_version)
        if newest and latest and newest[:2] > latest[:2]:
            return (
                f"A newer branch is out too: FortiOS {data.firmware.newest}. Moving to another branch is a choice; "
                "check Fortinet's upgrade path first."
            )
        return None
