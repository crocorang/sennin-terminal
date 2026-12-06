#!/usr/bin/env python3
"""Fetch live ticker data and write data/ticker.json.

Uses only the Python standard library and no API keys.
If any fetch fails or the payload is incomplete, the file is left unchanged.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "ticker.json"

PRICE_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=bitcoin,ethereum&vs_currencies=usd&include_24hr_change=true"
)
GLOBAL_URL = "https://api.coingecko.com/api/v3/global"
FNG_URL = "https://api.alternative.me/fng/"
UA = "SenninTerminalTicker/1.0 (+https://terminal.sennin.me)"
TIMEOUT = 20


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": UA, "Accept": "application/json"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
        if res.status != 200:
            raise RuntimeError(f"{url} returned HTTP {res.status}")
        return json.loads(res.read().decode("utf-8"))


def as_float(value, label: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"bad {label}: {value!r}") from exc


def build_payload() -> dict:
    price = fetch_json(PRICE_URL)
    global_data = fetch_json(GLOBAL_URL)
    fng = fetch_json(FNG_URL)

    btc = price.get("bitcoin") or {}
    eth = price.get("ethereum") or {}
    market = (global_data.get("data") or {}).get("total_market_cap") or {}
    change = (global_data.get("data") or {}).get("market_cap_change_percentage_24h_usd")
    fng_row = (fng.get("data") or [None])[0] or {}

    payload = {
        "updated": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "btc": {
            "usd": as_float(btc.get("usd"), "btc.usd"),
            "change_24h": as_float(btc.get("usd_24h_change"), "btc.change_24h"),
        },
        "eth": {
            "usd": as_float(eth.get("usd"), "eth.usd"),
            "change_24h": as_float(eth.get("usd_24h_change"), "eth.change_24h"),
        },
        "market_cap": {
            "usd": as_float(market.get("usd"), "market_cap.usd"),
            "change_24h": as_float(change, "market_cap.change_24h"),
        },
        "fear_greed": {
            "value": int(as_float(fng_row.get("value"), "fear_greed.value")),
            "label": str(fng_row.get("value_classification") or "").strip(),
        },
    }
    if not payload["fear_greed"]["label"]:
        raise RuntimeError("missing Fear and Greed label")
    return payload


def main() -> int:
    try:
        payload = build_payload()
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, RuntimeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"fetch failed, not writing: {exc}", file=sys.stderr)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
