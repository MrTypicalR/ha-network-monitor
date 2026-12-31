"""Tests in a real Home Assistant, with pytest-homeassistant-custom-component. They run on Linux (GitHub Actions).

No FortiGate is called: aioclient_mock answers with a made-up FortiGate. Every address, name and serial number is
invented (documentation IP ranges, locally administered MAC addresses).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import aiohttp
import pytest

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_PORT, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.network_monitor.const import CONF_FINGERPRINT, CONF_VDOM, DOMAIN

HOST = "fw.test"
BASE = f"https://{HOST}:443/api/v2"
SERIAL = "FGT40FTEST000001"
FINGERPRINT = "ab" * 32
SWITCH = "S124FTEST0000001"

PHONE = "02:00:00:aa:00:01"
PS5 = "02:00:00:aa:00:02"
PRINTER = "02:00:00:aa:00:03"
STRANGER = "02:00:00:aa:00:09"


def device(mac: str, ip: str, name: str, online: bool = True, **extra: Any) -> dict[str, Any]:
    """A device the way FortiOS 7.x lists it."""
    now = dt_util.utcnow().timestamp()
    return {
        "mac": mac,
        "ipv4_address": ip,
        "hostname": name,
        "is_online": online,
        "last_seen": now - (20 if online else 7200),
        "detected_interface": "lan",
        "is_master_device": True,
        **extra,
    }


class FakeFortiGate:
    """What the made-up FortiGate answers; change it between updates."""

    def __init__(self, mock: AiohttpClientMocker) -> None:
        self.mock = mock
        self.devices = [
            device(PHONE, "192.0.2.10", "Test-iPhone", hardware_vendor="Apple", hardware_family="iPhone"),
            device(PS5, "192.0.2.20", "PS5-Test", online=False, fortiswitch_id=SWITCH, fortiswitch_port_name="port5"),
            device(PRINTER, "192.0.2.30", "printer"),
        ]
        self.link = True
        self.rx = 1_000_000
        self.port_stats: dict[str, int] | None = None
        self.status_error: Exception | None = None
        self.status_code = 200
        self.serve()

    def serve(self) -> None:
        mock = self.mock
        mock.clear_requests()
        if self.status_error is not None:
            mock.get(f"{BASE}/monitor/system/status", exc=self.status_error)
        elif self.status_code != 200:
            mock.get(f"{BASE}/monitor/system/status", status=self.status_code, json={"status": "error"})
        else:
            mock.get(
                f"{BASE}/monitor/system/status",
                json={
                    "status": "success",
                    "serial": SERIAL,
                    "version": "v7.6.6",
                    "build": 3652,
                    "results": {"model_name": "FortiGate", "model_number": "40F", "model": "FGT40F", "hostname": "FGT-Test"},
                },
            )
        ok = {"status": "success", "http_status": 200, "serial": SERIAL, "version": "v7.6.6", "build": 3652}
        mock.get(
            f"{BASE}/monitor/system/resource/usage",
            json={**ok, "results": {"cpu": [{"current": 4}], "mem": [{"current": 57}], "session": [{"current": 312}]}},
        )
        mock.get(
            f"{BASE}/monitor/system/interface",
            json={
                **ok,
                "results": {
                    "wan": {"name": "wan", "link": self.link, "rx_bytes": self.rx, "tx_bytes": 500_000, "speed": 1000},
                    "lan": {"name": "lan", "link": True, "rx_bytes": 10, "tx_bytes": 10},
                },
            },
        )
        mock.get(f"{BASE}/monitor/virtual-wan/health-check", status=404, json={"status": "error", "http_status": 404})
        mock.get(f"{BASE}/monitor/system/link-monitor", json={**ok, "results": {}})
        mock.get(
            f"{BASE}/monitor/switch-controller/managed-switch/status",
            json={
                **ok,
                "results": [
                    {
                        "switch-id": SWITCH,
                        "serial": SWITCH,
                        "status": "Connected",
                        "state": "Authorized",
                        "os_version": "S124FN-v7.6.2-build1050 (GA)",
                        "ports": [
                            {"interface": "port1", "status": "up", "speed": 1000},
                            {"interface": "port5", "status": "down"},
                        ],
                    }
                ],
            },
        )
        if self.port_stats is None:
            mock.get(f"{BASE}/monitor/switch-controller/managed-switch/port-stats", status=404, json={"status": "error"})
        else:
            mock.get(
                f"{BASE}/monitor/switch-controller/managed-switch/port-stats",
                json={**ok, "results": [{"switch_id": SWITCH, "ports": {"port1": self.port_stats}}]},
            )
        mock.get(f"{BASE}/monitor/user/device/query", json={**ok, "results": self.devices})
        mock.get(f"{BASE}/monitor/system/dhcp", json={**ok, "results": []})
        mock.get(f"{BASE}/monitor/network/arp", json={**ok, "results": []})
        mock.get(f"{BASE}/monitor/switch-controller/detected-device", json={**ok, "results": []})
        mock.get(
            f"{BASE}/cmdb/system/interface",
            json={
                **ok,
                "results": [
                    {"name": "wan", "role": "wan", "type": "physical"},
                    {"name": "lan", "alias": "Thuis", "role": "lan", "type": "hard-switch"},
                ],
            },
        )
        mock.get(
            f"{BASE}/monitor/system/firmware",
            json={
                **ok,
                "results": {
                    "current": {"version": "v7.6.6", "major": 7, "minor": 6, "patch": 6, "build": 3652},
                    "available": [{"version": "v7.6.7", "major": 7, "minor": 6, "patch": 7, "build": 3700}],
                },
            },
        )
        mock.get(
            f"{BASE}/monitor/license/status",
            json={
                **ok,
                "results": {
                    "forticare": {"status": "registered", "account": "someone@example.com"},
                    "antivirus": {"status": "licensed", "expires": dt_util.utcnow().timestamp() + 200 * 86400},
                },
            },
        )


@pytest.fixture
def fortigate(aioclient_mock: AiohttpClientMocker) -> FakeFortiGate:
    """The made-up FortiGate."""
    return FakeFortiGate(aioclient_mock)


def make_entry(**options: Any) -> MockConfigEntry:
    """An entry for the made-up FortiGate, with a pinned certificate."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="FGT-Test",
        unique_id=SERIAL,
        data={
            CONF_HOST: HOST,
            CONF_PORT: 443,
            CONF_API_KEY: "test-key",
            CONF_VERIFY_SSL: False,
            CONF_VDOM: "root",
            CONF_FINGERPRINT: FINGERPRINT,
        },
        options=options,
    )


async def setup(hass: HomeAssistant, **options: Any) -> MockConfigEntry:
    entry = make_entry(**options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def entity_id(hass: HomeAssistant, platform: str, unique_id: str) -> str:
    found = er.async_get(hass).async_get_entity_id(platform, DOMAIN, unique_id)
    assert found, unique_id
    return found


async def overview(hass: HomeAssistant) -> dict[str, Any]:
    return await hass.services.async_call(DOMAIN, "get_overview", {}, blocking=True, return_response=True)


async def tick(hass: HomeAssistant, entry: MockConfigEntry, freezer, seconds: int = 61) -> None:
    """Move the clock and read the FortiGate once.

    The coordinator's own timer has a random fraction of a second added, so the test reads directly instead of
    waiting for it.
    """
    freezer.tick(timedelta(seconds=seconds))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


# ------------------------------------------------------------------ config flow


async def test_flow_with_pinned_certificate(hass: HomeAssistant, fortigate: FakeFortiGate) -> None:
    with patch("custom_components.network_monitor.config_flow.async_fetch_fingerprint", return_value=FINGERPRINT):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        assert result["type"] is FlowResultType.FORM
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: f"https://{HOST}/", CONF_PORT: 443, CONF_API_KEY: " test-key ", CONF_VERIFY_SSL: False}
        )
    assert result["step_id"] == "certificate"
    assert result["description_placeholders"]["fingerprint"].startswith("AB:AB:")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"trust": False})
    assert result["errors"] == {"base": "not_trusted"}
    with patch("custom_components.network_monitor.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"trust": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "FGT-Test"
    assert result["result"].unique_id == SERIAL
    assert result["data"][CONF_HOST] == HOST
    assert result["data"][CONF_API_KEY] == "test-key"
    assert result["data"][CONF_FINGERPRINT] == FINGERPRINT


@pytest.mark.parametrize(
    ("status", "error", "expected"),
    [
        (401, None, "invalid_auth"),
        (403, None, "no_permission"),
        (200, aiohttp.ClientConnectionError(), "cannot_connect"),
    ],
)
async def test_flow_errors(
    hass: HomeAssistant, fortigate: FakeFortiGate, status: int, error: Exception | None, expected: str
) -> None:
    fortigate.status_code = status
    fortigate.status_error = error
    fortigate.serve()
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST, CONF_PORT: 443, CONF_API_KEY: "test-key", CONF_VERIFY_SSL: True}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": expected}


async def test_flow_same_fortigate_twice(hass: HomeAssistant, fortigate: FakeFortiGate) -> None:
    make_entry().add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST, CONF_PORT: 443, CONF_API_KEY: "test-key", CONF_VERIFY_SSL: True}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


# ------------------------------------------------------------------ running


async def test_setup_and_entities(hass: HomeAssistant, fortigate: FakeFortiGate, caplog: pytest.LogCaptureFixture) -> None:
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.LOADED

    internet = hass.states.get(entity_id(hass, "binary_sensor", f"{SERIAL}_internet"))
    assert internet.state == "on"
    online = hass.states.get(entity_id(hass, "sensor", f"{SERIAL}_devices_online"))
    assert online.state == "2"
    assert hass.states.get(entity_id(hass, "sensor", f"{SERIAL}_new_devices")).state == "0"
    firmware = hass.states.get(entity_id(hass, "update", f"{SERIAL}_firmware"))
    assert firmware.state == "on"
    assert firmware.attributes["installed_version"] == "7.6.6"
    assert firmware.attributes["latest_version"] == "7.6.7"
    ports = hass.states.get(entity_id(hass, "sensor", f"{SERIAL}_switch_{SWITCH}_ports_up"))
    assert ports.state == "1"

    hub = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, SERIAL)})
    assert hub.manufacturer == "Fortinet"
    assert hub.model == "FortiGate 40F"
    assert hub.sw_version == "7.6.6"
    switch = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, f"{SERIAL}_switch_{SWITCH}")})
    assert switch.via_device_id == hub.id
    assert "deprecated `via_device`" not in caplog.text

    data = await overview(hass)
    assert data["ready"] is True
    assert data["online"] == 2
    assert {row["mac"] for row in data["devices"]} == {PHONE, PS5, PRINTER}
    assert data["switches"][0]["id"] == SWITCH
    port5 = next(port for port in data["switches"][0]["ports"] if port["name"] == "port5")
    assert port5["devices"][0]["mac"] == PS5
    assert "someone@example.com" not in repr(data)

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_ports_in_the_overview(hass: HomeAssistant, fortigate: FakeFortiGate, freezer) -> None:
    """The card gets the ports of the FortiGate and, when FortiOS tells it, the traffic of the switch ports."""
    fortigate.port_stats = {"rx-bytes": 0, "tx-bytes": 0, "rx-errors": 0, "tx-errors": 0}
    fortigate.serve()
    entry = await setup(hass)
    fortigate.port_stats = {"rx-bytes": 1_000_000, "tx-bytes": 50_000_000, "rx-errors": 0, "tx-errors": 2}
    fortigate.rx += 50_000_000
    fortigate.serve()
    freezer.tick(timedelta(seconds=60))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    data = await hass.services.async_call(DOMAIN, "get_overview", {}, blocking=True, return_response=True)
    assert data["gate"]["model"] == "FortiGate 40F"
    assert [port["name"] for port in data["gate"]["ports"]] == ["wan"]
    assert data["gate"]["ports"][0]["up"] is True
    assert data["gate"]["ports"][0]["download"] > 6
    port1 = data["switches"][0]["ports"][0]
    assert port1["download"] > port1["upload"] > 0
    assert port1["errors"] == 2


async def test_new_device(hass: HomeAssistant, fortigate: FakeFortiGate, freezer) -> None:
    entry = await setup(hass)
    events = async_capture_events(hass, "network_monitor_new_device")
    fortigate.devices.append(device(STRANGER, "192.0.2.99", "unknown-phone", hardware_vendor="Samsung"))
    fortigate.serve()
    await tick(hass, entry, freezer)

    assert len(events) == 1
    assert events[0].data["mac"] == STRANGER
    assert events[0].data["private_address"] is True
    assert hass.states.get(entity_id(hass, "sensor", f"{SERIAL}_new_devices")).state == "1"

    await hass.services.async_call(DOMAIN, "set_name", {"mac": STRANGER, "name": "Gast"}, blocking=True)
    await hass.services.async_call(DOMAIN, "set_known", {"mac": STRANGER}, blocking=True)
    data = await overview(hass)
    row = next(row for row in data["devices"] if row["mac"] == STRANGER)
    assert (row["name"], row["new"], row["known"]) == ("Gast", False, True)
    assert data["new"] == 0

    await tick(hass, entry, freezer)
    assert len(events) == 1


async def test_follow_and_unfollow(hass: HomeAssistant, fortigate: FakeFortiGate) -> None:
    entry = await setup(hass)
    await hass.services.async_call(DOMAIN, "follow", {"mac": "02-00-00-AA-00-02", "name": "PlayStation"}, blocking=True)
    await hass.async_block_till_done()
    online = hass.states.get(entity_id(hass, "binary_sensor", f"{entry.entry_id}_020000aa0002_online"))
    assert online.state == "off"
    assert online.attributes["switch_port"] == "port5"

    await hass.services.async_call(DOMAIN, "unfollow", {"mac": PS5}, blocking=True)
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get_entity_id("binary_sensor", DOMAIN, f"{entry.entry_id}_020000aa0002_online") is None


async def test_internet_outage(hass: HomeAssistant, fortigate: FakeFortiGate, freezer) -> None:
    entry = await setup(hass)
    down = async_capture_events(hass, "network_monitor_internet_down")
    back = async_capture_events(hass, "network_monitor_internet_restored")
    internet = entity_id(hass, "binary_sensor", f"{SERIAL}_internet")

    fortigate.link = False
    fortigate.serve()
    await tick(hass, entry, freezer, 30)
    assert hass.states.get(internet).state == "off"
    assert len(down) == 1

    await tick(hass, entry, freezer, 120)
    fortigate.link = True
    fortigate.serve()
    await tick(hass, entry, freezer, 30)
    assert hass.states.get(internet).state == "on"
    assert len(back) == 1
    assert back[0].data["seconds"] >= 60
    assert (await overview(hass))["last_outage"]["seconds"] >= 60


async def test_changed_certificate_asks_again(hass: HomeAssistant, fortigate: FakeFortiGate, freezer) -> None:
    entry = await setup(hass)
    fortigate.status_error = aiohttp.ServerFingerprintMismatch(b"\x00" * 32, b"\x01" * 32, HOST, 443)
    fortigate.serve()
    await tick(hass, entry, freezer, 30)
    flows = [flow for flow in hass.config_entries.flow.async_progress() if flow["context"]["source"] == SOURCE_REAUTH]
    assert len(flows) == 1
    assert flows[0]["context"]["entry_id"] == entry.entry_id


async def test_unreachable_at_start(hass: HomeAssistant, fortigate: FakeFortiGate) -> None:
    fortigate.status_error = aiohttp.ClientConnectionError()
    fortigate.serve()
    entry = make_entry()
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_diagnostics_hold_no_addresses(hass: HomeAssistant, fortigate: FakeFortiGate) -> None:
    from custom_components.network_monitor.diagnostics import async_get_config_entry_diagnostics

    entry = await setup(hass)
    result = repr(await async_get_config_entry_diagnostics(hass, entry))
    for secret in (HOST, "test-key", FINGERPRINT, PHONE, "192.0.2.10", "Test-iPhone", "someone@example.com"):
        assert secret not in result
    assert "inventory" in result


async def test_trust_new_certificate(hass: HomeAssistant, fortigate: FakeFortiGate, caplog: pytest.LogCaptureFixture) -> None:
    entry = await setup(hass)
    new = "cd" * 32
    with patch("custom_components.network_monitor.config_flow.async_fetch_fingerprint", return_value=new):
        entry.async_start_reauth(hass)
        await hass.async_block_till_done()
        [flow] = [flow for flow in hass.config_entries.flow.async_progress() if flow["handler"] == DOMAIN]
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
        assert result["errors"] == {"base": "not_trusted"}
        assert result["description_placeholders"]["fingerprint"].startswith("CD:CD:")
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"trust": True})
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_FINGERPRINT] == new
    assert entry.data[CONF_API_KEY] == "test-key"
    assert entry.state is ConfigEntryState.LOADED
    assert "update listener" not in caplog.text


async def test_options_reload(hass: HomeAssistant, fortigate: FakeFortiGate) -> None:
    entry = await setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"scan_interval": 60, "notifications": {"notify_devices": [], "license_days": 10, "notify_open_path": " /lovelace/net "}},
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["scan_interval"] == 60
    assert entry.options["notifications"]["license_days"] == 10
    assert entry.options["notifications"]["notify_open_path"] == "/lovelace/net"
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.update_interval == timedelta(seconds=60)
