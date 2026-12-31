# Market baseline (assignment A): XRP, QNT, BTC, 30-day horizon

**Question:** At one shared UTC evidence cutoff (2026-12-31T21:46:52Z), confirm the identity and USD quotes of XRP,
QNT and BTC. Then establish a 30d direction base rate against no change, BTC-relative returns, volatility, spreads,
depth across independent venues, and liquidity shocks, and hand these findings to the final reviewer.

- `REPORT.md`: findings. Facts, derived values, inferences and unknowns are labelled separately.
- `metrics.json`: every derived number (output of `scripts/analyze.py`).
- `raw/`: unmodified public API responses, with the source URLs in `raw/manifest.txt`.
- `scripts/fetch.sh`: re-fetch (needs network; run from the repo root). `scripts/analyze.py`: recompute offline:
  `python3 -I research/market-baseline/scripts/analyze.py research/market-baseline/raw research/market-baseline/metrics.json`

**Limits:** This is not advice and contains no trade signals or guarantees. Price history covers only 2025-01 to
2026-12, a single bear regime. Trading fees, funding, liquidations (primary data), on-chain activity, holder
concentration, unlock schedules and regulation were not collected and are marked UNKNOWN. News items come from
secondary or low-tier sources and are marked unverified or conflicting. Order-book depth is a single snapshot.
This is an analyst handoff, not the final reviewed artifact.
