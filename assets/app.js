/* =============================================================================
   W3 NewsAlpha — project page interactivity
   - Reveal-on-scroll for .reveal sections
   - Feed: fetch JSON, render rows, filter by sentiment chip
   - Leaderboard: tab switch between ranking / trading
   - BibTeX copy button
   ========================================================================== */

(function () {
  "use strict";

  // ---------- reveal-on-scroll ----------
  function setupReveal() {
    const nodes = document.querySelectorAll(".reveal");
    if (!nodes.length || !("IntersectionObserver" in window)) {
      nodes.forEach((n) => n.classList.add("is-visible"));
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            e.target.classList.add("is-visible");
            io.unobserve(e.target);
          }
        }
      },
      { rootMargin: "0px 0px -10% 0px", threshold: 0.05 }
    );
    nodes.forEach((n) => io.observe(n));
  }

  // ---------- §1 bento sampler ----------
  function formatNum(n) {
    if (n >= 1000) return (n / 1000).toFixed(n >= 10000 ? 0 : 1) + "K";
    return String(n);
  }

  const ASSET_BRAND = {
    BTC:  "#F7931A",
    ETH:  "#627EEA",
    SOL:  "#9945FF",
    BNB:  "#F0B90B",
    XRP:  "#23292F",
    DOGE: "#C2A633",
    LUNA: "#FFD83D",
  };

  // pick a representative quartet (bull / bear / neutral / rumor).
  // skip the BTC ETF approval row — that's already the annotated record in the slip.
  function pickQuartet(items) {
    const skip = new Set(["2024-01-10T21:08:55Z"]);
    const byCat = { bull: null, bear: null, neutral: null, rumor: null };
    for (const it of items) {
      if (skip.has(it.ts_utc)) continue;
      if (!byCat[it.sentiment]) byCat[it.sentiment] = it;
    }
    return [byCat.bull, byCat.bear, byCat.neutral, byCat.rumor].filter(Boolean);
  }

  function renderBento(items) {
    const list = document.getElementById("bento-list");
    if (!list) return;
    list.innerHTML = "";
    list.removeAttribute("aria-busy");

    items.forEach((it) => {
      const card = document.createElement("article");
      card.className = "bento-card " + it.sentiment;
      card.dataset.sentiment = it.sentiment;

      const top = document.createElement("div");
      top.className = "bento-top";
      const coin = document.createElement("span");
      coin.className = "bento-coin";
      const dot = document.createElement("span");
      dot.className = "bento-coin-dot";
      dot.style.background = ASSET_BRAND[it.asset] || "#5C6168";
      coin.appendChild(dot);
      const sym = document.createElement("b");
      sym.textContent = it.asset;
      sym.style.color = "var(--fg)";
      sym.style.fontWeight = "600";
      coin.appendChild(sym);
      top.appendChild(coin);

      const alpha = document.createElement("span");
      const alphaCls =
        it.alpha_dir === "up" ? "up" : it.alpha_dir === "down" ? "down" : "flat";
      alpha.className = "bento-alpha " + alphaCls;
      alpha.textContent = it.alpha_15m;
      top.appendChild(alpha);

      const title = document.createElement("h4");
      title.className = "bento-title";
      title.textContent = it.title;

      const foot = document.createElement("div");
      foot.className = "bento-foot";
      const acts = document.createElement("span");
      acts.className = "bento-acts";
      const b = it.behaviors || {};
      acts.innerHTML =
        "<b>" + formatNum(b.click || 0) + "</b> click · " +
        "<b>" + formatNum(b.like || 0) + "</b> like · " +
        "<b>" + formatNum(b.comment || 0) + "</b> cmt";
      const date = document.createElement("span");
      date.className = "bento-date";
      date.textContent = it.date_label;
      foot.appendChild(acts);
      foot.appendChild(date);

      card.appendChild(top);
      card.appendChild(title);
      card.appendChild(foot);
      list.appendChild(card);
    });
  }

  function setupFeedFilters() {
    const filters = document.getElementById("feed-filters");
    if (!filters) return;
    filters.addEventListener("click", (ev) => {
      const btn = ev.target.closest(".feed-chip");
      if (!btn) return;
      filters
        .querySelectorAll(".feed-chip")
        .forEach((b) => b.classList.toggle("is-active", b === btn));
      const f = btn.dataset.filter;
      document.querySelectorAll(".bento-card").forEach((card) => {
        card.classList.toggle(
          "is-dim",
          f !== "all" && card.dataset.sentiment !== f
        );
      });
    });
  }

  function loadFeed() {
    fetch("assets/data/feed.json", { cache: "no-cache" })
      .then((r) => {
        if (!r.ok) throw new Error("feed.json " + r.status);
        return r.json();
      })
      .then((items) => {
        items.sort((a, b) => (a.ts_utc < b.ts_utc ? 1 : -1));
        renderBento(pickQuartet(items));
      })
      .catch((err) => {
        const list = document.getElementById("bento-list");
        if (list) {
          list.innerHTML =
            '<div class="bento-skel">// could not load samples (' + err.message + ")</div>";
          list.removeAttribute("aria-busy");
        }
      });
  }

  // ---------- leaderboard tabs ----------
  function setupBoard() {
    const tabs = document.querySelectorAll(".board-tab");
    if (!tabs.length) return;
    tabs.forEach((t) => {
      t.addEventListener("click", () => {
        tabs.forEach((b) => b.classList.toggle("is-active", b === t));
        const tab = t.dataset.tab;
        document.getElementById("board-rank").classList.toggle("hidden", tab !== "rank");
        document.getElementById("board-trade").classList.toggle("hidden", tab !== "trade");
      });
    });
  }

  // ---------- bibtex copy ----------
  function setupCopyBib() {
    const btn = document.getElementById("copy-bib");
    const pre = document.getElementById("bibtex");
    if (!btn || !pre) return;
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent.trim());
        btn.classList.add("copied");
        btn.textContent = "Copied ✓";
        setTimeout(() => {
          btn.classList.remove("copied");
          btn.textContent = "Copy BibTeX";
        }, 1600);
      } catch {
        btn.textContent = "Copy failed";
        setTimeout(() => (btn.textContent = "Copy BibTeX"), 1600);
      }
    });
  }

  // ---------- ticker bar ----------
  // illustrative sample feed, not real prices
  const TICKER_DATA = [
    { sym: "BTC",   price: "73,481.20", pct: "+2.41%", dir: "up",   ico: "#F7931A" },
    { sym: "ETH",   price: "3,924.18",  pct: "-0.82%", dir: "down", ico: "#627EEA" },
    { sym: "SOL",   price: "172.48",    pct: "+4.18%", dir: "up",   ico: "#9945FF" },
    { sym: "BNB",   price: "608.32",    pct: "+0.31%", dir: "up",   ico: "#F0B90B" },
    { sym: "XRP",   price: "0.5482",    pct: "-1.06%", dir: "down", ico: "#23292F" },
    { sym: "DOGE",  price: "0.1738",    pct: "+5.74%", dir: "up",   ico: "#C2A633" },
    { sym: "TON",   price: "6.92",      pct: "-0.18%", dir: "down", ico: "#0098EA" },
    { sym: "LINK",  price: "18.41",     pct: "+1.27%", dir: "up",   ico: "#2A5ADA" },
    { sym: "AVAX",  price: "42.17",     pct: "+2.05%", dir: "up",   ico: "#E84142" },
    { sym: "MATIC", price: "0.7184",    pct: "-2.34%", dir: "down", ico: "#8247E5" },
  ];

  function renderTicker() {
    const stream = document.getElementById("ticker-stream");
    if (!stream) return;
    const cycle = TICKER_DATA.concat(TICKER_DATA);
    stream.innerHTML = cycle
      .map(
        (t) =>
          '<span class="ticker-item">' +
          '<span class="ticker-ico" style="background:' + t.ico + '"></span>' +
          '<span class="ticker-sym">' + t.sym + '</span>' +
          '<span class="ticker-price">$' + t.price + '</span>' +
          '<span class="ticker-pct ' + t.dir + '">' + t.pct + '</span>' +
          '</span><span class="ticker-sep"></span>'
      )
      .join("");
  }

  // ---------- boot ----------
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
  function boot() {
    renderTicker();
    setupReveal();
    setupFeedFilters();
    setupBoard();
    setupCopyBib();
    loadFeed();
  }
})();
