#!/usr/bin/env python3
"""Fetch each site's own favicon, write 64px PNGs to assets/logos/<id>.png.

Uses curl. No third-party favicon services. Run from the repo root, or
anywhere: paths are relative to this script's parent repo.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree as ET

from PIL import Image, ImageOps, UnidentifiedImageError

ROOT = Path(__file__).resolve().parents[1]
TOOLS_JSON = ROOT / "data" / "tools.json"
LOGO_DIR = ROOT / "assets" / "logos"
CACHE_DIR = Path(os.environ.get("LOGO_CACHE", "/tmp/sennin-logo-fetch"))
UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
SIZE = 64
MAX_BYTES = 5_000_000
CURL_TIME = 20

# rel values we care about, roughly best-first after size scoring
ICON_RELS = {
    "apple-touch-icon",
    "apple-touch-icon-precomposed",
    "icon",
    "shortcut icon",
    "alternate icon",
}


class IconParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.icons: list[dict] = []
        self.base: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = {k.lower(): (v or "") for k, v in attrs}
        if tag == "base" and d.get("href"):
            self.base = d["href"]
            return
        if tag != "link" or not d.get("href"):
            return
        rel = " ".join((d.get("rel") or "").lower().split())
        if not rel:
            return
        rel_ok = rel in ICON_RELS or "icon" in rel.split() or rel.startswith("apple-touch-icon")
        if not rel_ok:
            return
        self.icons.append({
            "rel": rel,
            "href": d["href"],
            "sizes": (d.get("sizes") or "").strip(),
            "type": (d.get("type") or "").lower(),
        })


def curl(url: str, dest: Path, accept: str = "*/*") -> tuple[int, str, str]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    hdr = dest.with_suffix(dest.suffix + ".hdr")
    cmd = [
        "curl", "-sS", "-L", "--http1.1",
        "--max-time", str(CURL_TIME),
        "--max-filesize", str(MAX_BYTES),
        "--compressed",
        "-A", UA,
        "-H", f"Accept: {accept}",
        "-H", "Accept-Language: en-US,en;q=0.9",
        "-D", str(hdr),
        "-o", str(dest),
        "-w", "%{http_code} %{url_effective}",
        url,
    ]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=CURL_TIME + 8)
    except subprocess.TimeoutExpired:
        return 0, url, "timeout"
    if p.returncode != 0 and not dest.exists():
        return 0, url, (p.stderr or p.stdout or f"curl exit {p.returncode}").strip()[:300]
    parts = (p.stdout or "").strip().split(" ", 1)
    try:
        code = int(parts[0])
    except (ValueError, IndexError):
        code = 0
    final = parts[1].strip() if len(parts) > 1 else url
    ctype = ""
    if hdr.exists():
        try:
            text = hdr.read_text("utf-8", errors="replace")
        except OSError:
            text = ""
        # last response headers after redirects
        blocks = re.split(r"\r?\n\r?\n", text.strip())
        last = blocks[-1] if blocks else text
        m = re.search(r"(?im)^content-type:\s*([^\r\n]+)", last)
        if m:
            ctype = m.group(1).split(";")[0].strip().lower()
    if p.returncode != 0 and code == 0:
        return 0, final, (p.stderr or "curl error").strip()[:300]
    return code, final, ctype


def cache_get(url: str) -> Path:
    h = hashlib.sha256(url.encode()).hexdigest()[:20]
    return CACHE_DIR / h


def fetch_url(url: str, accept: str = "*/*") -> tuple[int, str, str, Path | None]:
    path = cache_get(url)
    body = path.with_suffix(".body")
    meta = path.with_suffix(".meta")
    if body.exists() and meta.exists():
        try:
            m = json.loads(meta.read_text())
            return int(m["code"]), m["final"], m["ctype"], body if m["code"] == 200 and body.stat().st_size else None
        except Exception:
            pass
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    code, final, ctype = curl(url, body, accept)
    if code != 200 or not body.exists() or body.stat().st_size == 0:
        if body.exists() and body.stat().st_size == 0:
            body.unlink(missing_ok=True)
        meta.write_text(json.dumps({"code": code, "final": final, "ctype": ctype}))
        return code, final, ctype, None
    meta.write_text(json.dumps({"code": code, "final": final, "ctype": ctype}))
    return code, final, ctype, body


def parse_size(sizes: str) -> int:
    if not sizes or sizes.lower() == "any":
        return 0
    best = 0
    for part in sizes.replace(",", " ").split():
        m = re.match(r"^(\d+)x(\d+)$", part.strip(), re.I)
        if m:
            best = max(best, int(m.group(1)) * int(m.group(2)))
    return best


def ext_hint(href: str, typ: str) -> str:
    path = urlparse(href).path.lower()
    if typ.startswith("image/"):
        typ = typ.split(";")[0].strip()
    table = {
        "image/svg+xml": "svg",
        "image/png": "png",
        "image/webp": "webp",
        "image/x-icon": "ico",
        "image/vnd.microsoft.icon": "ico",
        "image/jpeg": "jpg",
        "image/gif": "gif",
        "image/avif": "avif",
    }
    if typ in table:
        return table[typ]
    for e in (".svg", ".png", ".webp", ".ico", ".jpg", ".jpeg", ".gif", ".avif"):
        if path.endswith(e) or f"{e}?" in href.lower():
            return e.lstrip(".")
    if href.startswith("data:image/svg"):
        return "svg"
    if href.startswith("data:image/png"):
        return "png"
    if href.startswith("data:image/x-icon") or href.startswith("data:image/vnd.microsoft.icon"):
        return "ico"
    return ""


def score_icon(icon: dict) -> tuple:
    typ = icon.get("type") or ""
    href = icon.get("href") or ""
    rel = icon.get("rel") or ""
    ext = ext_hint(href, typ)
    size = parse_size(icon.get("sizes") or "")
    # prefer raster/svg of decent size; ico often 16px
    ext_rank = {"png": 5, "webp": 5, "svg": 4, "avif": 3, "jpg": 2, "jpeg": 2, "gif": 1, "ico": 0}.get(ext, 1)
    if "apple-touch" in rel:
        rel_rank = 3
        if size == 0:
            size = 180 * 180
    elif rel in ("icon", "alternate icon"):
        rel_rank = 2
    else:
        rel_rank = 1
    if size == 0 and ext == "svg":
        size = 256 * 256
    # tiny 16x16 ico last
    return (size, ext_rank, rel_rank)


def parse_icons(html: bytes, page_url: str) -> list[str]:
    try:
        text = html.decode("utf-8", errors="replace")
    except Exception:
        text = str(html)
    parser = IconParser()
    try:
        parser.feed(text)
    except Exception:
        pass
    base = page_url
    if parser.base:
        base = urljoin(page_url, parser.base)
    ranked = sorted(parser.icons, key=score_icon, reverse=True)
    urls: list[str] = []
    seen: set[str] = set()
    for ic in ranked:
        href = ic["href"].strip()
        if href.startswith("data:"):
            absu = href
        else:
            absu = urljoin(base, href)
        if absu in seen:
            continue
        seen.add(absu)
        urls.append(absu)
    parsed = urlparse(page_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    for fallback in (
        "/apple-touch-icon.png",
        "/apple-touch-icon-precomposed.png",
        "/favicon.png",
        "/favicon.ico",
    ):
        u = origin + fallback
        if u not in seen:
            urls.append(u)
            seen.add(u)
    return urls


def save_data_uri(uri: str) -> Path | None:
    try:
        header, data = uri.split(",", 1)
    except ValueError:
        return None
    import base64
    raw: bytes
    if ";base64" in header:
        try:
            raw = base64.b64decode(data)
        except Exception:
            return None
    else:
        from urllib.parse import unquote_to_bytes
        raw = unquote_to_bytes(data)
    if not raw:
        return None
    p = cache_get("data:" + hashlib.sha256(raw).hexdigest())
    body = p.with_suffix(".body")
    if not body.exists():
        body.write_bytes(raw)
    return body


def is_svg(path: Path, ctype: str = "", url: str = "") -> bool:
    if "svg" in (ctype or "") or url.lower().split("?")[0].endswith(".svg"):
        return True
    try:
        head = path.read_bytes()[:400].lstrip()
    except OSError:
        return False
    return head.startswith(b"<svg") or head.startswith(b"<?xml") and b"<svg" in path.read_bytes()[:2000]


def svg_to_png(src: Path, dest: Path, size: int = SIZE) -> bool:
    """Rasterize SVG via headless Chrome (no cairosvg on this box)."""
    try:
        text = src.read_text("utf-8", errors="replace")
    except OSError:
        return False
    # Ensure an xmlns so Chrome treats it as an image
    if "<svg" not in text.lower():
        return False
    html = f"""<!DOCTYPE html><html><head><style>
      html,body{{margin:0;padding:0;background:transparent;width:{size}px;height:{size}px;overflow:hidden;}}
      img{{width:{size}px;height:{size}px;object-fit:contain;display:block;}}
    </style></head><body><img src="icon.svg" alt=""></body></html>"""
    with tempfile.TemporaryDirectory(prefix="svg2png-") as td:
        tdir = Path(td)
        # write svg as-is
        (tdir / "icon.svg").write_bytes(src.read_bytes())
        (tdir / "index.html").write_text(html, encoding="utf-8")
        out = tdir / "out.png"
        cmd = [
            "google-chrome", "--headless=new", "--disable-gpu",
            "--no-sandbox", "--hide-scrollbars",
            "--default-background-color=00000000",
            f"--window-size={size},{size}",
            f"--screenshot={out}",
            f"file://{tdir / 'index.html'}",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if not out.exists() or out.stat().st_size == 0:
            # retry wrapping raw svg as the page
            cmd[-1] = f"file://{tdir / 'icon.svg'}"
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if not out.exists() or out.stat().st_size == 0:
            return False
        try:
            im = Image.open(out)
            im.load()
        except Exception:
            return False
        return finalize_image(im, dest)


def open_best(path: Path) -> Image.Image | None:
    try:
        im = Image.open(path)
    except (UnidentifiedImageError, OSError, ValueError):
        return None
    try:
        if im.format == "ICO" or path.suffix.lower() == ".ico":
            sizes = []
            if getattr(im, "ico", None) is not None:
                try:
                    sizes = list(im.ico.sizes())  # type: ignore[attr-defined]
                except Exception:
                    sizes = []
            if not sizes:
                sizes = list(im.info.get("sizes") or [])
            if sizes:
                best = max(sizes, key=lambda s: s[0] * s[1])
                try:
                    im.size = best  # type: ignore[misc]
                    im.load()
                except Exception:
                    im = Image.open(path)
            # After setting size, load a copy
            frame = im.convert("RGBA")
            im.close()
            return frame
        if getattr(im, "is_animated", False):
            im.seek(0)
        frame = im.convert("RGBA")
        im.close()
        return frame
    except Exception:
        try:
            im.close()
        except Exception:
            pass
        return None


def opaque_luma(im: Image.Image) -> tuple[float, float]:
    """Return (average luma 0-255 of opaque pixels, opaque fraction)."""
    rgba = im.convert("RGBA")
    pixels = list(rgba.getdata())
    if not pixels:
        return 0.0, 0.0
    opaque = [p for p in pixels if p[3] > 16]
    if not opaque:
        return 0.0, 0.0
    luma = sum(0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] for p in opaque) / len(opaque)
    return luma, len(opaque) / len(pixels)


def finalize_image(im: Image.Image, dest: Path) -> bool:
    im = im.convert("RGBA")
    # drop fully empty
    bbox = im.getbbox()
    if not bbox:
        return False
    im = im.crop(bbox)
    w, h = im.size
    if w < 12 or h < 12:
        return False
    # ignore nearly-empty spacer gifs
    luma, frac = opaque_luma(im)
    if frac < 0.02:
        return False
    # fit into SIZE x SIZE, keep aspect
    fitted = ImageOps.contain(im, (SIZE, SIZE), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    x = (SIZE - fitted.width) // 2
    y = (SIZE - fitted.height) // 2
    canvas.paste(fitted, (x, y), fitted)
    # Dark marks vanish on the dark card; bake a light ground behind them.
    luma, frac = opaque_luma(canvas)
    if luma < 70 and frac > 0.08:
        bg = Image.new("RGBA", (SIZE, SIZE), (245, 241, 234, 255))  # --cream
        bg.paste(canvas, (0, 0), canvas)
        canvas = bg
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp.png")
    # Fresh image, no EXIF / icc unless we pass it — we don't.
    out = Image.new("RGBA", canvas.size)
    out.paste(canvas, (0, 0), canvas)
    out.save(tmp, format="PNG", optimize=True)
    tmp.replace(dest)
    return dest.exists() and dest.stat().st_size > 0


def convert_file(path: Path, dest: Path, ctype: str = "", url: str = "") -> bool:
    if is_svg(path, ctype, url):
        return svg_to_png(path, dest)
    im = open_best(path)
    if im is None:
        # maybe mislabeled svg
        head = path.read_bytes()[:200].lstrip()
        if head.startswith(b"<") and b"svg" in head.lower():
            return svg_to_png(path, dest)
        return False
    return finalize_image(im, dest)


def origin_of(url: str) -> str:
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"


def pick_page_url(tool: dict) -> str:
    return (tool.get("official_url") or tool.get("url") or "").strip()


def fetch_one_host(host_key: str, page_url: str, ids: list[str]) -> dict:
    result = {
        "host": host_key,
        "page": page_url,
        "ids": ids,
        "ok": False,
        "source": None,
        "reason": None,
        "bytes": 0,
    }
    html_code, html_final, html_ctype, html_path = fetch_url(
        page_url, accept="text/html,application/xhtml+xml;q=0.9,*/*;q=0.8"
    )
    candidates: list[str] = []
    if html_path is not None and (not html_ctype or "html" in html_ctype or "xml" in html_ctype or html_ctype in ("", "text/plain", "application/octet-stream")):
        # only parse if it looks like html
        head = html_path.read_bytes()[:80].lstrip().lower()
        if head.startswith(b"<!doctype") or head.startswith(b"<html") or b"<html" in html_path.read_bytes()[:4000].lower() or b"<link" in html_path.read_bytes()[:8000].lower():
            candidates = parse_icons(html_path.read_bytes(), html_final or page_url)
    if not candidates:
        origin = origin_of(html_final or page_url)
        candidates = [
            origin + "/apple-touch-icon.png",
            origin + "/favicon.png",
            origin + "/favicon.ico",
        ]
        if html_path is None:
            result["reason"] = f"html {html_code} {html_ctype or ''}".strip()
        else:
            result["reason"] = "no icons in html; tried origin fallbacks"

    tried = []
    tmpdir = Path(tempfile.mkdtemp(prefix="logo-try-"))
    try:
        for cand in candidates:
            if cand.startswith("data:"):
                body = save_data_uri(cand)
                code, final, ctype = (200 if body else 0), cand[:80], "data"
                src_url = cand[:80]
            else:
                code, final, ctype, body = fetch_url(
                    cand, accept="image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8"
                )
                src_url = final or cand
            tried.append({"url": cand, "code": code, "ctype": ctype})
            if body is None:
                continue
            dest_try = tmpdir / "try.png"
            if convert_file(body, dest_try, ctype, src_url):
                # write to first id, copy to others
                first = ids[0]
                out = LOGO_DIR / f"{first}.png"
                shutil.copyfile(dest_try, out)
                for other in ids[1:]:
                    shutil.copyfile(dest_try, LOGO_DIR / f"{other}.png")
                result.update({
                    "ok": True,
                    "source": cand if not cand.startswith("data:") else "data-uri",
                    "reason": None,
                    "bytes": out.stat().st_size,
                    "tried": tried,
                })
                return result
        result["tried"] = tried
        if not result["reason"]:
            result["reason"] = "no convertible icon"
        return result
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _canonical_stem(stems: list[str]) -> str:
    stems_sorted = sorted(stems, key=lambda s: (len(s), s))
    for s in stems_sorted:
        if all(o == s or o.startswith(s + "-") for o in stems):
            return s
    return stems_sorted[0]


def dedupe_logos(ids: set[str]) -> dict[str, str]:
    """Keep one PNG per unique image; map each tool id to that shared path."""
    import hashlib
    from collections import defaultdict
    groups: dict[str, list[Path]] = defaultdict(list)
    for f in sorted(LOGO_DIR.glob("*.png")):
        if f.stem not in ids:
            continue
        groups[hashlib.sha256(f.read_bytes()).hexdigest()].append(f)
    mapping: dict[str, str] = {}
    for files in groups.values():
        stems = [f.stem for f in files]
        canon = _canonical_stem(stems)
        for f in files:
            mapping[f.stem] = f"assets/logos/{canon}.png"
            if f.stem != canon:
                f.unlink(missing_ok=True)
    return mapping


def attach_logo_fields(data: dict) -> None:
    ids = {t["id"] for t in data["tools"]}
    mapping = dedupe_logos(ids)
    for t in data["tools"]:
        if t["id"] in mapping:
            t["logo"] = mapping[t["id"]]
        else:
            t.pop("logo", None)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--report", type=Path, default=None, help="Optional JSON report path.")
    args = parser.parse_args()

    data = json.loads(TOOLS_JSON.read_text(encoding="utf-8"))
    tools = data["tools"]
    groups: dict[str, dict] = {}
    for t in tools:
        page = pick_page_url(t)
        if not page:
            continue
        host = urlparse(page).netloc.lower()
        # group by host; use a "home-ish" page when several share a host:
        # prefer the shortest official_url (usually the site root)
        if host not in groups:
            groups[host] = {"page": page, "ids": [t["id"]], "len": len(page)}
        else:
            groups[host]["ids"].append(t["id"])
            if len(page) < groups[host]["len"]:
                groups[host]["page"] = page
                groups[host]["len"] = len(page)

    LOGO_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {
            ex.submit(fetch_one_host, host, g["page"], g["ids"]): host
            for host, g in groups.items()
        }
        done = 0
        for fut in as_completed(futs):
            host = futs[fut]
            try:
                r = fut.result()
            except Exception as e:
                r = {"host": host, "ok": False, "reason": f"exc: {e}", "ids": groups[host]["ids"]}
            results.append(r)
            done += 1
            flag = "ok" if r.get("ok") else "FAIL"
            print(f"[{done}/{len(groups)}] {flag} {host} ({', '.join(r.get('ids') or [])}) {r.get('source') or r.get('reason')}", flush=True)

    attach_logo_fields(data)
    TOOLS_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    ok_ids = [t["id"] for t in tools if t.get("logo")]
    fail_ids = [t["id"] for t in tools if not t.get("logo")]
    report = {
        "ok_hosts": sum(1 for r in results if r.get("ok")),
        "fail_hosts": sum(1 for r in results if not r.get("ok")),
        "ok_ids": ok_ids,
        "fail_ids": fail_ids,
        "results": results,
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"logos: {len(ok_ids)} ok, {len(fail_ids)} fallback, report={args.report}")
    else:
        print(f"logos: {len(ok_ids)} ok, {len(fail_ids)} fallback")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
