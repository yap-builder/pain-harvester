# pain-harvester

![tests](https://github.com/yap-builder/pain-harvester/actions/workflows/tests.yml/badge.svg)

Scrapes dev communities (Reddit, Hacker News) for posts where people describe real
problems, filters out promo and hallucinated "pain", and compiles a weekly top-5
digest: every pain backed by a verbatim quote from the original post.

I built this because I kept catching LLMs inventing market "pain" that sounded
convincing but didn't exist in the source. This pipeline is my answer: no quote,
no pain.

## How it works

```
reddit_fetch.py   -> anonymous Playwright (WebKit) crawl of your subreddit list
fetch_pain.py     -> Hacker News (Algolia) + StackExchange search by your phrases, stdlib, no keys
reddit_build.py   -> deterministic triage: dedup, anti-promo, heuristic pain score
reddit_ai_score.py-> LLM scoring with an evidence gate (see below)
weekly_issue.py   -> weekly issue: dedup into themes, top-5, static HTML/txt
serve.py          -> tiny local server for the live page (no JS on the page)
```

### The three guards (the actual point of this repo)

1. **Verbatim-quote gate.** Every pain must carry a quote copied word-for-word from
   the post *body*. The quote is verified by normalized substring match against the
   source; no match means the pain is discarded. Title echoes are rejected too: quoting
   the headline back is a summary, not evidence.
2. **Deterministic promo pre-filter.** Launch posts ("Show HN", "I built…",
   "Roast my…") are cut by regex *before* any LLM sees them, so self-promo can't
   masquerade as someone's pain.
3. **Validated LLM dedup, no embeddings.** One LLM pass groups pains describing the
   same problem. The response is strictly validated (ids in range, no cross-theme
   duplicates); unnamed groups fall back to singleton themes so nothing is silently
   lost.

Real run (2026-07-02): 157 posts -> 11 promo cut -> 39 pains with verified quotes
-> 17 themes -> top-5.

## Honest status

- Works: the full pipeline end-to-end (fetch -> triage -> score -> issue) and the
  unit-test suite (`pytest`, green in CI).
- On my Mac, as of December 2026: only the nightly collection (Reddit, HN/StackExchange,
  triage) still runs. The LLM scoring last completed on 2026-07-30; the weekly issue was
  switched off on 2026-12-09.
- No built-in lists: you bring your own subreddits and search phrases (see Run).
- Rough edges: the triage heuristics (`reddit_build.py`) and the LLM prompt
  (`reddit_ai_score.py`) are still tuned to my domains (AI agents / dev tools / indie SaaS);
  Reddit crawling needs Playwright WebKit (in my 2026 tests Chromium got bot-blocked);
  the LLM steps assume a local `claude` CLI.
- Not included: my scraped data (`out/` is gitignored); run it yourself.
- Terms of service: Reddit is crawled with a headless browser, which their ToS
  does not welcome. This is a personal research tool, run it accordingly (low
  volume, anonymous read-only, no republishing of full posts). HN is fetched via
  the public Algolia API. StackExchange content is CC BY-SA; it stays in the
  local digest and is excluded from the published issue by default.

## Run

```bash
python3 -m venv venv && venv/bin/pip install playwright pytest && venv/bin/playwright install webkit
cp subreddits.example.txt subreddits.txt
cp pain-queries.example.txt pain-queries.txt
```

Edit the two lists: your subreddits, your search phrases. Then run the steps in order:

```bash
venv/bin/python reddit_fetch.py
python3 fetch_pain.py --queries @pain-queries.txt --label core20 --out ./out
python3 reddit_build.py
python3 reddit_ai_score.py
python3 weekly_issue.py
```

1. `reddit_fetch.py` crawls Reddit.
2. `fetch_pain.py` searches Hacker News and StackExchange. Keep the label `core20`: the
   scoring step looks for that name.
3. `reddit_build.py` does the triage.
4. `reddit_ai_score.py` does the LLM scoring. It needs the `claude` CLI, logged in, and uses
   your Claude plan. The model gets no tools: the posts it reads are strangers' text.
5. `weekly_issue.py` builds the issue in `out/weekly/`.

To see the scored list in a browser, run `python3 serve.py` and open http://127.0.0.1:8772
(another port: `python3 serve.py 8080`).
Python 3.9 or newer.

Both lists are plain text: one entry per line, `#` starts a comment, the `r/` prefix is
optional. Both are gitignored, so they stay on your machine. There are no built-in lists:
without them, `reddit_fetch.py` and `fetch_pain.py` stop and print the `cp` command above.
Each Reddit run prints a post count per subreddit; a subreddit with 0 posts is worth a
spelling check.

MIT license.
