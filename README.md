# W³ NewsAlpha — Project Homepage

Static project page for **W³: A News-to-Alpha Benchmark for Utility-Driven Web3 Recommendation and Trading Backtesting** (submitted to KDD '26).

- **Live:** https://veclynxlab.github.io/W3-NewsAlpha-page/
- **Dataset:** https://huggingface.co/datasets/jining-luan/W3-NewsAlpha (gated, CC BY-NC 4.0)

## Local preview

No build step. The feed loader uses `fetch()` so opening `index.html` from disk fails CORS — serve it with anything.

```bash
python -m http.server 8000
# open http://localhost:8000
```

## Stack

- Pure HTML + CSS + JS, no framework
- IBM Plex Serif (display) + Inter (body) + IBM Plex Mono (digits) via Google Fonts
- One file each: `index.html` · `assets/style.css` · `assets/app.js`
- Ticker + sample-records data in `assets/data/feed.json`

## Visual lineage

- SkillLens dark-slate "instrument-grade" base
- 528btc-style sample-records stream density
- Bloomberg / Binance trading-terminal palette (amber accent, candlestick mark)
- ACM paper §-numbered section heads, ★-marked best row

## Editing content

| What | File | Where |
|---|---|---|
| Headline numbers | `index.html` | `.hero-stripe` |
| Trust signals row | `index.html` | `.trust-row` |
| Authors & affiliations | `index.html` | `.hero-authors` + `.foot-affil` |
| Sample records | `assets/data/feed.json` | array of items |
| Leaderboard tables | `index.html` | `<table class="board">` |
| 5-step pipeline | `index.html` | `<div class="flow-table">` |
| BibTeX | `index.html` | `<pre id="bibtex">` |
| Color palette | `assets/style.css` | `:root` block |
| Ticker prices | `assets/app.js` | `TICKER_DATA` |

## License

Homepage source: MIT.
The W³ dataset itself is under CC BY-NC 4.0 with a research-use addendum — see the dataset card on Hugging Face for terms.
