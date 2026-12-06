# Sennin Terminal

A public crypto directory at [terminal.sennin.me](https://terminal.sennin.me/). Suggested GitHub repo name: `sennin-terminal`.

The page is one static file plus a JSON list. There is no framework, no analytics, and no third-party script. Live market figures in the ticker come from the visitor's browser calling CoinGecko and alternative.me, with a saved JSON fallback.

## Preview locally

From this folder:

```bash
python3 -m http.server 8000
```

Then open http://127.0.0.1:8000/ . Opening `index.html` as a file will not load the list, because the browser blocks that request. If the JSON fails to load, the page shows a short recovery message.

On localhost, draft and candidate entries are visible, with a small badge. On the public site, only entries with `"status": "approved"` are shown.

## List format

Edit `data/tools.json` (schema version 2). Each entry looks like this:

```json
{
  "id": "example",
  "name": "Example",
  "url": "https://example.com/",
  "official_url": "https://example.com/",
  "category": "research-news",
  "sub": "reports",
  "desc": "One line on what you find there.",
  "desc_tr": "Orada ne bulunduğunu anlatan bir satır.",
  "access": "free",
  "ref": false,
  "status": "draft",
  "added": "2026-12-06"
}
```

Rules:

- `category` must match a category `id`. `sub` must match a sub `id` in that category, or be left blank if the category has no subs.
- `access` is optional: `free`, `freemium`, or `paid`. Unknown access is stored as `unknown` and is not shown as a pill.
- `status` is `draft`, `candidate`, or `approved`. Only `approved` appears on the public site.
- For an invite or referral card, set `ref` to true, set `ref_kind` to `invite` or `referral`, put the tracking URL in `url`, and put the official homepage in `official_url`.
- Keep descriptions short and neutral. Do not use em or en dashes.

To make an entry public, set `"status": "approved"` after you have reviewed it.

The public list can be rebuilt from the v2 research source with `python3 scripts/build_public_tools.py`. One-line switch in that script: `INCLUDE_BITCOIN_ORG` (set to false to drop Bitcoin.org and Bitcoin.org Avoid Scams). Use `--approve-all` only for the public launch list.

## Fork and use your own domain

1. Fork or copy this repo.
2. Enable GitHub Pages from the repo (deploy the root folder).
3. Change the public URL in three places only:
   - the `CNAME` file (one hostname, no `https://`)
   - the `site-url` meta tag near the top of `index.html`
   - this README
4. At your DNS host, add a CNAME from your subdomain (for example `terminal`) to `YOURUSER.github.io`.
5. In the GitHub repo, set the custom domain and verify it, then turn on HTTPS Enforce after DNS has propagated.

GitHub's guide: [Managing a custom domain for your GitHub Pages site](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

## Fonts

The page uses local subset woff2 files of [Inter](https://github.com/rsms/inter), [Space Grotesk](https://github.com/floriankarsten/space-grotesk), and [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), all under the SIL Open Font License 1.1. See `fonts/LICENSE.md`.

## License

MIT. The copyright holder line in `LICENSE` uses the placeholder name Sennin and should be confirmed before a public release.
