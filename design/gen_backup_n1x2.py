#!/usr/bin/env python3
"""N1xN2 hybrid: clean airy base (N1) + raw brutalist character (N2).
demo-issue.json → out/weekly/mockup-n1x2-demo.html. No JS, self-contained."""
import html
import json
import os
import sys

WEEKLY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "weekly")
issue = json.load(open(sys.argv[1], encoding="utf-8"))
e = html.escape
W = e(issue["week"])
N = str(len(issue["themes"]))
MARK = "PAINWEEKLY"


def src(m):
    s = m.get("source", "")
    return s.split(" ", 1)[1] if s[:1] in "\U0001F534\U0001F7E0" else s


CSS = """
:root{--bg:#fbfbf9;--ink:#0b0b0b;--soft:#54524d;--faint:#9a978e;--line:#e7e5df;--acc:#e8402f}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);
 font:16px/1.58 -apple-system,BlinkMacSystemFont,'Helvetica Neue',system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:620px;margin:0 auto;padding:30px 22px 80px}
.brand{display:flex;justify-content:space-between;align-items:center;
 font:700 11px/1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:2px;text-transform:uppercase}
.brand .m{color:var(--acc)}.brand .e{color:var(--faint)}
h1{font-size:39px;font-weight:800;letter-spacing:-.8px;line-height:1.05;margin:20px 0 16px}
.promise{font-size:16px;line-height:1.5;color:var(--soft);max-width:40ch}
.promise b{color:var(--ink);font-weight:700;box-shadow:inset 0 -8px 0 rgba(232,64,47,.16)}
.hr{border-top:3px solid var(--ink);margin:28px 0 0}
.item{padding:30px 0;border-bottom:1px solid var(--line);display:grid;grid-template-columns:46px 1fr;gap:0 14px}
.num{font:800 17px/1 ui-monospace,monospace;color:var(--acc);padding-top:5px}
.body h2{margin:10px 0 4px}
.kick{display:flex;gap:8px;flex-wrap:wrap;font:700 10.5px/1 ui-monospace,monospace;letter-spacing:.8px;text-transform:uppercase}
.chip{border:1.5px solid var(--ink);padding:4px 8px;color:var(--ink)}
.chip.cnt{background:var(--acc);border-color:var(--acc);color:#fff}
h2{font-size:22px;font-weight:750;line-height:1.26;letter-spacing:-.2px}
blockquote{font-size:16.5px;line-height:1.55;color:var(--soft);border-left:4px solid var(--acc);padding-left:14px}
blockquote::before{content:"\\201C"}blockquote::after{content:"\\201D"}
.go{display:inline-block;color:var(--ink);text-decoration:none;
 font:700 12px/1 ui-monospace,monospace;letter-spacing:.5px;text-transform:uppercase;
 border-bottom:2px solid var(--acc);padding-bottom:2px}
.pain{margin-top:14px}
.pain .pt{font-weight:700;font-size:15px;margin-bottom:6px}
.foot{margin-top:34px;font-size:13px;line-height:1.7;color:var(--faint)}
.foot .cta{color:var(--ink);font-size:16px;font-weight:700;margin-bottom:8px}
.foot .cta b{color:var(--acc)}
"""


def rows():
    out = []
    for i, t in enumerate(issue["themes"], 1):
        # honest counter: posts in the topic, every counted post visible with its own link
        c = ('<div class="kick"><span class="chip cnt">%d posts</span></div>' % t["count"]) if t.get("count", 1) > 1 else ""
        blocks = []
        for m in t.get("members", []):
            pain = (m.get("pain") or "").strip()
            title = ('<div class="pt">%s</div>' % e(pain)) if pain and pain != t["label"] else ""
            blocks.append('<div class="pain">%s<blockquote>%s</blockquote>'
                          '<a class="go" href="%s">%s &#8599;</a></div>'
                          % (title, e(m.get("quote", "")), e(m.get("url", "")), e(src(m) or "Source")))
        out.append(
            '<article class="item"><div class="num">%02d</div>'
            '<div class="body">%s<h2>%s</h2>%s</div></article>'
            % (i, c, e(t["label"]), "".join(blocks)))
    return "\n".join(out)


inner = ('<div class="brand"><span class="m">&#9670; ' + MARK + '</span>'
         '<span class="e">week ' + W + '</span></div>'
         '<h1>What the dev community<br>is struggling with</h1>'
         '<p class="promise">Top-' + N + ' topics of the week from Reddit and Hacker News. Every pain is '
         'a <b>verbatim quote</b> from the post. No paraphrase, no promo.</p>'
         '<div class="hr"></div>' + rows() +
         '<footer class="foot"><div class="cta">Useful? Comes out <b>every week</b>.</div>'
         'Method: verbatim quote from the post body, promo filtered out, posts grouped into topic sections.</footer>')

s = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
     '<meta name="viewport" content="width=device-width,initial-scale=1">'
     '<title>' + MARK + ' · ' + W + '</title><style>' + CSS + '</style></head>'
     '<body><div class="wrap">' + inner + '</div></body></html>')
p = os.path.join(WEEKLY, "mockup-n1x2-demo.html")
open(p, "w", encoding="utf-8").write(s)
print("wrote", p)
