"""Kommunikation mit dem Pelletofen.

Zwei Wege:
  * Lesen  - direkt vom Ofenmodul im LAN: GET http://<host>/log liefert eine
             Seite, in der zyklisch ein JSON-Block mit den Ofenwerten steht.
  * Steuern - ueber den Hersteller-Server: erst Login (Token), dann per
             WebSocket (Socket.IO v2 / Engine.IO v3) das Kommando senden. Den
             Signatur-Schluessel, den der Ofen verlangt, setzt der Server - wir
             muessen ihn nicht kennen.

Alles asynchron ueber aiohttp (in Home Assistant bereits vorhanden), daher
keine zusaetzlichen Python-Pakete noetig.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
from urllib.parse import urlencode

import aiohttp

_LOGGER = logging.getLogger(__name__)

# Findet den JSON-Block der Ofenwerte in der /log-Seite.
_DEVICE_RE = re.compile(r'\{"device"[^}]*"version":"[^"]+"[^}]*\}')


class PelletofenAuthError(Exception):
    """Login am Hersteller-Portal fehlgeschlagen (falsche Zugangsdaten)."""


class PelletofenConnError(Exception):
    """Ofenmodul oder Hersteller-Server nicht erreichbar."""


class PelletofenApi:
    """Kapselt Lesen und Steuern des Ofens."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        serial: str,
        email: str,
        password: str,
        portal: str,
    ) -> None:
        self._session = session
        self._host = self._with_scheme(host)
        self._serial = serial
        self._email = email
        self._password = password
        self._portal = self._with_scheme(portal)

    @staticmethod
    def _with_scheme(url: str) -> str:
        """Ergaenzt http:// falls kein Schema angegeben ist (z. B. reine IP)."""
        url = url.strip().rstrip("/")
        if "://" not in url:
            url = f"http://{url}"
        return url

    # --- Lesen ----------------------------------------------------------
    async def async_poll(self) -> dict:
        """Ofenwerte vom lokalen Modul holen und als dict zurueckgeben."""
        url = f"{self._host}/log"
        try:
            async with self._session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                text = await resp.text()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise PelletofenConnError(f"Ofenmodul nicht erreichbar: {err}") from err

        matches = _DEVICE_RE.findall(text)
        if not matches:
            raise PelletofenConnError("Keine Ofenwerte in der /log-Seite gefunden")
        try:
            return json.loads(matches[-1])
        except json.JSONDecodeError as err:
            raise PelletofenConnError(f"Ofenwerte nicht lesbar: {err}") from err

    # --- Steuern --------------------------------------------------------
    async def async_login(self) -> str:
        """Am Hersteller-Portal anmelden und das Token zurueckgeben."""
        url = f"{self._portal}/api/login"
        payload = {"email": self._email, "password": self._password}
        try:
            async with self._session.post(
                url, json=payload, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status in (401, 403):
                    raise PelletofenAuthError("Zugangsdaten abgelehnt")
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise PelletofenConnError(f"Portal nicht erreichbar: {err}") from err

        token = data.get("token")
        if isinstance(token, dict):
            token = token.get("value") or token.get("token") or token.get("accessToken")
        token = token or data.get("accessToken") or data.get("access_token") or data.get("jwt")
        if not token:
            raise PelletofenAuthError("Kein Token in der Login-Antwort")
        return token

    async def async_set_temp(self, value: int) -> None:
        """Solltemperatur setzen."""
        await self._async_command("set_temp", int(value))

    async def async_power(self, on: bool) -> None:
        """Ofen starten (on) oder stoppen (off)."""
        await self._async_command("power", "on" if on else "off")

    async def _async_command(self, cmd: str, value) -> None:
        """Login holen und Kommando ueber den Server-WebSocket senden."""
        token = await self.async_login()
        payload = {"cmd": cmd, "value": value, "serialNumber": self._serial}

        scheme, _, host = self._portal.partition("://")
        ws_scheme = "wss" if scheme == "https" else "ws"
        query = urlencode({"EIO": "3", "transport": "websocket", "token": token})
        ws_url = f"{ws_scheme}://{host}/socket.io/?{query}"

        try:
            async with self._session.ws_connect(
                ws_url, timeout=aiohttp.ClientTimeout(total=15)
            ) as ws:
                connected = False
                deadline = asyncio.get_event_loop().time() + 12
                while asyncio.get_event_loop().time() < deadline:
                    try:
                        msg = await ws.receive(timeout=8)
                    except asyncio.TimeoutError:
                        break
                    if msg.type != aiohttp.WSMsgType.TEXT:
                        if msg.type in (
                            aiohttp.WSMsgType.CLOSED,
                            aiohttp.WSMsgType.ERROR,
                        ):
                            break
                        continue
                    data = msg.data
                    if data == "2":                      # Engine.IO ping
                        await ws.send_str("3")           # pong
                        continue
                    if data.startswith("40"):            # Socket.IO verbunden
                        connected = True
                        await ws.send_str("42" + json.dumps(["commands", payload]))
                        # kurz warten, damit der Server das Kommando verarbeitet
                        await asyncio.sleep(2.5)
                        break
                    if data.startswith("44"):            # Verbindung abgelehnt
                        raise PelletofenAuthError(
                            f"Server lehnt Anmeldung ab: {data[2:200]}"
                        )
                if not connected:
                    raise PelletofenConnError("WebSocket nicht verbunden (Token/Server pruefen)")
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            # Fehlertext/Traceback NICHT uebernehmen: die WebSocket-URL (und damit
            # das Token) steckt dort drin. Nur den Fehlertyp melden.
            raise PelletofenConnError(
                f"Steuerbefehl fehlgeschlagen ({type(err).__name__})"
            ) from None
