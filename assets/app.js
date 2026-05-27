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

  // ---------- feed ----------
  function formatNum(n) {
    if (n >= 1000) return (n / 1000).toFixed(n >= 10000 ? 0 : 1) + "K";
    return String(n);
  }

  function renderFeed(items) {
    const list = document.getElementById("feed-list");
    if (!list) return;
    list.innerHTML = "";
    list.removeAttribute("aria-busy");

    items.forEach((it) => {
      const li = document.createElement("li");
      li.className = "feed-item feed-" + it.sentiment;
      li.dataset.sentiment = it.sentiment;

      const time = document.createElement("div");
      time.className = "feed-time";
      time.innerHTML =
        '<span class="feed-date">' + it.date_label + "</span>" + it.time_label + " UTC";

      const body = document.createElement("div");
      body.className = "feed-body";
      const titleEl = document.createElement("p");
      titleEl.className = "feed-title";
      titleEl.textContent = it.title;
      body.appendChild(titleEl);

      const meta = document.createElement("div");
      meta.className = "feed-meta";
      const b = it.behaviors || {};
      meta.innerHTML =
        '<span><b>' + formatNum(b.click || 0) + "</b> click</span>" +
        '<span><b>' + formatNum(b.like || 0) + "</b> like</span>" +
        '<span><b>' + formatNum(b.collect || 0) + "</b> collect</span>" +
        '<span><b>' + formatNum(b.comment || 0) + "</b> comment</span>" +
        '<span><b>' + formatNum(b.dislike || 0) + "</b> dislike</span>" +
        "<span>" + it.source + "</span>";
      body.appendChild(meta);

      const right = document.createElement("div");
      right.className = "feed-right";
      const chip = document.createElement("span");
      const chipCls =
        it.sentiment === "bull"
          ? "is-good"
          : it.sentiment === "bear"
          ? "is-bad"
          : it.sentiment === "rumor"
          ? "is-warn"
          : "";
      chip.className = "feed-chip-mini " + chipCls;
      chip.textContent = it.tag;
      right.appendChild(chip);

      const pnl = document.createElement("span");
      const pnlCls =
        it.alpha_dir === "up"
          ? "is-good"
          : it.alpha_dir === "down"
          ? "is-bad"
          : "is-flat";
      pnl.className = "feed-pnl " + pnlCls;
      pnl.textContent = it.alpha_15m + " · 15m";
      right.appendChild(pnl);

      const asset = document.createElement("span");
      asset.className = "feed-asset";
      asset.textContent = it.asset;
      right.appendChild(asset);

      li.appendChild(time);
      li.appendChild(body);
      li.appendChild(right);
      list.appendChild(li);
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
      document.querySelectorAll(".feed-item").forEach((row) => {
        row.classList.toggle(
          "hidden",
          f !== "all" && row.dataset.sentiment !== f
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
        renderFeed(items);
      })
      .catch((err) => {
        const list = document.getElementById("feed-list");
        if (list) {
          list.innerHTML =
            '<li class="feed-skeleton">// could not load sample stream (' +
            err.message +
            ")</li>";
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
