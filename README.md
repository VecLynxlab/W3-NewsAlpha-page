# News2Alpha

**News sentiment as alternative factors for AI trading agents.**

News2Alpha turns financial news into structured sentiment factors and feeds them to
an LLM trading agent, then evaluates the result through realistic backtesting.

> This repository is a **minimal public release** that shows the structure of the
> news → factor → agent → backtest pipeline. It intentionally omits the full
> dataset, experiment configurations, saved prompts, caches, and results.

## Pipeline

```
news articles ──► FinBERT sentiment ──► aggregated factors ──► Engine prompt ──► backtest
  (per user/day)     (analysis/)           (data/metrics.py)     (engine/)      (services/)
```

The aggregated factors go beyond a single sentiment score:

- **dispersion** — disagreement across news (`sigma_t`)
- **impact** — signal strength scaled by volume (`S_t · log(1+n)`)
- **bull/bear ratio** — positive vs. negative count
- **extreme ratio** — share of high-confidence items

These are formatted into a structured prompt that augments an LLM trading agent.

## Layout

```
sentinels/            # core package
├── analysis/         # FinBERT sentiment extraction
├── data/             # news loading + factor aggregation (metrics.py)
├── llm/              # LLM provider abstraction + translation
├── engine/           # Engine API client + prompt formatter
├── pipeline/         # generic pipeline base
├── pipelines/        # daily sentiment pipeline
├── services/         # sentiment + backtest orchestration
└── config.py         # config loader (env-var overridable)
scripts/
├── run_daily_pipeline.py      # daily sentiment (+ optional backtest)
└── run_backtest_standalone.py # standalone backtest launcher
examples/sample_data/  # tiny synthetic sample data
config/                # *.example.yaml — copy and fill in your own values
```

## Install

```bash
# Lightweight package install
pip install -e .

# Optional dependencies for FinBERT sentiment and LLM translation
pip install -e ".[sentiment,llm]"
```

## Configuration

```bash
cp config/config.example.yaml          config/config.yaml
cp config/backtest_config.example.yaml config/backtest_config.yaml
```

Secrets are read from environment variables first — never commit real keys:

```bash
export OPENAI_API_KEY=...   # or DEEPSEEK_API_KEY
export ENGINE_TOKEN=...        # token from your running Engine instance
```

## Usage

```bash
# Daily sentiment + factors on the synthetic sample
python scripts/run_daily_pipeline.py --no-backtest --no-strategy

# Optional standalone backtest (requires your own running trading engine)
python scripts/run_backtest_standalone.py --days 1 --symbols BTCUSDT ETHUSDT
```

## Dependencies & data

- **Data** — this public release includes only a tiny synthetic sample under
  `examples/sample_data/`. The full dataset is not included.
- **Optional dependencies** — install `.[sentiment,llm]` to run FinBERT sentiment
  analysis and LLM-based translation.
- **Trading engine** — the backtest stage talks to an external trading engine over
  its HTTP API. Run the engine yourself and point `engine.url` / `ENGINE_TOKEN` at it.
- **Local artifacts** — public entry points do not save prompts, caches, or backtest
  result files by default.

## License

MIT — see [LICENSE](LICENSE). The external trading engine is not included here.
