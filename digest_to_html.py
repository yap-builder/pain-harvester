#!/usr/bin/env python3
"""Converter: pain digest (.md from fetch_pain.py) → self-contained .html.

Usage:
  python3 digest_to_html.py out/2026-06-23-pain-core20.md
  python3 digest_to_html.py out/2026-06-23-pain-core20.md --out custom.html

Writes a same-named .html next to the input. No dependencies. Phrases (predefined, matched)
appear as chip buttons with counters — you click instead of typing. Extra text search is optional.
"""
import argparse
import html
import json
import os
import re
import sys

def safe_url(u):
    """A link from someone else's post goes into href only with an http(s) scheme — otherwise '#' (anti-XSS)."""
    return u if isinstance(u, str) and u.startswith(("http://", "https://")) else "#"

CARD_RE = re.compile(r"^##\s+\[([^\]]+)\]\s+(.*)$")
META_RE = re.compile(r"^—\s+(.*)$")
MATCHED_RE = re.compile(r"matched\s+`([^`]+)`")


def parse(md_text):
    """Rough but robust parser for the fetch_pain.py format."""
    cards = []
    cur = None
    for line in md_text.splitlines():
        m = CARD_RE.match(line)
        if m:
            if cur:
                cards.append(cur)
            src = m.group(1)
            cur = {
                "source": src.split("/")[0],          # HN / SE
                "site": src,                            # HN / SE/stackoverflow
                "title": m.group(2).strip(),
                "quote": "", "url": "", "matched": "", "meta": "",
            }
            continue
        if cur is None:
            continue
        if line.startswith(">"):
            cur["quote"] += (" " if cur["quote"] else "") + line.lstrip("> ").rstrip()
        elif META_RE.match(line):
            cur["meta"] = META_RE.match(line).group(1).strip()
            mm = MATCHED_RE.search(line)
            if mm:
                cur["matched"] = mm.group(1)
        elif line.strip().startswith("http"):
            cur["url"] = line.strip()
    if cur:
        cards.append(cur)
    return cards


def _card_html(c):
    e = html.escape
    quote = f'<blockquote class="quote">{e(c["quote"])}</blockquote>' if c["quote"] else ""
    return (
        f'<article class="card">'
        f'<a class="t" href="{e(safe_url(c["url"]))}" target="_blank" rel="noopener">{e(c["title"])}</a>'
        f'<div class="badges"><span class="badge src">{e(c["site"])}</span></div>'
        f'{quote}'
        f'<div class="meta">{e(c["meta"])}</div>'
        f'</article>'
    )


def render(cards, title):
    """Fully static HTML, no JavaScript. Cards are grouped by matched phrase
    into native <details> — they expand on click and work in any viewer."""
    e = html.escape
    groups = {}
    for c in cards:
        groups.setdefault(c["matched"] or "(no phrase)", []).append(c)
    # phrases sorted by descending card count
    order = sorted(groups, key=lambda k: -len(groups[k]))

    sections = []
    for i, phr in enumerate(order):
        cs = groups[phr]
        hn = sum(1 for c in cs if c["source"] == "HN")
        se = sum(1 for c in cs if c["source"] == "SE")
        bits = []
        if hn:
            bits.append(f"HN&nbsp;{hn}")
        if se:
            bits.append(f"SE&nbsp;{se}")
        sub = " · ".join(bits)
        body = "".join(_card_html(c) for c in cs)
        op = " open" if i == 0 else ""
        sections.append(
            f'<details{op}><summary><span class="ph">{e(phr)}</span>'
            f'<span class="n">{sub}</span></summary>{body}</details>'
        )
    body = "\n".join(sections)

    return f"""<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<style>
:root{{color-scheme:dark}}
*{{box-sizing:border-box}}
body{{margin:0;font:15px/1.5 -apple-system,system-ui,sans-serif;background:#0d1117;color:#e6edf3}}
header{{background:#161b22;border-bottom:1px solid #30363d;padding:14px 16px}}
h1{{font-size:16px;margin:0}}
.sub{{font-size:12px;color:#8b949e;margin-top:5px}}
main{{padding:10px 14px;max-width:820px;margin:0 auto}}
details{{background:#161b22;border:1px solid #30363d;border-radius:10px;margin:0 0 9px;overflow:hidden}}
summary{{cursor:pointer;padding:12px 14px;font-weight:600;display:flex;justify-content:space-between;align-items:center;gap:10px;list-style:none}}
summary::-webkit-details-marker{{display:none}}
summary::before{{content:"▸";color:#8b949e;margin-right:8px;font-weight:400}}
details[open] summary::before{{content:"▾"}}
.ph{{flex:1}}
.n{{font-size:11px;color:#7ee787;font-weight:600;white-space:nowrap}}
.card{{border-top:1px solid #21262d;padding:12px 14px}}
.card a.t{{color:#58a6ff;text-decoration:none;font-weight:600;font-size:14.5px}}
.badges{{margin:6px 0}}
.badge{{font-size:11px;padding:2px 7px;border-radius:20px;background:#21262d;color:#d2a8ff;border:1px solid #553098}}
.quote{{color:#adbac7;font-size:13px;margin:6px 0 0;border-left:2px solid #30363d;padding:0 0 0 10px}}
.meta{{color:#6e7681;font-size:11px;margin-top:6px}}
</style></head><body>
<header><a href="/" style="color:#8b949e;text-decoration:none;font-size:12px">&#8592; back</a>
<h1>{e(title)}</h1>
<div class="sub">{len(cards)} cards · grouped by phrase · tap a phrase to expand · no scripts</div>
</header>
<main>
{body}
</main>
</body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    if not os.path.isfile(args.md):
        sys.exit(f"file not found: {args.md}")
    with open(args.md, encoding="utf-8") as f:
        text = f.read()
    cards = parse(text)
    if not cards:
        sys.exit("no cards recognized — different digest format?")
    title = text.splitlines()[0].lstrip("# ").strip() or "pain digest"
    out = args.out or os.path.splitext(args.md)[0] + ".html"
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(cards, title))
    print(f"OK: {len(cards)} cards → {out}")


if __name__ == "__main__":
    main()
