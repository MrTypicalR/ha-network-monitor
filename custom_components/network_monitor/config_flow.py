"""Config flow for Network Monitor: where the FortiGate is, its API key, its certificate; and the options."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any
from urllib.parse import urlsplit

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow, OptionsFlowWithReload
from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_PORT, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    DeviceSelector,
    DeviceSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util.ssl import get_default_no_verify_context

from .api import (
    FortiOSAuthError,
    FortiOSCertificateError,
    FortiOSClient,
    FortiOSConnectionError,
    FortiOSError,
    FortiOSPermissionError,
    async_fetch_fingerprint,
    format_fingerprint,
)
from .const import (
    CONF_FINGERPRINT,
    CONF_FOLLOWED,
    CONF_LICENSE_DAYS,
    CONF_NOTIFICATIONS,
    CONF_NOTIFY_DEVICES,
    CONF_NOTIFY_FIRMWARE,
    CONF_NOTIFY_INTERNET,
    CONF_NOTIFY_NEW_DEVICE,
    CONF_NOTIFY_PATH,
    CONF_SCAN_INTERVAL,
    CONF_VDOM,
    DEFAULT_LICENSE_DAYS,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_VDOM,
    DOMAIN,
    MAX_LICENSE_DAYS,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)
from .coordinator import model_name
from .watch import notification_options

_LOGGER = logging.getLogger(__name__)

CONF_TRUST = "trust"


def split_host(value: str, port: int) -> tuple[str, int]:
    """The host and port from what was typed: 192.0.2.1, 192.0.2.1:8443 or https://fw.example:8443/ng."""
    value = value.strip()
    if "://" not in value:
        value = f"https://{value}"
    parts = urlsplit(value)
    host = parts.hostname or value
    try:
        typed_port = parts.port
    except ValueError:
        typed_port = None
    return host, int(typed_port or port or DEFAULT_PORT)


def make_client(hass: HomeAssistant, data: Mapping[str, Any]) -> FortiOSClient:
    """A client from the entry's data."""
    vdom = str(data.get(CONF_VDOM) or "").strip()
    return FortiOSClient(
        async_get_clientsession(hass),
        data[CONF_HOST],
        int(data.get(CONF_PORT) or DEFAULT_PORT),
        data[CONF_API_KEY],
        verify_ssl=bool(data.get(CONF_VERIFY_SSL)),
        fingerprint=data.get(CONF_FINGERPRINT),
        vdom=None if vdom in ("", DEFAULT_VDOM) else vdom,
    )


async def validate(hass: HomeAssistant, data: Mapping[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Ask the FortiGate who it is: (what it says, the error key)."""
    try:
        reply = await make_client(hass, data).get("monitor/system/status")
    except FortiOSAuthError:
        return {}, "invalid_auth"
    except FortiOSPermissionError:
        return {}, "no_permission"
    except FortiOSCertificateError:
        return {}, "certificate"
    except FortiOSConnectionError:
        return {}, "cannot_connect"
    except FortiOSError:
        _LOGGER.exception("The FortiGate gave an unexpected answer")
        return {}, "unknown"
    status = reply.results if isinstance(reply.results, dict) else {}
    if not reply.serial:
        return {}, "not_fortigate"
    return {
        "serial": reply.serial,
        "hostname": status.get("hostname"),
        "model": model_name(status),
        "version": reply.version,
    }, None


class NetworkMonitorConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a FortiGate."""

    VERSION = 1

    def __init__(self) -> None:
        """Nothing yet."""
        self._data: dict[str, Any] = {}
        self._fingerprint: str | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """The options."""
        return NetworkMonitorOptionsFlow()

    def _connection_schema(self, defaults: Mapping[str, Any], with_key: bool = True) -> vol.Schema:
        fields: dict[Any, Any] = {
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): TextSelector(),
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): NumberSelector(
                NumberSelectorConfig(min=1, max=65535, step=1, mode=NumberSelectorMode.BOX)
            ),
        }
        if with_key:
            fields[vol.Required(CONF_API_KEY)] = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
        fields[vol.Optional(CONF_VERIFY_SSL, default=defaults.get(CONF_VERIFY_SSL, False))] = BooleanSelector()
        fields[vol.Optional(CONF_VDOM, default=defaults.get(CONF_VDOM, DEFAULT_VDOM))] = TextSelector()
        return vol.Schema(fields)

    async def _read_fingerprint(self, errors: dict[str, str]) -> bool:
        """Read the certificate the FortiGate shows now."""
        try:
            self._fingerprint = await async_fetch_fingerprint(
                self._data[CONF_HOST], int(self._data[CONF_PORT]), get_default_no_verify_context()
            )
        except FortiOSError:
            errors["base"] = "cannot_connect"
            return False
        return True

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Where the FortiGate is and its API key."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host, port = split_host(str(user_input[CONF_HOST]), int(user_input.get(CONF_PORT) or DEFAULT_PORT))
            self._data = {
                CONF_HOST: host,
                CONF_PORT: port,
                CONF_API_KEY: str(user_input[CONF_API_KEY]).strip(),
                CONF_VERIFY_SSL: bool(user_input.get(CONF_VERIFY_SSL)),
                CONF_VDOM: str(user_input.get(CONF_VDOM) or DEFAULT_VDOM).strip() or DEFAULT_VDOM,
            }
            if self._data[CONF_VERIFY_SSL]:
                return await self._async_finish(errors, "user")
            if await self._read_fingerprint(errors):
                return await self.async_step_certificate()
        return self.async_show_form(
            step_id="user", data_schema=self._connection_schema(self._data or user_input or {}), errors=errors
        )

    async def async_step_certificate(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the certificate's fingerprint and ask to trust it."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input.get(CONF_TRUST):
                errors["base"] = "not_trusted"
            else:
                self._data[CONF_FINGERPRINT] = self._fingerprint
                return await self._async_finish(errors, "certificate")
        return self.async_show_form(
            step_id="certificate",
            data_schema=vol.Schema({vol.Required(CONF_TRUST, default=False): BooleanSelector()}),
            description_placeholders={"fingerprint": format_fingerprint(self._fingerprint or "")},
            errors=errors,
        )

    async def _async_finish(self, errors: dict[str, str], step: str) -> ConfigFlowResult:
        info, error = await validate(self.hass, self._data)
        if error is None:
            await self.async_set_unique_id(info["serial"])
            self._abort_if_unique_id_configured(updates=self._data)
            title = info.get("hostname") or info.get("model") or "FortiGate"
            return self.async_create_entry(title=title, data=self._data, options=default_options())
        errors["base"] = error
        if step == "certificate":
            return self.async_show_form(
                step_id="certificate",
                data_schema=vol.Schema({vol.Required(CONF_TRUST, default=True): BooleanSelector()}),
                description_placeholders={"fingerprint": format_fingerprint(self._fingerprint or "")},
                errors=errors,
            )
        return self.async_show_form(step_id="user", data_schema=self._connection_schema(self._data), errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """The API key was refused, or the certificate changed."""
        self._data = dict(entry_data)
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A new API key (empty keeps the current one), and trust the certificate the FortiGate shows now."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if self._fingerprint is None and not self._data.get(CONF_VERIFY_SSL):
            await self._read_fingerprint(errors)
        changed = bool(
            not self._data.get(CONF_VERIFY_SSL)
            and self._fingerprint
            and self._fingerprint != str(entry.data.get(CONF_FINGERPRINT) or "")
        )
        if user_input is not None and not errors:
            key = str(user_input.get(CONF_API_KEY) or "").strip()
            if changed and not user_input.get(CONF_TRUST):
                errors["base"] = "not_trusted"
            else:
                data = {**entry.data, **({CONF_API_KEY: key} if key else {})}
                if not data.get(CONF_VERIFY_SSL) and self._fingerprint:
                    data[CONF_FINGERPRINT] = self._fingerprint
                info, error = await validate(self.hass, data)
                if error is None and info["serial"] != entry.unique_id:
                    error = "other_fortigate"
                if error is None:
                    return self.async_update_reload_and_abort(entry, data=data)
                errors["base"] = error
        fields: dict[Any, Any] = {
            vol.Optional(CONF_API_KEY): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
        }
        if changed:
            fields[vol.Required(CONF_TRUST, default=False)] = BooleanSelector()
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(fields),
            description_placeholders={
                "fingerprint": format_fingerprint(self._fingerprint or "") if changed else "-",
                "title": entry.title,
            },
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Another address or port, or another way to check the certificate. The API key stays."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host, port = split_host(str(user_input[CONF_HOST]), int(user_input.get(CONF_PORT) or DEFAULT_PORT))
            self._data = {
                **entry.data,
                CONF_HOST: host,
                CONF_PORT: port,
                CONF_VERIFY_SSL: bool(user_input.get(CONF_VERIFY_SSL)),
                CONF_VDOM: str(user_input.get(CONF_VDOM) or DEFAULT_VDOM).strip() or DEFAULT_VDOM,
            }
            if self._data[CONF_VERIFY_SSL]:
                self._data.pop(CONF_FINGERPRINT, None)
                return await self._async_reconfigure_finish(errors)
            if await self._read_fingerprint(errors):
                return await self.async_step_reconfigure_certificate()
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self._connection_schema(self._data or entry.data, with_key=False),
            errors=errors,
        )

    async def async_step_reconfigure_certificate(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Trust the certificate at the new address."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input.get(CONF_TRUST):
                errors["base"] = "not_trusted"
            else:
                self._data[CONF_FINGERPRINT] = self._fingerprint
                return await self._async_reconfigure_finish(errors)
        return self.async_show_form(
            step_id="reconfigure_certificate",
            data_schema=vol.Schema({vol.Required(CONF_TRUST, default=False): BooleanSelector()}),
            description_placeholders={"fingerprint": format_fingerprint(self._fingerprint or "")},
            errors=errors,
        )

    async def _async_reconfigure_finish(self, errors: dict[str, str]) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        info, error = await validate(self.hass, self._data)
        if error is None and info["serial"] != entry.unique_id:
            error = "other_fortigate"
        if error is None:
            return self.async_update_reload_and_abort(entry, data=self._data)
        errors["base"] = error
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self._connection_schema(self._data, with_key=False),
            errors=errors,
        )


def default_options() -> dict[str, Any]:
    """The options of a new entry."""
    return {
        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
        CONF_FOLLOWED: {},
        CONF_NOTIFICATIONS: {
            CONF_NOTIFY_DEVICES: [],
            CONF_NOTIFY_NEW_DEVICE: True,
            CONF_NOTIFY_INTERNET: True,
            CONF_NOTIFY_FIRMWARE: True,
            CONF_LICENSE_DAYS: DEFAULT_LICENSE_DAYS,
            CONF_NOTIFY_PATH: "",
        },
    }


class NetworkMonitorOptionsFlow(OptionsFlowWithReload):
    """How often to read, and the push messages. The devices you follow are kept as they are."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """One form."""
        options = dict(self.config_entry.options)
        if user_input is not None:
            notify = dict(user_input.get(CONF_NOTIFICATIONS) or {})
            try:
                days = int(notify.get(CONF_LICENSE_DAYS, DEFAULT_LICENSE_DAYS))
            except (TypeError, ValueError):
                days = DEFAULT_LICENSE_DAYS
            return self.async_create_entry(
                data={
                    **options,
                    CONF_SCAN_INTERVAL: int(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
                    CONF_NOTIFICATIONS: {
                        CONF_NOTIFY_DEVICES: list(notify.get(CONF_NOTIFY_DEVICES) or []),
                        CONF_NOTIFY_NEW_DEVICE: bool(notify.get(CONF_NOTIFY_NEW_DEVICE, True)),
                        CONF_NOTIFY_INTERNET: bool(notify.get(CONF_NOTIFY_INTERNET, True)),
                        CONF_NOTIFY_FIRMWARE: bool(notify.get(CONF_NOTIFY_FIRMWARE, True)),
                        CONF_LICENSE_DAYS: max(0, min(MAX_LICENSE_DAYS, days)),
                        CONF_NOTIFY_PATH: str(notify.get(CONF_NOTIFY_PATH) or "").strip(),
                    },
                }
            )
        notify = notification_options(options)
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL, default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL,
                        max=MAX_SCAN_INTERVAL,
                        step=5,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="s",
                    )
                ),
                vol.Required(CONF_NOTIFICATIONS): section(
                    vol.Schema(
                        {
                            vol.Optional(
                                CONF_NOTIFY_DEVICES, default=list(notify.get(CONF_NOTIFY_DEVICES) or [])
                            ): DeviceSelector(DeviceSelectorConfig(integration="mobile_app", multiple=True)),
                            vol.Optional(
                                CONF_NOTIFY_NEW_DEVICE, default=bool(notify.get(CONF_NOTIFY_NEW_DEVICE, True))
                            ): BooleanSelector(),
                            vol.Optional(
                                CONF_NOTIFY_INTERNET, default=bool(notify.get(CONF_NOTIFY_INTERNET, True))
                            ): BooleanSelector(),
                            vol.Optional(
                                CONF_NOTIFY_FIRMWARE, default=bool(notify.get(CONF_NOTIFY_FIRMWARE, True))
                            ): BooleanSelector(),
                            vol.Optional(
                                CONF_LICENSE_DAYS, default=notify.get(CONF_LICENSE_DAYS, DEFAULT_LICENSE_DAYS)
                            ): NumberSelector(
                                NumberSelectorConfig(
                                    min=0, max=MAX_LICENSE_DAYS, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="d"
                                )
                            ),
                            vol.Optional(
                                CONF_NOTIFY_PATH,
                                description={"suggested_value": notify.get(CONF_NOTIFY_PATH) or None},
                            ): TextSelector(),
                        }
                    ),
                    {"collapsed": False},
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
