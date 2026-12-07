#!/usr/bin/env python3
"""Build public data/tools.json from the v2 research list.

One-line switch: set INCLUDE_BITCOIN_ORG to False to drop Bitcoin.org
and Bitcoin.org Avoid Scams (126 entries instead of 128).
Set APPROVE_ALL to True only when building the public launch list.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

# One-line switch: set to False to drop Bitcoin.org and Bitcoin.org Avoid Scams (126 entries).
INCLUDE_BITCOIN_ORG = True

# Set True only when building the public launch list.
APPROVE_ALL = False

BITCOIN_NAMES = {"Bitcoin.org", "Bitcoin.org Avoid Scams"}
PUBLIC_TOOL_KEYS = [
    "id",
    "name",
    "url",
    "official_url",
    "category",
    "sub",
    "desc",
    "desc_tr",
    "access",
    "ref",
    "status",
    "added",
]

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT.parent / "tools-research" / "draft-list-2026-12-06.v2.json"
DEFAULT_OUT = ROOT / "data" / "tools.json"


def build(src: Path, include_bitcoin: bool = INCLUDE_BITCOIN_ORG, approve_all: bool = APPROVE_ALL) -> dict:
    raw = json.loads(src.read_text(encoding="utf-8"))
    meta_in = raw["meta"]
    order = list(meta_in["category_order"])
    cat_map = {c["id"]: c for c in raw["categories"]}
    categories = []
    for cid in order:
        c = cat_map[cid]
        categories.append({
            "id": c["id"],
            "name": c["name"],
            "name_tr": c["name_tr"],
            "subs": [
                {"id": s["id"], "name": s["name"], "name_tr": s["name_tr"]}
                for s in (c.get("subs") or [])
            ],
        })
    tools = []
    for t in raw["tools"]:
        if not include_bitcoin and t["name"] in BITCOIN_NAMES:
            continue
        out = {k: t.get(k) for k in PUBLIC_TOOL_KEYS}
        if t.get("logo"):
            out["logo"] = t["logo"]
        handle = (t.get("official_x") or t.get("x") or "").strip()
        if handle:
            out["x"] = handle
        if t.get("ref"):
            out["ref_kind"] = t.get("ref_kind") or "referral"
        else:
            out["ref"] = False
        if approve_all:
            out["status"] = "approved"
        tools.append(out)
    counts = {}
    for t in tools:
        counts[(t["category"], t.get("sub") or "")] = counts.get((t["category"], t.get("sub") or ""), 0) + 1
    empty_subs = []
    for c in categories:
        for s in c.get("subs") or []:
            if counts.get((c["id"], s["id"]), 0) == 0:
                empty_subs.append({
                    "category": c["id"],
                    "sub": s["id"],
                    "name": s["name"],
                    "name_tr": s["name_tr"],
                })
    meta = {
        "title": "Sennin Terminal",
        "site": "https://terminal.sennin.me",
        "checked_at": meta_in.get("checked_at") or "2026-12-06",
        "schema_version": 2,
        "default_lang": "en",
        "count": len(tools),
        "category_order": order,
        "empty_subs": empty_subs,
    }
    return {"meta": meta, "categories": categories, "tools": tools}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build public data/tools.json from the v2 list.")
    parser.add_argument("--src", type=Path, default=DEFAULT_SRC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--approve-all", action="store_true", default=APPROVE_ALL)
    parser.add_argument("--drop-bitcoin", action="store_true", default=not INCLUDE_BITCOIN_ORG)
    args = parser.parse_args()
    include_bitcoin = not args.drop_bitcoin
    data = build(args.src, include_bitcoin=include_bitcoin, approve_all=args.approve_all)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out} ({data['meta']['count']} entries, approve_all={args.approve_all}, include_bitcoin={include_bitcoin})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
