"""A small client for the local REST API of a FortiGate (FortiOS 7.x).

Only GET requests: the integration reads, it never changes anything on the firewall. The API key goes in the
Authorization header (FortiOS 7.6 refuses it in the URL by default) and never in a log line.

Most FortiGates use their own self-signed certificate. Then the certificate is pinned: its SHA-256 fingerprint is
shown when you add the FortiGate, and every request checks that the FortiGate still shows that same certificate.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import hashlib
import ssl
from typing import Any

import aiohttp

REQUEST_TIMEOUT = 20


class FortiOSError(Exception):
    """The FortiGate could not answer this request."""


class FortiOSConnectionError(FortiOSError):
    """The FortiGate cannot be reached."""


class FortiOSAuthError(FortiOSError):
    """The API key was refused."""


class FortiOSPermissionError(FortiOSError):
    """The API key works, but its admin profile may not read this."""


class FortiOSNotFound(FortiOSError):
    """This FortiOS version does not have this endpoint, or there is nothing to show."""


class FortiOSCertificateError(FortiOSError):
    """The FortiGate shows another certificate than the one that was trusted, or an invalid one."""


@dataclass
class Reply:
    """What one request returned: the results, and what FortiOS says about itself next to them."""

    results: Any
    version: str = ""
    serial: str = ""
    build: int | None = None
    meta: dict[str, Any] = field(default_factory=dict)


def fingerprint_of(der: bytes) -> str:
    """The SHA-256 fingerprint of a certificate, as lowercase hex."""
    return hashlib.sha256(der).hexdigest()


def format_fingerprint(value: str) -> str:
    """AB:CD:... the way a browser and the FortiGate show a fingerprint."""
    value = value.replace(":", "").upper()
    return ":".join(value[i : i + 2] for i in range(0, len(value), 2))


async def async_fetch_fingerprint(host: str, port: int, context: ssl.SSLContext) -> str:
    """Connect once and read the certificate the FortiGate shows. The context must not verify it."""
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            _reader, writer = await asyncio.open_connection(host, port, ssl=context)
    except (OSError, TimeoutError, ssl.SSLError) as err:
        raise FortiOSConnectionError(f"Cannot connect: {err}") from err
    try:
        ssl_object = writer.get_extra_info("ssl_object")
        der = ssl_object.getpeercert(binary_form=True) if ssl_object is not None else None
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except (OSError, ssl.SSLError):
            pass
    if not der:
        raise FortiOSConnectionError("The FortiGate showed no certificate")
    return fingerprint_of(der)


class FortiOSClient:
    """Reads the monitor and configuration API of one FortiGate."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        api_key: str,
        *,
        verify_ssl: bool = False,
        fingerprint: str | None = None,
        vdom: str | None = None,
    ) -> None:
        """Remember where the FortiGate is and how to trust it."""
        self._session = session
        self._host = host
        self._port = int(port)
        self._api_key = api_key
        self._vdom = vdom or None
        if verify_ssl:
            self._ssl: bool | aiohttp.Fingerprint = True
        elif fingerprint:
            self._ssl = aiohttp.Fingerprint(bytes.fromhex(fingerprint.replace(":", "")))
        else:
            self._ssl = False

    @property
    def url(self) -> str:
        """The address of the FortiGate's own pages."""
        host = f"[{self._host}]" if ":" in self._host and not self._host.startswith("[") else self._host
        return f"https://{host}" if self._port == 443 else f"https://{host}:{self._port}"

    async def get(self, path: str, params: dict[str, str] | None = None) -> Reply:
        """GET /api/v2/<path> and return its results."""
        query = dict(params or {})
        if self._vdom and "vdom" not in query:
            query["vdom"] = self._vdom
        headers = {"Authorization": f"Bearer {self._api_key}", "Accept": "application/json"}
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.get(
                    f"{self.url}/api/v2/{path}", params=query, headers=headers, ssl=self._ssl
                ) as response:
                    status = response.status
                    try:
                        body = await response.json(content_type=None)
                    except (ValueError, aiohttp.ContentTypeError):
                        body = None
        except aiohttp.ServerFingerprintMismatch as err:
            raise FortiOSCertificateError("The FortiGate shows another certificate") from err
        except aiohttp.ClientConnectorCertificateError as err:
            raise FortiOSCertificateError(f"The certificate is not valid: {err.certificate_error}") from err
        except aiohttp.ClientSSLError as err:
            raise FortiOSCertificateError(f"TLS failed: {err}") from err
        except (aiohttp.ClientError, TimeoutError, OSError) as err:
            raise FortiOSConnectionError(f"{path}: {err.__class__.__name__}") from err
        return self._reply(path, status, body)

    def _reply(self, path: str, status: int, body: Any) -> Reply:
        """Turn the answer into a Reply, or into the error it stands for."""
        if isinstance(body, dict) and body.get("status") == "error":
            status = int(body.get("http_status") or (status if status >= 400 else 500))
        if status == 401:
            raise FortiOSAuthError("The API key was refused")
        if status == 403:
            raise FortiOSPermissionError(f"{path}: the admin profile may not read this")
        if status in (404, 405):
            raise FortiOSNotFound(f"{path}: not on this FortiGate")
        if status >= 400:
            raise FortiOSError(f"{path}: HTTP {status}")
        if isinstance(body, list):
            # With vdom=* FortiOS answers one block per VDOM: take ours, else the first.
            blocks = [block for block in body if isinstance(block, dict)]
            if not blocks:
                raise FortiOSError(f"{path}: empty answer")
            body = next((block for block in blocks if block.get("vdom") == (self._vdom or "root")), blocks[0])
        if not isinstance(body, dict):
            raise FortiOSError(f"{path}: no JSON in the answer")
        build = body.get("build")
        return Reply(
            results=body.get("results"),
            version=str(body.get("version") or ""),
            serial=str(body.get("serial") or ""),
            build=build if isinstance(build, int) else None,
            meta={key: body[key] for key in ("count", "total", "start", "vdom") if key in body},
        )
