#!/usr/bin/env python3
"""Build the masked-link site from links.csv.

Each row becomes  _site/<key>/index.html  ->  https://go.woop.world/<key>
  mode "mask"     : page with Gleam's Embedded Widget Code + Open Graph tags.
                    iPhone/iPad (any browser) and desktop Safari block third-party
                    cookies, which breaks the embed, so those visitors are sent
                    straight to the Gleam URL instead (keeps ?utm_ tags).
  mode "redirect" : page that forwards to the Gleam URL (keeps ?utm_ tags)

Usage:  python scripts/build_site.py            (writes _site/)
        python scripts/build_site.py --check    (validate links.csv only)
"""
import argparse, csv, html, os, re, shutil, sys

BASE_URL = os.environ.get("BASE_URL", "https://go.woop.world").rstrip("/")
FALLBACK_URL = os.environ.get("FALLBACK_URL", "https://woop.world")
KEY_RE = re.compile(r"^[a-z0-9]([a-z0-9\-_/]*[a-z0-9])?$")
RESERVED = {"404.html", "index.html", "cname", ".nojekyll", "assets"}

MASK = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta property="og:url" content="{url}" />
<meta property="og:title" content="{title}" />
<meta property="og:type" content="website" />
{image_tags}<style>body{{margin:0;font-family:system-ui,sans-serif;background:#fff}}.wrap{{max-width:720px;margin:0 auto;padding:16px}}</style>
<script>
/* Safari-engine browsers (every iPhone/iPad browser, desktop Safari) block Gleam's
   third-party cookies inside the embed ("Cookies Are Blocked"). Send them to Gleam. */
var ua=navigator.userAgent,
ios=/iP(hone|ad|od)/.test(ua)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1),
safari=/Safari\\//.test(ua)&&!/Chrome|Chromium|Edg|OPR|Android|Firefox/.test(ua);
window.goBlocked=ios||safari;
if(window.goBlocked){{var u={url_js};if(location.search){{u+=(u.indexOf('?')<0?'?':'&')+location.search.slice(1);}}location.replace(u);}}
</script>
</head>
<body>
<div class="wrap">
<a class="e-widget no-button generic-loader" href="{url}" rel="nofollow">{title}</a>
<script>if(!window.goBlocked){{var g=document.createElement("script");g.src="https://widget.gleamjs.io/e.js";g.async=true;document.body.appendChild(g);}}</script>
</div>
</body>
</html>
"""

REDIRECT = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{title}</title>
<meta property="og:title" content="{title}" />
{image_tags}<meta http-equiv="refresh" content="0;url={url}">
<script>var u={url_js};if(location.search){{u+=(u.indexOf('?')<0?'?':'&')+location.search.slice(1);}}location.replace(u);</script>
</head><body><a href="{url}">Continue</a></body></html>
"""

FALLBACK = """<!DOCTYPE html><html><head><meta charset="utf-8">
<meta http-equiv="refresh" content="0;url={u}"><script>location.replace("{u}")</script>
</head><body><a href="{u}">woop.world</a></body></html>
"""

# 404 page: retries the address in lowercase (so /Pregnant-in-India works),
# otherwise sends the visitor to the fallback site.
NOT_FOUND = """<!DOCTYPE html><html><head><meta charset="utf-8"><script>
var p=location.pathname,l=p.toLowerCase().replace(/\\/+$/,"");
if(l&&l!==p.replace(/\\/+$/,"")){{location.replace(l+"/"+location.search);}}
else{{location.replace("{u}");}}
</script></head><body><a href="{u}">woop.world</a></body></html>
"""


def load(path):
    rows, errors, seen = [], [], set()
    with open(path, newline="", encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            key = (r.get("key") or "").strip().lower().strip("/")
            url = (r.get("url") or "").strip()
            if not key and not url:
                continue
            if not key:  # auto-name from the end of the Gleam URL
                key = re.sub(r"[^a-z0-9\-_]", "-", url.rstrip("/").split("/")[-1].lower()).strip("-")
            mode = (r.get("mode") or "mask").strip().lower()
            title = (r.get("title") or "").strip() or "WOOP Little Wins"
            image = (r.get("image") or "").strip()
            if not KEY_RE.match(key) or key in RESERVED:
                errors.append(f"line {i}: bad key '{key}' (use a-z, 0-9, -, _, /)")
            if not url.startswith("https://"):
                errors.append(f"line {i}: url must start with https://")
            if mode not in ("mask", "redirect"):
                errors.append(f"line {i}: mode must be 'mask' or 'redirect'")
            if image and not image.startswith("https://"):
                errors.append(f"line {i}: image must start with https://")
            if key in seen:
                errors.append(f"line {i}: duplicate key '{key}'")
            seen.add(key)
            rows.append(dict(key=key, url=url, mode=mode, title=title, image=image))
    return rows, errors


def render(row):
    e = lambda s: html.escape(s, quote=True)
    image_tags = ""
    if row["image"]:
        image_tags = (f'<meta property="og:image" content="{e(row["image"])}" />\n'
                      '<meta name="twitter:card" content="summary_large_image" />\n')
    tpl = MASK if row["mode"] == "mask" else REDIRECT
    return tpl.format(title=e(row["title"]), url=e(row["url"]), image_tags=image_tags,
                      url_js='"' + row["url"].replace("\\", "\\\\").replace('"', '\\"') + '"')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="links.csv")
    ap.add_argument("--out", default="_site")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    rows, errors = load(a.csv)
    if errors:
        print("links.csv problems:\n  " + "\n  ".join(errors))
        sys.exit(1)

    table = ["| Masked link | Goes to | Mode |", "| --- | --- | --- |"]
    table += [f"| {BASE_URL}/{r['key']} | {r['url']} | {r['mode']} |" for r in sorted(rows, key=lambda r: r["key"])]
    print(f"{len(rows)} links OK\n" + "\n".join(table))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## Live links\n\n" + "\n".join(table) + "\n")
    if a.check:
        return

    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(a.out)
    for r in rows:
        d = os.path.join(a.out, r["key"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(render(r))
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(FALLBACK.format(u=html.escape(FALLBACK_URL)))
    with open(os.path.join(a.out, "404.html"), "w", encoding="utf-8") as f:
        f.write(NOT_FOUND.format(u=html.escape(FALLBACK_URL)))
    open(os.path.join(a.out, ".nojekyll"), "w").close()
    print(f"Built {len(rows)} pages in {a.out}/")


if __name__ == "__main__":
    main()
