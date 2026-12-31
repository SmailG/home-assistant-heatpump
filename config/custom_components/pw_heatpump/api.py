"""Minimal Tuya OpenAPI client (simple mode: project Access ID/Secret) for shadow read and property issue."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import logging
import struct
import time
import uuid
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)
TOKEN_MARGIN_S = 120
REQUEST_TIMEOUT_S = 15
CONFIRM_POLL_S = 2
CONFIRM_TIMEOUT_S = 12  # the pump re-reports a changed DP within about 5 s (tested 2026-12-02)
WRITE_ATTEMPTS = 2
TOKEN_ERRORS = {1010, 1011, 1012}  # expired / invalid / bad status (Tuya "Global Error Codes"); refused before the request is acted on


def decode_ints(b64: str) -> list[int]:
    raw = base64.b64decode(b64)
    return list(struct.unpack(">%di" % (len(raw) // 4), raw))


def encode_ints(values: list[int]) -> str:
    return base64.b64encode(struct.pack(">%di" % len(values), *values)).decode()


class TuyaError(Exception):
    """Tuya answered success=false."""


class TuyaTokenError(TuyaError):
    """Tuya refused the access token."""


class TuyaOpenAPI:
    def __init__(self, session: aiohttp.ClientSession, endpoint: str, access_id: str, secret: str, dev_id: str):
        self._session, self._ep = session, endpoint.rstrip("/")
        self._aid, self._sec, self._dev = access_id, secret, dev_id
        self._token, self._token_exp = "", 0.0
        self._lock = asyncio.Lock()
        self._param_lock = asyncio.Lock()

    def _headers(self, method: str, path: str, body: bytes, token: str) -> dict[str, str]:
        t, nonce = str(int(time.time() * 1000)), uuid.uuid4().hex
        s2s = f"{method}\n{hashlib.sha256(body).hexdigest()}\n\n{path}"
        sign = hmac.new(self._sec.encode(), (self._aid + token + t + nonce + s2s).encode(),
                        hashlib.sha256).hexdigest().upper()
        h = {"client_id": self._aid, "t": t, "nonce": nonce, "sign": sign,
             "sign_method": "HMAC-SHA256", "Content-Type": "application/json"}
        if token:
            h["access_token"] = token
        return h

    async def _call(self, method: str, path: str, body: Any = None, token: str = "") -> Any:
        raw = json.dumps(body).encode() if body is not None else b""
        async with self._session.request(
            method, self._ep + path, data=raw or None, headers=self._headers(method, path, raw, token),
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_S),
        ) as resp:
            data = await resp.json(content_type=None)
        if not data.get("success"):
            error = TuyaTokenError if data.get("code") in TOKEN_ERRORS else TuyaError
            raise error(f"{path.split('?')[0]}: {data.get('code')} {data.get('msg')}")
        return data.get("result")

    async def _call_with_token(self, method: str, path: str, body: Any = None) -> Any:
        """Call with the cached token; when Tuya refuses it before its stated end (12-30 22:00:01), fetch a new one and repeat once.
        No lock: two calls refused together both ask, and Tuya answers a repeated request with the same token (tested 12-31 03:55)."""
        token = await self._get_token()
        try:
            return await self._call(method, path, body, token=token)
        except TuyaTokenError as err:
            _LOGGER.warning("Tuya refused the access token, asking for a new one: %s", err)
            if self._token == token:  # not already replaced by a call running beside this one
                self._token = ""
            return await self._call(method, path, body, token=await self._get_token())

    async def _get_token(self) -> str:
        if self._token and time.time() < self._token_exp:
            return self._token
        res = await self._call("GET", "/v1.0/token?grant_type=1")
        self._token = res["access_token"]
        self._token_exp = time.time() + int(res.get("expire_time", 3600)) - TOKEN_MARGIN_S
        return self._token

    async def get_shadow(self, codes: list[str] | None = None) -> dict[int, Any]:
        """Return {dp_id: value} from the device shadow."""
        path = f"/v2.0/cloud/thing/{self._dev}/shadow/properties"
        if codes:
            path += "?codes=" + ",".join(codes)
        res = await self._call_with_token("GET", path)
        return {p["dp_id"]: p["value"] for p in res.get("properties", [])}

    async def issue(self, props: dict[str, Any]) -> None:
        async with self._lock:
            await self._call_with_token("POST", f"/v2.0/cloud/thing/{self._dev}/shadow/properties/issue",
                                        {"properties": json.dumps(props)})

    async def set_param(self, group_code: str, group_dp: int, index: int, value: int) -> list[int]:
        """Read-modify-write one value of a raw int32 parameter group and wait until the shadow shows it. Returns the array read back.

        The shadow lags a write by seconds, so the lock is held until the value reads back: a second write that starts
        earlier would send the old array and undo this one (12-20 11:22:59). The lock covers Home Assistant only, not
        the app, the display or tools/param_write.py. A write repeated after a refused token sends the array read before it, up to
        about 30 s older (a refused call and a token request, 15 s at most each).
        """
        value = int(value)
        async with self._param_lock:
            arr = await self._read_group(group_code, group_dp)
            if index >= len(arr):
                raise TuyaError(f"{group_code} has {len(arr)} values, no index {index}")
            before = arr[index]
            for _attempt in range(WRITE_ATTEMPTS):
                if arr[index] == value:
                    break
                if arr[index] != before:  # changed by the app or the display meanwhile: theirs stands
                    break
                arr[index] = value
                await self.issue({group_code: encode_ints(arr)})
                arr = await self._wait_for(group_code, group_dp, index, value)
            if arr[index] != value:
                raise TuyaError(f"{group_code}[{index}] reads {arr[index]} after writing {value}")
            return arr

    async def _read_group(self, group_code: str, group_dp: int) -> list[int]:
        return decode_ints((await self.get_shadow([group_code]))[group_dp])

    async def _wait_for(self, group_code: str, group_dp: int, index: int, value: int) -> list[int]:
        """Poll until the index reads value or the timeout passes; return the last array read."""
        deadline = time.monotonic() + CONFIRM_TIMEOUT_S
        while True:
            await asyncio.sleep(CONFIRM_POLL_S)
            arr = await self._read_group(group_code, group_dp)
            if arr[index] == value or time.monotonic() >= deadline:
                return arr
