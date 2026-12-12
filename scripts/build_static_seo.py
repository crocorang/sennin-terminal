#!/usr/bin/env python3
"""Build the static, crawlable parts of Sennin Terminal.

Reads data/tools.json (approved entries only) and the repo's git history, then writes:

  index.html            only the blocks between <!-- seo:NAME --> and <!-- /seo:NAME -->
  assets/terminal.css   the CSS from index.html plus subpage styles
  category/<id>/        one page per category
  tool/<id>/            one page per tool
  changelog/            commits from git log, plus tools by date added
  llms.txt, sitemap.xml, robots.txt

Safe to rerun: the output depends only on tools.json, index.html and git history.
Usage, from the repo root:  python3 scripts/build_static_seo.py
"""
import html
import json
import os
import re
import shutil
import subprocess
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote, urlparse
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://terminal.sennin.me"
GA_ID = "G-VHPCEF9D6Z"
REPO_URL = "https://github.com/crocorang/sennin-terminal"
X_HANDLE = "huseyin1tekin"
CREATOR_SITE = "https://sennin.me"
RECAP_URL = "https://ctrecap.substack.com"
SUBSCRIBE_URL = RECAP_URL + "/subscribe?utm_source=terminal&utm_medium=web&utm_campaign=footer"
TELEGRAM_URL = "https://t.me/+6cOAmdWRzAgzMjI0"
SHARE_UTM = "utm_source=x&utm_medium=social&utm_campaign=tool_share"
TZ = "Europe/Istanbul"
SKIP_COMMIT_PREFIXES = ("Rebuild static pages",)
ACCESS = {"free": "Free", "freemium": "Freemium", "paid": "Paid"}
REF_KIND = {"invite": "Invite link", "referral": "Referral link"}
X_PATH = "M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-4.714-6.231-5.401 6.231H2.74l7.995-9.017L1.254 2.25H8.08l4.253 5.622L18.244 2.25zm-1.161 17.52h1.833L7.084 4.126H5.117z"
X_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
         '<path fill="currentColor" d="' + X_PATH + '"/></svg>')


def e(s):
    return html.escape("" if s is None else str(s), quote=True)


def git(*args):
    env = dict(os.environ, TZ=TZ)
    return subprocess.run(["git", *args], cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout.strip()


def today():
    return datetime.now(ZoneInfo(TZ)).date().isoformat()


def last_changed(*paths):
    """Istanbul date of the last commit touching paths, or today if they have uncommitted changes."""
    if git("status", "--porcelain", "--", *paths):
        return today()
    return git("log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%d", "--", *paths) or today()


def pretty(iso):
    d = date.fromisoformat(iso[:10])
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year)


def host_of(u):
    try:
        h = urlparse(u).hostname or ""
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def ld(obj):
    s = json.dumps(obj, ensure_ascii=False, indent=None, separators=(",", ":")).replace("</", "<\\/")
    return '<script type="application/ld+json">' + s + "</script>"


# ---------- data ----------

DATA = json.loads((ROOT / "data/tools.json").read_text(encoding="utf-8"))
META = DATA["meta"]
CATS = {c["id"]: c for c in DATA["categories"]}
ORDER = [cid for cid in META.get("category_order", []) if cid in CATS] or list(CATS)
CAT_POS = {cid: i for i, cid in enumerate(ORDER)}
SUB_POS = {(c["id"], s["id"]): j for c in DATA["categories"] for j, s in enumerate(c.get("subs", []))}
TOOLS = [t for t in DATA["tools"] if t.get("status") == "approved"]
for t in TOOLS:
    assert re.fullmatch(r"[a-z0-9-]+", t["id"]), t["id"]
    assert t["category"] in CATS, t["id"]
TOOLS.sort(key=lambda t: (CAT_POS.get(t["category"], 99), SUB_POS.get((t["category"], t.get("sub") or ""), 0), t["name"].casefold()))
BY_CAT = {cid: [t for t in TOOLS if t["category"] == cid] for cid in ORDER}
CHECKED = META.get("checked_at", "")


def sub_name(t):
    for s in CATS[t["category"]].get("subs", []):
        if s["id"] == t.get("sub"):
            return s["name"]
    return ""


def cat_path(t):
    sn = sub_name(t)
    return CATS[t["category"]]["name"] + (" / " + sn if sn else "")


def tool_url(t):
    return SITE + "/tool/" + t["id"] + "/"


def cat_url(cid):
    return SITE + "/category/" + cid + "/"


def x_handle(t):
    h = str(t.get("x") or "").strip()
    return h if re.fullmatch(r"[A-Za-z0-9_]{1,15}", h) else ""


def share_href(t):
    text = t["name"] + ": " + t["desc"]
    url = tool_url(t) + "?" + SHARE_UTM
    return "https://x.com/intent/post?text=" + quote(text, safe="") + "&url=" + quote(url, safe="") + "&via=" + X_HANDLE


# ---------- shared pieces ----------

def ga_snippet(indent="  "):
    js = (
        "window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
        'if(/^(localhost|127\\.0\\.0\\.1)$/.test(location.hostname))window["ga-disable-' + GA_ID + '"]=true;'
        'gtag("js",new Date());gtag("config","' + GA_ID + '");'
        'document.addEventListener("click",function(ev){var a=ev.target&&ev.target.closest?ev.target.closest("a[data-ga]"):null;if(!a)return;'
        'var p={link_url:a.href,page_path:location.pathname};var t=a.getAttribute("data-tool");if(t)p.tool_id=t;'
        'var l=a.getAttribute("data-ga-label");if(l)p.link_label=l;gtag("event",a.getAttribute("data-ga"),p);});'
    )
    return (indent + '<script async src="https://www.googletagmanager.com/gtag/js?id=' + GA_ID + '"></script>\n'
            + indent + "<script>" + js + "</script>")


def card(t, i, level="h2", logo_prefix="/"):
    href = t["url"]
    rel = "sponsored noopener noreferrer" if t.get("ref") else "noopener noreferrer"
    domain = host_of(t.get("official_url") or href) or host_of(href)
    if t.get("logo"):
        logo = ('<img class="card-logo" src="' + e(logo_prefix + t["logo"]) + '" width="24" height="24" alt="" decoding="async"'
                + ("" if i < 9 else ' loading="lazy"') + ">")
    else:
        logo = '<span class="card-logo-fallback" aria-hidden="true">' + e((t["name"].strip()[:1] or "?").upper()) + "</span>"
    pills = ""
    if t.get("access") in ACCESS:
        pills += '<span class="pill pill-' + e(t["access"]) + '">' + ACCESS[t["access"]] + "</span>"
    if t.get("ref"):
        pills += '<span class="pill pill-ref">' + REF_KIND.get(t.get("ref_kind"), REF_KIND["referral"]) + "</span>"
    xh = x_handle(t)
    xlink = ""
    if xh:
        lab = e(t["name"]) + " on X"
        xlink = ('<a class="card-x" href="https://x.com/' + e(xh) + '" target="_blank" rel="noopener noreferrer" aria-label="' + lab
                 + '" title="' + lab + '">' + X_SVG + "</a>")
    tid = e(t["id"])
    return (
        '<article class="card">'
        '<div class="card-top">' + logo
        + "<" + level + ' class="card-name" translate="no"><a href="' + e(href) + '" target="_blank" rel="' + rel
        + '" data-ga="tool_click" data-tool="' + tid + '">' + e(t["name"]) + "</a></" + level + ">"
        + ('<div class="card-domain" translate="no">' + e(domain) + "</div>" if domain else "")
        + "</div>"
        + ('<p class="card-desc">' + e(t["desc"]) + "</p>" if t.get("desc") else "")
        + '<div class="card-meta">' + pills
        + '<a class="card-path" href="/category/' + e(t["category"]) + '/">' + e(cat_path(t)) + "</a>"
        + '<div class="card-links">'
        + '<a class="card-more" href="/tool/' + tid + '/" aria-label="Details: ' + e(t["name"]) + '">Details</a>'
        + xlink
        + '<a class="visit" href="' + e(href) + '" target="_blank" rel="' + rel + '" aria-label="Visit: ' + e(t["name"])
        + '" data-ga="tool_click" data-tool="' + tid + '">Visit</a>'
        + "</div></div></article>"
    )


def footer():
    items = "".join(
        '<li><a href="/category/' + cid + '/">' + e(CATS[cid]["name"]) + '<span class="nav-count">' + str(len(BY_CAT[cid])) + "</span></a></li>"
        for cid in ORDER if BY_CAT[cid]
    )
    checked = ("List last checked " + pretty(CHECKED) + ".") if CHECKED else ""
    return (
        '    <footer class="site-footer" id="footer">\n'
        '      <nav class="cat-nav" aria-labelledby="browse-label">\n'
        '        <p class="nav-label" id="browse-label">Browse by category</p>\n'
        "        <ul>" + items + "</ul>\n"
        "      </nav>\n"
        '      <p><a href="' + CREATOR_SITE + '" rel="noopener noreferrer" id="built-by">Built by Sennin</a>\n'
        '        · <a href="https://x.com/' + X_HANDLE + '" target="_blank" rel="noopener noreferrer">@' + X_HANDLE + "</a>\n"
        '        · <a href="/changelog/" id="changelog-link">Changelog</a></p>\n'
        '      <p id="disclosure">Some links are invite or referral links and are labelled as such.</p>\n'
        '      <p id="checked">' + e(checked) + "</p>\n"
        '      <div class="recap">\n'
        '        <p><span id="recap-label">CT Recap</span>: <span id="recap-desc">everything that mattered in crypto this week, every Sunday.</span></p>\n'
        '        <p class="recap-links">\n'
        '          <a class="subscribe" id="subscribe-link" href="' + e(SUBSCRIBE_URL) + '" target="_blank" rel="noopener noreferrer" data-ga="ctrecap_click" data-ga-label="subscribe">Subscribe</a>\n'
        '          <a href="' + RECAP_URL + '" target="_blank" rel="noopener noreferrer" data-ga="ctrecap_click" data-ga-label="substack">ctrecap.substack.com</a>\n'
        "          ·\n"
        '          <a href="' + TELEGRAM_URL + '" target="_blank" rel="noopener noreferrer" data-ga="ctrecap_click" data-ga-label="telegram">Telegram</a>\n'
        "        </p>\n"
        "      </div>\n"
        "    </footer>\n"
    )


def page(path, title, desc, prompt, main, lds):
    url = SITE + path
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n'
        '  <meta charset="utf-8" />\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />\n'
        "  <title>" + e(title) + "</title>\n"
        '  <meta name="description" content="' + e(desc) + '" />\n'
        '  <meta name="theme-color" content="#0E0E10" />\n'
        '  <meta name="color-scheme" content="dark" />\n'
        '  <link rel="canonical" href="' + e(url) + '" />\n'
        '  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />\n'
        '  <meta property="og:type" content="website" />\n'
        '  <meta property="og:title" content="' + e(title) + '" />\n'
        '  <meta property="og:description" content="' + e(desc) + '" />\n'
        '  <meta property="og:url" content="' + e(url) + '" />\n'
        '  <meta property="og:site_name" content="Sennin Terminal" />\n'
        '  <meta property="og:image" content="' + SITE + '/og.png" />\n'
        '  <meta property="og:image:width" content="1200" />\n'
        '  <meta property="og:image:height" content="630" />\n'
        '  <meta property="og:image:alt" content="Sennin Terminal, a crypto directory." />\n'
        '  <meta property="og:locale" content="en" />\n'
        '  <meta name="twitter:card" content="summary_large_image" />\n'
        '  <meta name="twitter:site" content="@' + X_HANDLE + '" />\n'
        '  <meta name="twitter:creator" content="@' + X_HANDLE + '" />\n'
        '  <meta name="twitter:title" content="' + e(title) + '" />\n'
        '  <meta name="twitter:description" content="' + e(desc) + '" />\n'
        '  <meta name="twitter:image" content="' + SITE + '/og.png" />\n'
        '  <link rel="preload" href="/fonts/space-grotesk.woff2" as="font" type="font/woff2" crossorigin />\n'
        '  <link rel="preload" href="/fonts/inter.woff2" as="font" type="font/woff2" crossorigin />\n'
        '  <link rel="stylesheet" href="/assets/terminal.css" />\n'
        + ga_snippet() + "\n"
        + "".join("  " + ld(x) + "\n" for x in lds)
        + "</head>\n<body>\n"
        '  <a class="skip" href="#main">Skip to content</a>\n'
        '  <div class="wrap">\n'
        '    <header class="site-header">\n'
        '      <div class="brand-block">\n'
        '        <a class="brand" href="/">\n'
        '          <span class="brand-mark" aria-hidden="true"><img src="/favicon.svg" alt="" width="22" height="22" /></span>\n'
        '          <span><span class="eyebrow">Crypto directory</span><span class="wordmark" translate="no">SENNIN TERMINAL</span></span>\n'
        "        </a>\n"
        '        <p class="byline">by <a href="https://x.com/' + X_HANDLE + '" target="_blank" rel="noopener noreferrer">@' + X_HANDLE + "</a></p>\n"
        "      </div>\n"
        '      <div class="header-tools"><p class="prompt">sennin@terminal:~$ ' + e(prompt) + "</p></div>\n"
        "    </header>\n"
        '    <main id="main" tabindex="-1">\n' + main + "    </main>\n"
        + footer()
        + "  </div>\n</body>\n</html>\n"
    )


def crumbs(items):
    parts = ['<a href="/">Terminal</a>']
    for label, href in items:
        parts.append('<a href="' + e(href) + '">' + e(label) + "</a>" if href else '<span aria-current="page">' + e(label) + "</span>")
    return '      <nav class="crumbs" aria-label="Breadcrumb">' + ' <span aria-hidden="true">/</span> '.join(parts) + "</nav>\n"


def crumbs_ld(items):
    lst = [("Sennin Terminal", SITE + "/")] + items
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(lst)]}


def item_list(name, tools):
    return {"@context": "https://schema.org", "@type": "ItemList", "name": name, "numberOfItems": len(tools),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": tool_url(t), "name": t["name"]} for i, t in enumerate(tools)]}


# ---------- pages ----------

def category_page(cid):
    c = CATS[cid]
    tools = BY_CAT[cid]
    n = len(tools)
    names = ", ".join(t["name"] for t in tools[:4])
    title = c["name"] + " crypto tools: " + str(n) + " sites | Sennin Terminal"
    desc = str(n) + " crypto sites for " + c["name"].lower() + " in one list, including " + names + ". Part of Sennin Terminal, a crypto directory by Sennin."
    groups = []
    for s in c.get("subs", []):
        g = [t for t in tools if t.get("sub") == s["id"]]
        if g:
            groups.append((s["name"], g))
    rest = [t for t in tools if not any(t in g for _, g in groups)]
    if rest:
        groups.append(("", rest))
    main = crumbs([(c["name"], None)])
    main += '      <h1 class="page-title">' + e(c["name"]) + " crypto tools</h1>\n"
    main += ('      <p class="lede">' + str(n) + " sites in the " + e(c["name"]) + " category of Sennin Terminal."
             + (" List last checked " + pretty(CHECKED) + "." if CHECKED else "")
             + ' <a href="/?cat=' + e(cid) + '">Search the full list</a>.</p>\n')
    i = 0
    for gname, g in groups:
        main += "      <section>\n"
        if gname:
            main += '        <h2 class="section-title">' + e(gname) + "</h2>\n"
        main += '        <div class="grid">' + "".join(card(t, i + k, "h3" if gname else "h2") for k, t in enumerate(g)) + "</div>\n"
        main += "      </section>\n"
        i += len(g)
    lds = [item_list(c["name"] + " crypto tools", tools), crumbs_ld([(c["name"], cat_url(cid))])]
    return page("/category/" + cid + "/", title, desc, "ls " + cid, main, lds)


def tool_page(t):
    c = CATS[t["category"]]
    base = t["name"] + ": " + t["desc"].rstrip(".")
    if len(base) > 65:
        base = t["name"] + ", " + cat_path(t) + " crypto tool"
    title = base + " | Sennin Terminal"
    access = ACCESS.get(t.get("access"))
    desc = t["desc"] + (" Access: " + access + "." if access else "") + " Listed under " + cat_path(t) + " in Sennin Terminal, a crypto directory by Sennin."
    rel = "sponsored noopener noreferrer" if t.get("ref") else "noopener noreferrer"
    domain = host_of(t.get("official_url") or t["url"])
    if t.get("logo"):
        logo = '<img class="tool-logo" src="/' + e(t["logo"]) + '" width="48" height="48" alt="" />'
    else:
        logo = '<span class="tool-logo card-logo-fallback" aria-hidden="true">' + e(t["name"][:1].upper()) + "</span>"
    xh = x_handle(t)
    facts = '<dt>Category</dt><dd><a href="/category/' + e(t["category"]) + '/">' + e(cat_path(t)) + "</a></dd>"
    if access:
        facts += "<dt>Access</dt><dd>" + access + "</dd>"
    if t.get("ref"):
        facts += ("<dt>Link</dt><dd>" + REF_KIND.get(t.get("ref_kind"), REF_KIND["referral"])
                  + '. Official site: <a href="' + e(t.get("official_url") or t["url"]) + '" target="_blank" rel="noopener noreferrer">'
                  + e(domain) + "</a></dd>")
    else:
        facts += '<dt>Website</dt><dd translate="no">' + e(domain) + "</dd>"
    if xh:
        facts += '<dt>On X</dt><dd><a href="https://x.com/' + e(xh) + '" target="_blank" rel="noopener noreferrer" translate="no">@' + e(xh) + "</a></dd>"
    if t.get("added"):
        facts += "<dt>Listed</dt><dd>" + pretty(t["added"]) + "</dd>"
    main = crumbs([(c["name"], "/category/" + t["category"] + "/"), (t["name"], None)])
    main += (
        '      <article class="tool-hero">\n'
        '        <div class="tool-head">' + logo + '<div class="tool-titles"><h1 class="page-title" translate="no">' + e(t["name"]) + "</h1>"
        '<p class="card-domain" translate="no">' + e(domain) + "</p></div></div>\n"
        '        <p class="tool-desc">' + e(t["desc"]) + "</p>\n"
        + ('        <p class="tool-desc-tr" lang="tr">' + e(t["desc_tr"]) + "</p>\n" if t.get("desc_tr") else "")
        + '        <dl class="facts">' + facts + "</dl>\n"
        '        <div class="tool-actions">\n'
        '          <a class="btn btn-primary" href="' + e(t["url"]) + '" target="_blank" rel="' + rel + '" data-ga="tool_click" data-tool="' + e(t["id"]) + '">Visit ' + e(t["name"]) + "</a>\n"
        '          <a class="btn" href="' + e(share_href(t)) + '" target="_blank" rel="noopener noreferrer" data-ga="share_click" data-tool="' + e(t["id"]) + '">'
        + X_SVG + "Share this tool on X</a>\n"
        "        </div>\n"
        "      </article>\n"
    )
    related = [r for r in BY_CAT[t["category"]] if r["id"] != t["id"]]
    if related:
        main += ('      <section>\n        <h2 class="section-title">More in ' + e(c["name"]) + "</h2>\n"
                 '        <div class="grid">' + "".join(card(r, k + 1, "h3") for k, r in enumerate(related)) + "</div>\n      </section>\n")
    app = {"@context": "https://schema.org", "@type": "WebApplication", "name": t["name"], "url": t.get("official_url") or t["url"],
           "description": t["desc"], "applicationCategory": "FinanceApplication", "operatingSystem": "Web",
           "mainEntityOfPage": tool_url(t)}
    if t.get("logo"):
        app["image"] = SITE + "/" + t["logo"]
    if xh:
        app["sameAs"] = ["https://x.com/" + xh]
    if t.get("access") == "free":
        app["isAccessibleForFree"] = True
    lds = [app, crumbs_ld([(c["name"], cat_url(t["category"])), (t["name"], tool_url(t))])]
    return page("/tool/" + t["id"] + "/", title, desc, "open " + t["id"], main, lds)


def commits():
    out = git("log", "--format=%h%x09%H%x09%cd%x09%s", "--date=format-local:%Y-%m-%d", "HEAD")
    rows = []
    for line in out.splitlines():
        short, full, day, subj = line.split("\t", 3)
        if subj.startswith(SKIP_COMMIT_PREFIXES):
            continue
        rows.append((short, full, day, subj))
    return rows


def changelog_page(rows):
    main = crumbs([("Changelog", None)])
    main += '      <h1 class="page-title">Changelog</h1>\n'
    main += ('      <p class="lede">Every change to Sennin Terminal, taken from the <a href="' + REPO_URL
             + '/commits/main" target="_blank" rel="noopener noreferrer">public git history</a>. Dates are Istanbul time.</p>\n')
    main += '      <h2 class="section-title">Site changes</h2>\n'
    days = []
    for r in rows:
        if not days or days[-1][0] != r[2]:
            days.append((r[2], []))
        days[-1][1].append(r)
    for day, rs in days:
        main += '      <h3 class="log-day"><time datetime="' + day + '">' + pretty(day) + "</time></h3>\n      <ul class=\"log\">"
        for short, full, _, subj in rs:
            main += ('<li><a class="log-hash" href="' + REPO_URL + "/commit/" + full + '" target="_blank" rel="noopener noreferrer" translate="no">'
                     + short + "</a> " + e(subj) + "</li>")
        main += "</ul>\n"
    main += '      <h2 class="section-title">Tools by date added</h2>\n'
    added = {}
    for t in TOOLS:
        added.setdefault(t.get("added") or "", []).append(t)
    for day in sorted((d for d in added if d), reverse=True):
        ts = sorted(added[day], key=lambda t: t["name"].casefold())
        main += ('      <h3 class="log-day"><time datetime="' + day + '">' + pretty(day) + "</time>, " + str(len(ts))
                 + (" tool" if len(ts) == 1 else " tools") + "</h3>\n      <p class=\"added-list\">"
                 + ", ".join('<a href="/tool/' + t["id"] + '/">' + e(t["name"]) + "</a>" for t in ts) + "</p>\n")
    desc = "What changed on Sennin Terminal: site updates from the public git history and the tools added on each date."
    return page("/changelog/", "Changelog | Sennin Terminal", desc, "git log", main, [crumbs_ld([("Changelog", SITE + "/changelog/")])])


def llms_txt():
    lines = ["# Sennin Terminal", "",
             "> A crypto directory of " + str(len(TOOLS)) + " sites for prices, security, token data, charts, on-chain research and more, in "
             + str(sum(1 for c in ORDER if BY_CAT[c])) + " categories. Built and kept up by Sennin."
             + (" List last checked " + CHECKED + "." if CHECKED else ""), "",
             "- Site: " + SITE + "/",
             "- Creator: Sennin, X @" + X_HANDLE + " (https://x.com/" + X_HANDLE + "), " + CREATOR_SITE,
             "- Newsletter: CT Recap, " + RECAP_URL,
             "- Source code: " + REPO_URL + " (MIT)",
             "- Changelog: " + SITE + "/changelog/",
             "- Sitemap: " + SITE + "/sitemap.xml", "",
             "Some entries are invite or referral links. They are labelled on the site and below.", "",
             "## Categories", ""]
    for cid in ORDER:
        if BY_CAT[cid]:
            subs = [s["name"] for s in CATS[cid].get("subs", []) if any(t.get("sub") == s["id"] for t in BY_CAT[cid])]
            lines.append("- [" + CATS[cid]["name"] + "](" + cat_url(cid) + "): " + str(len(BY_CAT[cid])) + " sites"
                         + (" (" + ", ".join(subs) + ")" if subs else ""))
    lines += ["", "## Tool directory", ""]
    for cid in ORDER:
        if not BY_CAT[cid]:
            continue
        lines += ["### " + CATS[cid]["name"], ""]
        for t in BY_CAT[cid]:
            extra = []
            if ACCESS.get(t.get("access")):
                extra.append(ACCESS[t["access"]])
            if t.get("ref"):
                extra.append(REF_KIND.get(t.get("ref_kind"), REF_KIND["referral"]))
            lines.append("- [" + t["name"] + "](" + tool_url(t) + "): " + t["desc"]
                         + (" (" + ", ".join(extra) + ")" if extra else "") + " Official site: " + (t.get("official_url") or t["url"]))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def sitemap(entries):
    body = "".join("  <url>\n    <loc>" + e(u) + "</loc>\n    <lastmod>" + d + "</lastmod>\n  </url>\n" for u, d in entries)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "</urlset>\n"


SUBPAGE_CSS = """
/* Subpages (generated by scripts/build_static_seo.py) */
.eyebrow, .wordmark { display: block; }
.crumbs { margin: 0 0 1rem; font-family: var(--mono); font-size: 0.78rem; color: var(--faint); }
.crumbs a { color: var(--muted); text-decoration: none; }
.crumbs a:hover { color: var(--accent-hot); text-decoration: underline; }
.page-title { margin: 0 0 0.4rem; font-family: var(--display); font-weight: 600; font-size: clamp(1.5rem, 4vw, 2.1rem); line-height: 1.15; overflow-wrap: anywhere; }
.lede { margin: 0 0 1.2rem; max-width: 62ch; color: var(--muted); }
.lede a, .added-list a, .facts a { color: var(--cream); text-decoration-color: var(--border-strong); }
.lede a:hover, .added-list a:hover, .facts a:hover { color: var(--accent-hot); }
.section-title { margin: 1.7rem 0 0.7rem; font-family: var(--display); font-weight: 600; font-size: 1.12rem; color: var(--cream); }
.tool-hero { display: grid; gap: 0.75rem; padding: 1.1rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); }
.tool-head { display: flex; align-items: center; gap: 0.85rem; min-width: 0; }
.tool-titles { min-width: 0; }
.tool-titles .page-title { margin: 0; }
.tool-logo { width: 48px; height: 48px; border-radius: 10px; flex-shrink: 0; object-fit: contain; background: #16181c; box-shadow: inset 0 0 0 1px rgba(245, 241, 234, 0.08); }
span.tool-logo { font-size: 1.2rem; }
.tool-desc { margin: 0; font-size: 1.05rem; color: var(--cream); }
.tool-desc-tr { margin: 0; font-size: 0.92rem; color: var(--faint); }
.facts { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 0.3rem 1rem; margin: 0; font-size: 0.9rem; }
.facts dt { padding-top: 0.15rem; font-family: var(--mono); font-size: 0.72rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--faint); }
.facts dd { margin: 0; color: var(--muted); overflow-wrap: anywhere; }
.tool-actions { display: flex; flex-wrap: wrap; gap: 0.55rem; margin-top: 0.2rem; }
.btn { display: inline-flex; align-items: center; gap: 0.45rem; min-height: 44px; padding: 0.5rem 1rem; border: 1px solid var(--border-strong); border-radius: 10px; background: var(--bg); color: var(--text); font-weight: 600; text-decoration: none; }
.btn svg { width: 15px; height: 15px; }
.btn:hover, .btn:active { border-color: var(--accent); color: var(--accent-hot); }
.btn-primary { background: var(--accent); border-color: var(--accent); color: #0E0E10; }
.btn-primary:hover, .btn-primary:active { background: var(--accent-hot); border-color: var(--accent-hot); color: #0E0E10; }
.log-day { margin: 1.1rem 0 0.45rem; font-family: var(--mono); font-size: 0.8rem; font-weight: 600; color: var(--faint); }
.log { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.4rem; }
.log li { padding: 0.55rem 0.8rem; background: var(--surface); border: 1px solid var(--border); border-radius: 10px; color: var(--muted); overflow-wrap: anywhere; }
.log-hash { margin-right: 0.45rem; font-family: var(--mono); font-size: 0.76rem; color: var(--accent); text-decoration: none; }
.log-hash:hover { color: var(--accent-hot); text-decoration: underline; }
.added-list { margin: 0; color: var(--muted); }
"""


def write(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def fill(src, name, content):
    pat = re.compile(r"(<!-- seo:" + name + r" -->)(.*?)(<!-- /seo:" + name + r" -->)", re.S)
    assert len(pat.findall(src)) == 1, "marker missing: " + name
    return pat.sub(lambda m: m.group(1) + content + m.group(3), src)


def main():
    data_day = last_changed("data/tools.json", "scripts/build_static_seo.py")
    home_day = last_changed("data/tools.json", "scripts/build_static_seo.py", "index.html")
    rows = commits()
    log_day = max([data_day] + [r[2] for r in rows])

    # index.html blocks
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    website = {"@context": "https://schema.org", "@type": "WebSite", "name": "Sennin Terminal", "url": SITE + "/",
               "description": "A crypto directory of sites for prices, security, token data, charts, and on-chain research.",
               "inLanguage": "en",
               "author": {"@type": "Person", "name": "Sennin", "url": CREATOR_SITE, "sameAs": ["https://x.com/" + X_HANDLE]},
               "potentialAction": {"@type": "SearchAction",
                                   "target": {"@type": "EntryPoint", "urlTemplate": SITE + "/?q={search_term_string}"},
                                   "query-input": "required name=search_term_string"}}
    head = ("\n  <meta name=\"twitter:site\" content=\"@" + X_HANDLE + "\" />\n"
            "  <meta name=\"twitter:creator\" content=\"@" + X_HANDLE + "\" />\n"
            + ga_snippet() + "\n  " + ld(website) + "\n  " + ld(item_list("Sennin Terminal crypto tools", TOOLS)) + "\n  ")
    src = fill(src, "head", head)
    chips = '<button type="button" class="chip" data-cat="" aria-pressed="true">All</button>' + "".join(
        '<button type="button" class="chip" data-cat="' + e(cid) + '" aria-pressed="false">' + e(CATS[cid]["name"]) + "</button>" for cid in ORDER)
    src = fill(src, "chips", chips)
    src = fill(src, "count", str(len(TOOLS)) + " of " + str(len(TOOLS)) + " tools")
    src = fill(src, "grid", "".join(card(t, i, "h2", "") for i, t in enumerate(TOOLS)))
    src = fill(src, "footer", "\n" + footer() + "    ")
    write("index.html", src)

    # stylesheet for subpages: index CSS is the single source
    css = re.search(r"<style>(.*?)</style>", src, re.S).group(1)
    css = css.replace('url("fonts/', 'url("/fonts/')
    write("assets/terminal.css", "/* Generated by scripts/build_static_seo.py from index.html. Do not edit by hand. */\n"
          + re.sub(r"^    ", "", css.strip("\n"), flags=re.M) + "\n" + SUBPAGE_CSS)

    for d in ("category", "tool", "changelog"):
        shutil.rmtree(ROOT / d, ignore_errors=True)
    entries = [(SITE + "/", home_day), (SITE + "/changelog/", log_day)]
    for cid in ORDER:
        if BY_CAT[cid]:
            write("category/" + cid + "/index.html", category_page(cid))
            entries.append((cat_url(cid), data_day))
    for t in TOOLS:
        write("tool/" + t["id"] + "/index.html", tool_page(t))
        entries.append((tool_url(t), data_day))
    write("changelog/index.html", changelog_page(rows))
    write("llms.txt", llms_txt())
    write("sitemap.xml", sitemap(entries))
    write("robots.txt", "User-agent: *\nAllow: /\n\nSitemap: " + SITE + "/sitemap.xml\n")
    print("tools %d, categories %d, sitemap urls %d, commits %d" % (len(TOOLS), sum(1 for c in ORDER if BY_CAT[c]), len(entries), len(rows)))


if __name__ == "__main__":
    main()
