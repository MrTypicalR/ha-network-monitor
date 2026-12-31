"""Tests of the plain logic, without Home Assistant: python tests/test_models.py

All addresses, names and serial numbers are made up (documentation ranges and invented MAC addresses).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys
import unittest

_PATH = Path(__file__).resolve().parents[1] / "custom_components" / "network_monitor" / "models.py"
_SPEC = importlib.util.spec_from_file_location("network_monitor_models", _PATH)
assert _SPEC is not None and _SPEC.loader is not None
models = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = models
_SPEC.loader.exec_module(models)

NOW = datetime(2026, 12, 19, 20, 0, tzinfo=UTC).timestamp()

INVENTORY = [
    {
        "ipv4_address": "192.0.2.10",
        "mac": "02:00:00:aa:00:01",
        "hardware_vendor": "Apple",
        "hardware_type": "Mobile",
        "hardware_family": "iPhone",
        "os_name": "iOS",
        "os_version": "26.2",
        "hostname": "Test-iPhone",
        "last_seen": NOW - 30,
        "is_online": True,
        "active_start_time": NOW - 3600,
        "master_mac": "02:00:00:aa:00:01",
        "detected_interface": "lan",
        "is_master_device": True,
        "is_detected_interface_role_wan": False,
    },
    {
        "ipv4_address": "192.0.2.20",
        "mac": "00:11:22:33:44:55",
        "hardware_vendor": "Sony",
        "hardware_type": "Gaming Console",
        "hostname": "",
        "last_seen": NOW - 7200,
        "is_online": False,
        "detected_interface": "lan",
        "is_master_device": True,
        "fortiswitch_id": "S124FTEST0000001",
        "fortiswitch_port_name": "port5",
    },
    {"mac": "00:11:22:33:44:56", "is_master_device": False, "is_online": True},
    {"mac": "00:11:22:33:44:57", "is_detected_interface_role_wan": True, "is_online": True},
    {"mac": "00:00:00:00:00:00", "is_online": True},
]
DHCP = [
    {"ip": "192.0.2.30", "mac": "AA-BB-CC-00-00-03", "hostname": "printer", "interface": "iot", "reserved": True,
     "status": "leased", "type": "ipv4"},
    {"ip": "192.0.2.20", "mac": "00:11:22:33:44:55", "hostname": "PS5-Test", "interface": "lan", "status": "leased"},
]
ARP = [
    {"ip": "192.0.2.30", "mac": "aa:bb:cc:00:00:03", "interface": "iot", "age": 1},
    {"ip": "192.0.2.40", "mac": "aa:bb:cc:00:00:04", "interface": "iot", "age": 50},
    {"ip": "192.0.2.20", "mac": "00:11:22:33:44:55", "interface": "lan", "age": 0},
]
CONFIG = [
    {"name": "wan", "alias": "", "role": "wan", "type": "physical"},
    {"name": "lan", "alias": "Thuis", "role": "lan", "type": "hard-switch"},
    {"name": "iot", "alias": "IoT", "role": "lan", "type": "vlan", "vlanid": 30, "interface": "lan"},
    {"name": "fortilink", "alias": "", "role": "lan", "type": "aggregate"},
]
SWITCH_STATUS = [
    {
        "switch-id": "S124FTEST0000001",
        "serial": "S124FTEST0000001",
        "state": "Authorized",
        "status": "Connected",
        "os_version": "S124FN-v7.6.2-build1050 (GA)",
        "ports": [
            {"interface": "port10", "status": "down", "vlan": "lan"},
            {"interface": "port5", "status": "up", "duplex": "full", "speed": 1000, "vlan": "lan"},
            {"interface": "port2", "status": "up", "speed": 1000, "fortilink_port": True, "vlan": "fortilink"},
        ],
        "port_stats": {"port5": {"rx-bytes": 2000, "tx-bytes": 1000, "rx-errors": 1, "tx-errors": 2}},
    }
]


class MacTest(unittest.TestCase):
    def test_norm_mac(self) -> None:
        self.assertEqual(models.norm_mac("AA-BB-CC-DD-EE-FF"), "aa:bb:cc:dd:ee:ff")
        self.assertEqual(models.norm_mac("aabb.ccdd.eeff"), "aa:bb:cc:dd:ee:ff")
        self.assertIsNone(models.norm_mac("00:00:00:00:00:00"))
        self.assertIsNone(models.norm_mac("not a mac"))
        self.assertIsNone(models.norm_mac(None))

    def test_private(self) -> None:
        self.assertTrue(models.is_private_mac("02:00:00:aa:00:01"))
        self.assertTrue(models.is_private_mac("de:ad:be:ef:00:01"))
        self.assertFalse(models.is_private_mac("00:11:22:33:44:55"))

    def test_key_round_trip(self) -> None:
        self.assertEqual(models.from_key(models.mac_key("aa:bb:cc:dd:ee:ff")), "aa:bb:cc:dd:ee:ff")


class DeviceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.devices = models.merge_devices(INVENTORY, DHCP, ARP, [], NOW)

    def test_skips_secondary_wan_and_empty(self) -> None:
        self.assertNotIn("00:11:22:33:44:56", self.devices)
        self.assertNotIn("00:11:22:33:44:57", self.devices)
        self.assertEqual(len(self.devices), 4)

    def test_inventory_fields(self) -> None:
        phone = self.devices["02:00:00:aa:00:01"]
        self.assertTrue(phone.online)
        self.assertTrue(phone.private)
        self.assertEqual(phone.os, "iOS 26.2")
        self.assertEqual(phone.label(), "Test-iPhone")
        self.assertEqual(phone.since, NOW - 3600)

    def test_inventory_offline_wins_over_arp(self) -> None:
        ps5 = self.devices["00:11:22:33:44:55"]
        self.assertFalse(ps5.online)
        self.assertEqual(ps5.hostname, "PS5-Test")
        self.assertEqual(ps5.port, "port5")
        self.assertEqual(ps5.switch, "S124FTEST0000001")
        self.assertEqual(sorted(ps5.sources), ["arp", "dhcp", "inventory"])

    def test_dhcp_and_arp_only(self) -> None:
        printer = self.devices["aa:bb:cc:00:00:03"]
        self.assertTrue(printer.online)
        self.assertTrue(printer.reserved)
        self.assertEqual(printer.network, "iot")
        stale = self.devices["aa:bb:cc:00:00:04"]
        self.assertFalse(stale.online)
        self.assertIsNone(stale.last_seen)

    def test_age_instead_of_time(self) -> None:
        devices = models.merge_devices([{"mac": "00:11:22:33:44:66", "last_seen": 30}], [], [], [], NOW)
        device = devices["00:11:22:33:44:66"]
        self.assertEqual(device.last_seen, NOW - 30)
        self.assertTrue(device.online)

    def test_old_host_shape(self) -> None:
        devices = models.merge_devices(
            [{"mac": "00:11:22:33:44:77", "host": {"name": "Camera", "src": "dhcp"}, "os": {"name": "Linux"},
              "addr": "192.0.2.77", "interface": "iot", "last_seen": 10}],
            [], [], [], NOW,
        )
        device = devices["00:11:22:33:44:77"]
        self.assertEqual((device.hostname, device.os, device.ip, device.network), ("Camera", "Linux", "192.0.2.77", "iot"))

    def test_switch_macs(self) -> None:
        devices = models.merge_devices(
            INVENTORY, DHCP, ARP, [{"mac": "AA:BB:CC:00:00:03", "switch_id": "SW1", "port_name": "port7", "vlan_id": 30}], NOW
        )
        printer = devices["aa:bb:cc:00:00:03"]
        self.assertEqual((printer.switch, printer.port, printer.vlan), ("SW1", "port7", 30))

    def test_label_fallbacks(self) -> None:
        device = models.Device(mac="00:11:22:33:44:88", vendor="Sonos", kind="Media")
        self.assertEqual(device.label(), "Sonos Media")
        self.assertEqual(device.label({"00:11:22:33:44:88": "Woonkamer"}), "Woonkamer")
        self.assertEqual(models.Device(mac="00:11:22:33:44:99").label(), "00:11:22:33:44:99")

    def test_rows_sorted(self) -> None:
        networks = models.parse_networks(CONFIG)
        rows = [
            models.device_row(device, networks, {}, {"02:00:00:aa:00:01": NOW}, {"aa:bb:cc:00:00:04": {"first": NOW}}, {})
            for device in self.devices.values()
        ]
        rows = models.sort_rows(rows)
        self.assertEqual(rows[0]["mac"], "aa:bb:cc:00:00:04")
        self.assertTrue(rows[0]["new"])
        self.assertTrue(rows[1]["online"])
        self.assertIn(rows[1]["network_label"], ("Thuis", "IoT"))
        self.assertEqual(rows[0]["first_seen"], models.iso(NOW))


class NetworkTest(unittest.TestCase):
    def test_networks_and_wan(self) -> None:
        networks = models.parse_networks(CONFIG)
        self.assertEqual(networks["iot"].vlan, 30)
        self.assertEqual(networks["lan"].label, "Thuis")
        self.assertEqual(models.wan_names(networks, {"wan": {}, "lan": {}}), ["wan"])
        self.assertEqual(models.wan_names({}, {"wan1": {}, "wan2": {}, "lan": {}}), ["wan1", "wan2"])

    def test_speeds(self) -> None:
        before = models.read_counters({"wan": {"rx_bytes": 1_000_000, "tx_bytes": 500_000}}, ["wan"], 100.0)
        after = models.read_counters({"wan": {"rx_bytes": 3_500_000, "tx_bytes": 750_000}}, ["wan"], 110.0)
        self.assertEqual(models.speeds(before, after), (2.0, 0.2))
        self.assertEqual(models.speeds({}, after), (None, None))
        reset = models.read_counters({"wan": {"rx_bytes": 10, "tx_bytes": 10}}, ["wan"], 120.0)
        self.assertEqual(models.speeds(after, reset), (None, None))

    def test_internet_from_health_check(self) -> None:
        health = {"Internet": {"wan": {"status": "up", "latency": 5.61, "jitter": 0.03, "packet_loss": 0},
                               "wan2": {"status": "disable"}}}
        internet = models.internet_status(health, None, {}, ["wan"])
        self.assertTrue(internet.up)
        self.assertEqual((internet.source, internet.latency, internet.loss), ("health_check", 5.6, 0.0))

    def test_internet_down_from_link_monitor(self) -> None:
        monitor = {"wan-mon": {"wan": {"status": "die", "latency": 0, "packet_loss": 100}}}
        internet = models.internet_status(None, monitor, {}, ["wan"])
        self.assertFalse(internet.up)
        self.assertIsNone(internet.latency)

    def test_internet_from_link(self) -> None:
        self.assertTrue(models.internet_status({}, {}, {"wan": {"link": True}}, ["wan"]).up)
        self.assertFalse(models.internet_status({}, {}, {"wan": {"link": False}}, ["wan"]).up)
        self.assertIsNone(models.internet_status({}, {}, {}, []).up)

    def test_usage(self) -> None:
        resources = {"cpu": [{"current": 7, "historical": {}}], "mem": [{"current": 41}], "session": [{"current": 1834}]}
        self.assertEqual(models.current_usage(resources, "cpu"), 7)
        self.assertEqual(models.current_usage(resources, "session"), 1834)
        self.assertIsNone(models.current_usage(None, "cpu"))


class FirmwareTest(unittest.TestCase):
    def test_patch_of_own_branch(self) -> None:
        firmware = models.firmware_info(
            {
                "current": {"version": "v7.6.6", "major": 7, "minor": 6, "patch": 6, "build": 3652},
                "available": [
                    {"version": "v7.6.7", "major": 7, "minor": 6, "patch": 7, "build": 3700},
                    {"version": "v8.0.1", "major": 8, "minor": 0, "patch": 1},
                    {"version": "v7.4.11", "major": 7, "minor": 4, "patch": 11},
                ],
            },
            "v7.6.6",
        )
        self.assertEqual((firmware.installed, firmware.latest, firmware.newest), ("7.6.6", "7.6.7", "8.0.1"))
        self.assertTrue(firmware.checked)

    def test_up_to_date_and_unchecked(self) -> None:
        firmware = models.firmware_info({"current": {"version": "v7.6.6"}, "available": []}, "v7.6.6")
        self.assertEqual(firmware.latest, "7.6.6")
        unchecked = models.firmware_info(None, "v7.6.6")
        self.assertEqual((unchecked.installed, unchecked.latest, unchecked.checked), ("7.6.6", None, False))

    def test_release_notes(self) -> None:
        self.assertEqual(
            models.release_notes_url("7.6.7"), "https://docs.fortinet.com/document/fortigate/7.6.7/fortios-release-notes"
        )


class LicenseTest(unittest.TestCase):
    RESULTS = {
        "fortiguard": {"type": "cloud_service_status", "connected": True, "fortigate_wan_ip": "198.51.100.1"},
        "forticare": {
            "status": "registered",
            "account": "someone@example.com",
            "support": {"hardware": {"status": "licensed", "expires": NOW + 20 * 86400},
                        "enhanced": {"status": "licensed", "expires": NOW + 20 * 86400}},
        },
        "antivirus": {"status": "licensed", "expires": NOW + 200 * 86400},
        "ips": {"status": "expired", "expires": NOW - 86400},
        "appctrl": {"status": "licensed", "expires": NOW + 20 * 86400},
        "web_filtering": {"status": "no_license"},
    }

    def test_parse(self) -> None:
        licenses = models.parse_licenses(self.RESULTS)
        self.assertEqual(
            [item.key for item in licenses],
            ["ips", "appctrl", "forticare_hardware", "forticare_enhanced", "antivirus"],
        )
        self.assertEqual(models.next_expiry(licenses, NOW).expires, NOW + 20 * 86400)

    def test_expiring_and_message(self) -> None:
        licenses = models.parse_licenses(self.RESULTS)
        groups = models.expiring(licenses, NOW, 30)
        self.assertEqual(list(groups), [NOW + 20 * 86400])
        message = models.license_message(groups[NOW + 20 * 86400], NOW + 20 * 86400, NOW)
        self.assertEqual(message["title"], "License expires soon")
        self.assertIn("in 20 days", message["message"])
        self.assertIn("Application control", message["message"])
        self.assertEqual(models.expiring(licenses, NOW, 0), {})


class SwitchTest(unittest.TestCase):
    def test_parse(self) -> None:
        switches = models.parse_switches(SWITCH_STATUS)
        self.assertEqual(len(switches), 1)
        switch = switches[0]
        self.assertEqual((switch.id, switch.model, switch.connected, switch.ports_up), ("S124FTEST0000001", "S124FN", True, 2))
        self.assertEqual([port.name for port in switch.ports], ["port2", "port5", "port10"])
        port5 = switch.ports[1]
        self.assertEqual((port5.rx, port5.tx, port5.errors), (2000, 1000, 3))
        self.assertTrue(switch.ports[0].uplink)

    def test_row_has_devices_on_ports(self) -> None:
        switch = models.parse_switches(SWITCH_STATUS)[0]
        devices = models.merge_devices(INVENTORY, DHCP, ARP, [], NOW)
        row = models.switch_row(switch, devices.values(), {"00:11:22:33:44:55": "PlayStation"})
        port5 = next(port for port in row["ports"] if port["name"] == "port5")
        self.assertEqual(port5["devices"], [{"mac": "00:11:22:33:44:55", "name": "PlayStation", "online": False}])


    def test_row_network_and_traffic(self) -> None:
        networks = models.parse_networks(CONFIG)
        rates = models.PortRates()
        status = [{**SWITCH_STATUS[0], "port_stats": {}}]
        first = {"port5": {"rx-bytes": 1_000_000, "tx-bytes": 1_000_000}, "port2": {"rx-bytes": 0, "tx-bytes": 0}}
        later = {"port5": {"rx-bytes": 1_250_000, "tx-bytes": 3_500_000}, "port2": {"rx-bytes": 2_500_000, "tx-bytes": 250_000}}
        for at, stats in ((100.0, first), (110.0, later)):
            switch = models.parse_switches(status, [{"serial": "S124FTEST0000001", "ports": stats}])[0]
            rates.update(models.switch_counters([switch], at))
        ports = {port["name"]: port for port in models.switch_row(switch, [], {}, networks, rates.rates)["ports"]}
        self.assertEqual((ports["port5"]["network_label"], ports["port5"]["vlan_id"]), ("Thuis", None))
        # To the device is a download; on the cable to the FortiGate it is the other way around.
        self.assertEqual((ports["port5"]["download"], ports["port5"]["upload"]), (2.0, 0.2))
        self.assertEqual((ports["port2"]["download"], ports["port2"]["upload"]), (2.0, 0.2))
        self.assertIsNone(ports["port10"]["download"])
        self.assertFalse(ports["port2"]["isl"])

    def test_cable_to_another_switch(self) -> None:
        port = {"interface": "port1", "status": "up", "isl_peer_device_name": "S124FTEST0000002"}
        switch = models.parse_switches([{"switch-id": "S124FTEST0000001", "status": "Connected", "ports": [port]}])[0]
        self.assertTrue(switch.ports[0].uplink)
        self.assertTrue(switch.ports[0].isl)

    def test_uplink_stays_while_fortios_leaves_it_out(self) -> None:
        def read(**port: object) -> models.Switch:
            ports = [{"interface": "port1", "status": "up", **port}, {"interface": "port2", "status": "up"}]
            return models.parse_switches([{"switch-id": "S124FTEST0000001", "status": "Connected", "ports": ports}])[0]

        def ports(at: float, **port: object) -> list[tuple[bool, bool]]:
            switch = read(**port)
            uplinks.update([switch], at)
            return [(item.uplink, item.isl) for item in switch.ports]

        nothing = (False, False)
        uplinks = models.Uplinks()
        self.assertEqual(ports(0.0), [nothing, nothing])
        self.assertEqual(ports(30.0, fgt_peer_port_name="a"), [(True, False), nothing])
        self.assertEqual(ports(60.0, fgt_peer_port_name=""), [(True, False), nothing])
        # The cable is out: another device in this port is no uplink.
        self.assertEqual(ports(90.0, status="down"), [nothing, nothing])
        self.assertEqual(ports(120.0), [nothing, nothing])
        self.assertEqual(ports(150.0, isl_peer_device_name="S124FTEST0000002"), [(True, True), nothing])
        self.assertEqual(ports(180.0), [(True, True), nothing])
        self.assertEqual(ports(150.0 + models.Uplinks.KEEP_SECONDS), [nothing, nothing])

    def test_port_stats_shapes(self) -> None:
        stat = {"rx-bytes": 1, "tx-bytes": 2}
        name = "S124FTEST0000001"
        for results in (
            {name: {"port1": stat}},
            {name: {"ports": {"port1": stat}}},
            [{"switch_id": name, "ports": {"port1": stat}}],
            [{"serial": name, "port_stats": [{"interface": "port1", **stat}]}],
            [{"switch-id": name, "port": "port1", **stat}],
        ):
            self.assertEqual(models.parse_port_stats(results)[name]["port1"]["tx-bytes"], 2, results)
        for results in (None, [], {}, "x", [{"ports": 5}], {name: {"ports": None}}, [{"switch-id": name, "ports": [1, "x"]}]):
            self.assertEqual(models.parse_port_stats(results), {}, results)

    def test_rates_stay_while_the_counters_stand_still(self) -> None:
        rates = models.PortRates()
        counter = models.Counter
        rates.update({"a/1": counter(0, 0, 0.0)})
        rates.update({"a/1": counter(1_250_000, 0, 10.0)})
        self.assertEqual(rates.rates["a/1"], (1.0, 0.0))
        rates.update({"a/1": counter(1_250_000, 0, 40.0)})
        self.assertEqual(rates.rates["a/1"], (1.0, 0.0))
        self.assertEqual(rates.update({}), rates.rates)
        # The time in between counts too: 60 seconds since the last movement.
        rates.update({"a/1": counter(8_750_000, 0, 70.0)})
        self.assertEqual(rates.rates["a/1"], (1.0, 0.0))
        # Nothing for five minutes is really nothing.
        rates.update({"a/1": counter(8_750_000, 0, 370.0)})
        self.assertEqual(rates.rates["a/1"], (0.0, 0.0))


class GatePortTest(unittest.TestCase):
    CONFIG = [
        {"name": "wan", "alias": "Internet", "role": "wan", "type": "physical"},
        {"name": "lan2", "role": "lan", "type": "physical"},
        {"name": "lan1", "role": "lan", "type": "physical"},
        {"name": "a", "alias": "", "role": "undefined", "type": "physical"},
        {"name": "modem", "type": "physical"},
        {"name": "iot", "alias": "IoT", "type": "vlan", "vlanid": 30, "interface": "fortilink"},
        {"name": "fortilink", "type": "aggregate", "fortilink": "enable", "member": [{"interface-name": "a"}]},
    ]

    @staticmethod
    def interfaces(rx: int, tx: int) -> dict:
        busy = {"link": True, "speed": 1000, "ip": "198.51.100.7", "tx_errors": 0, "rx_errors": 1}
        return {
            "wan": {**busy, "rx_bytes": rx, "tx_bytes": tx},
            "a": {**busy, "rx_bytes": tx, "tx_bytes": rx},
            "lan1": {"link": False, "speed": 1000},
            "lan2": {},
            "modem": {"link": False},
            "iot": {"link": True},
            "unknown": {"link": True},
        }

    def test_ports(self) -> None:
        networks = models.parse_networks(self.CONFIG)
        interfaces = self.interfaces(3_500_000, 750_000)
        names = models.gate_port_names(networks, interfaces)
        self.assertEqual(names, ["a", "lan1", "lan2", "wan"])
        before = models.read_counters(self.interfaces(1_000_000, 500_000), names, 100.0)
        after = models.read_counters(interfaces, names, 110.0)
        ports = {port.name: port for port in models.gate_ports(networks, interfaces, ["wan"], before, after)}
        self.assertEqual((ports["wan"].up, ports["wan"].speed, ports["wan"].network_label), (True, 1000, "Internet"))
        self.assertEqual((ports["wan"].download, ports["wan"].upload, ports["wan"].errors), (2.0, 0.2, 1))
        # The same traffic on its way to the switch has the same direction.
        self.assertEqual((ports["a"].download, ports["a"].upload), (2.0, 0.2))
        self.assertEqual((ports["a"].uplink, ports["a"].network_label), (True, "fortilink"))
        self.assertEqual((ports["lan1"].up, ports["lan1"].speed, ports["lan1"].download), (False, None, None))
        self.assertFalse(ports["wan"].uplink)

    def test_no_addresses_in_the_row(self) -> None:
        networks = models.parse_networks(self.CONFIG)
        interfaces = self.interfaces(1, 1)
        row = models.gate_row("FortiGate 40F", models.gate_ports(networks, interfaces, ["wan"], {}, {}))
        self.assertEqual([port["name"] for port in row["ports"]], ["a", "lan1", "lan2", "wan"])
        self.assertNotIn("198.51.100.7", str(row))

    def test_without_configuration(self) -> None:
        self.assertEqual(models.gate_ports({}, self.interfaces(1, 1), ["wan"], {}, {}), [])


class MessageTest(unittest.TestCase):
    def test_new_device(self) -> None:
        networks = models.parse_networks(CONFIG)
        devices = models.merge_devices(INVENTORY, DHCP, ARP, [], NOW)
        message = models.new_device_message(devices["02:00:00:aa:00:01"], networks, {})
        self.assertEqual(message["title"], "New device on your network")
        self.assertEqual(message["message"], "Test-iPhone (Apple iPhone) joined Thuis. It uses a private Wi-Fi address.")

    def test_outage(self) -> None:
        start = datetime(2026, 12, 19, 21, 3, tzinfo=UTC)
        message = models.outage_message(start, start + timedelta(minutes=12))
        self.assertEqual(message["message"], "The internet was down for 12 min (21:03–21:15).")
        long = models.outage_message(start, start + timedelta(hours=1, minutes=5))
        self.assertIn("1 h 5 min", long["message"])

    def test_firmware(self) -> None:
        message = models.firmware_message(models.Firmware("7.6.6", "7.6.7", "7.6.7", True))
        self.assertEqual(message["title"], "FortiOS 7.6.7 is available")


class ShapeTest(unittest.TestCase):
    def test_serial_numbers_are_left_out(self) -> None:
        self.assertEqual(models.shape({"S124FTEST0000001": {"transceivers": 1}}), {"<serial>": {"transceivers": "number"}})

    def test_no_values_and_masked_keys(self) -> None:
        result = models.shape(
            {"aa:bb:cc:dd:ee:ff": {"ip": "192.0.2.1"}, "list": [{"mac": "x", "n": 1, "b": True}], "e": ""}
        )
        self.assertEqual(result, {"<address>": {"ip": "str"}, "list": [1, {"mac": "str", "n": "number", "b": "bool"}],
                                  "e": "str(empty)"})
        self.assertNotIn("192.0.2.1", repr(models.shape(LicenseTest.RESULTS)))
        self.assertNotIn("example.com", repr(models.shape(LicenseTest.RESULTS)))

    def test_versions(self) -> None:
        self.assertEqual(models.parse_version("v7.6.6 build3652 (Mature)"), (7, 6, 6))
        self.assertIsNone(models.parse_version("unknown"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
