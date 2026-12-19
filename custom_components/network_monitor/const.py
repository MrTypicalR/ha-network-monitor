"""Constants of Network Monitor."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "network_monitor"

# The connection, in the entry's data.
CONF_VDOM = "vdom"
CONF_FINGERPRINT = "fingerprint"
DEFAULT_PORT = 443
DEFAULT_VDOM = "root"

# The options.
CONF_SCAN_INTERVAL = "scan_interval"
CONF_NOTIFY_DEVICES = "notify_devices"
CONF_NOTIFY_NEW_DEVICE = "notify_new_device"
CONF_NOTIFY_INTERNET = "notify_internet"
CONF_NOTIFY_FIRMWARE = "notify_firmware"
CONF_LICENSE_DAYS = "license_days"
CONF_NOTIFY_PATH = "notify_open_path"
CONF_FOLLOWED = "followed"
CONF_NOTIFICATIONS = "notifications"

DEFAULT_SCAN_INTERVAL = 30
MIN_SCAN_INTERVAL = 15
MAX_SCAN_INTERVAL = 300
DEFAULT_LICENSE_DAYS = 30
MAX_LICENSE_DAYS = 120
MAX_FOLLOWED = 25

# How often the slower parts are read; the fast part (internet, load, the switches) every scan interval.
DEVICES_EVERY = timedelta(seconds=60)
CONFIG_EVERY = timedelta(minutes=10)
SLOW_EVERY = timedelta(hours=6)
RETRY_MISSING_EVERY = timedelta(hours=6)

# An outage is reported once it lasted this long.
MIN_OUTAGE = timedelta(seconds=60)
KEEP_OUTAGES = 20
# A device that was new but has not been seen for this long is forgotten.
FORGET_NEW_AFTER = timedelta(days=30)

FRONTEND_URL_BASE = "/network_monitor_static"
CARD_FILENAME = "network-monitor-card.js"

EVENT_NEW_DEVICE = f"{DOMAIN}_new_device"
EVENT_INTERNET_DOWN = f"{DOMAIN}_internet_down"
EVENT_INTERNET_RESTORED = f"{DOMAIN}_internet_restored"
EVENT_FIRMWARE = f"{DOMAIN}_firmware_available"
EVENT_LICENSE = f"{DOMAIN}_license_expiring"

PUSH_KNOWN = "NETWORK_MONITOR_KNOWN"
