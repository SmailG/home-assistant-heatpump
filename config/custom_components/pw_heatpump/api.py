"""Minimal Tuya OpenAPI client (simple mode: project Access ID/Secret) for shadow read and property issue."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import struct
import time
import uuid
from typing import Any

import aiohttp

TOKEN_MARGIN_S = 120
REQUEST_TIMEOUT_S = 15


def decode_ints(b64: str) -> list[int]:
    raw = base64.b64decode(b64)
    return list(struct.unpack(">%di" % (len(raw) // 4), raw))


def encode_ints(values: list[int]) -> str:
    return base64.b64encode(struct.pack(">%di" % len(values), *values)).decode()


class TuyaError(Exception):
    """Tuya answered success=false."""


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
            raise TuyaError(f"{path.split('?')[0]}: {data.get('code')} {data.get('msg')}")
        return data.get("result")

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
        res = await self._call("GET", path, token=await self._get_token())
        return {p["dp_id"]: p["value"] for p in res.get("properties", [])}

    async def issue(self, props: dict[str, Any]) -> None:
        async with self._lock:
            await self._call("POST", f"/v2.0/cloud/thing/{self._dev}/shadow/properties/issue",
                             {"properties": json.dumps(props)}, token=await self._get_token())

    async def set_param(self, group_code: str, group_dp: int, index: int, value: int) -> list[int]:
        """Read-modify-write one value of a raw int32 parameter group. Returns the array sent."""
        async with self._param_lock:
            current = (await self.get_shadow([group_code]))[group_dp]
            arr = decode_ints(current)
            if index >= len(arr):
                raise TuyaError(f"{group_code} has {len(arr)} values, no index {index}")
            arr[index] = int(value)
            await self.issue({group_code: encode_ints(arr)})
            return arr
