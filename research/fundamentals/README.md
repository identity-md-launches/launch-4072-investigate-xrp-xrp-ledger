# Fundamentals handoff (assignment B)

**Question:** For XRP, QNT and BTC at the shared **2026-12-31T21:46:52Z** cutoff and a 30-day horizon, what do verified chain use, supply, concentration, development, restrictions and spot liquidity support? What evidence conflicts or remains missing?

`REPORT.md` is an analyst handoff for the final reviewer, not a final artifact or advice. It distinguishes facts, derived values, inferences and unknowns. It builds on the accepted [market baseline](../market-baseline/README.md) for the *same* USD quote and order-book snapshots, while developing an independent fundamentals case. `raw/` contains saved public chain/indexer responses; [the manifest](raw/manifest.md) records URLs and timing limits. `metrics.json` contains derived numbers.

Recompute derived metrics offline:

```sh
python3 -I research/fundamentals/scripts/analyze.py
```

To repeat the Ethereum read-only extraction on a networked machine, set `ETH_RPC` to a trusted archive-capable Ethereum mainnet JSON-RPC endpoint and run `python3 research/fundamentals/scripts/qnt_chain.py`. The script makes only read calls and writes state, recent Transfer logs, historical zero-sender Transfer logs and activity counts to `raw/`. The saved logs are gzip-compressed JSON so the handoff can be checked without network access. No private RPC URL or account data is included.

**Limits:** XRP and BTC daily address series are indexer measurements ending Dec 30. The XRP indexer published its series after the shared cutoff; only pre-cutoff days are used. QNT direct logs are exact to an Ethereum block five seconds before cutoff, but Transfer-event addresses are not users and do not capture Fusion's private activity. Holder identities, custodian-adjusted concentration, QNT mint authority retirement, January XRP net escrow release, costs and withdrawal status were not established. The Bitcoin subsidy arithmetic is a ceiling at a nearby reference block, not a full UTXO or coinbase audit.
