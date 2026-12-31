# Assignment A: market baseline for XRP, QNT, BTC (30-day horizon)

Request: `{"format":"FIN/2","category":"crypto","ids":["XRP","QNT","BTC"],"days":30,"language":"en"}`
Role: analyst handoff to the final reviewer. **This is not a final artifact and not advice.** It makes no trade
recommendation and no guarantee. It only describes what the evidence shows.

Labels used throughout: **[FACT]** means a value read directly from a cited source at the cutoff. **[DERIVED]** means
arithmetic on those values, done by `scripts/analyze.py`. **[INFERENCE]** means analyst judgement. **[UNKNOWN]** means
the value was not established.

## 0. Evidence cutoff (one cutoff shared by all IDs)

| Item | Value |
|---|---|
| Evidence cutoff (UTC) | **2026-12-31T21:46:52Z** (`raw/fetched_at_utc.txt`). All three IDs share it. |
| Last completed daily close used for windows | 2026-12-31T00:00:00Z (the Kraken/Coinbase daily candle that opened 2026-12-30) |
| Snapshot window | 2026-12-31T21:46:52Z to about 21:48Z. Quotes are not perfectly simultaneous; seconds-level skew is visible in the per-quote timestamps in `metrics.json`. |
| Exception | `raw/ethplorer_qnt_token.json` was fetched a few minutes after the cutoff. It is used **only** to check contract identity, not for prices. |

Units: prices are USD per 1 coin unless they are marked USDT. Returns are simple fractions shown as %. Volatility is the
annualised standard deviation of daily log returns, using √365. Spreads and slippage are in basis points (bps). Depth
and volume are USD notional.

## 1. Identity checks

| ID | Asset / chain | Origin 1 | Origin 2 | Status |
|---|---|---|---|---|
| XRP | Native asset of the XRP Ledger (no contract) | CoinGecko `coins/ripple`: no platform contract; explorers xrpscan, bithomp | Kraken pair `XXRPZUSD`, Coinbase `XRP-USD` (native deposits) | [FACT] Native. Wrapped or bridged XRP on other chains was **not reviewed** [UNKNOWN]. |
| QNT | ERC-20 on Ethereum `0x4a220e6096b25eadb88358cb44068a3248254675`, 18 decimals | CoinGecko `coins/quant-network` (`detail_platforms.ethereum`) | Ethplorer `getTokenInfo`: name "Quant", 18 decimals, created 2018-04-06 (creationTimestamp 1523044361), creator `0xf5e3…c4bc` | [FACT] The contract matches at two origins. Both are third-party indexers, and Quant's own site was not checked. CoinGecko also lists an **Energi-chain representation** `0x462b35452e552a66b519ecf70aedb1835d434965`, a bridge or wrapper whose backing and liquidity were **not checked** [UNKNOWN]. |
| BTC | Native Bitcoin (SHA-256, genesis 2009-01-03) | CoinGecko `coins/bitcoin` | Kraken `XXBTZUSD` / Coinbase `BTC-USD` | [FACT] Native. Wrapped BTC (WBTC, cbBTC, etc.) is out of scope and was not priced. |

Supply conflict for QNT. [FACT] CoinGecko reports circulating supply as 14,556,178 against total and max supply of
14,612,493. Ethplorer reports `availableSupply` as 12,072,738. The difference of about 2.48M QNT, roughly 17%, probably
reflects different treatment of treasury, locked or licence-locked tokens [INFERENCE]. Holder concentration net of
custodians was **not computed** [UNKNOWN].

## 2. Spot quotes at the cutoff (independent domains)

[FACT] from `raw/kraken_ticker.json`, `raw/coinbase_ticker_*.json`, `raw/binance_24h_*.json` and `raw/coingecko_simple.json`.
USDT/USD on Kraken was 0.99864 and on CoinGecko about 1.0. [DERIVED] Binance USDT prices were converted at the Kraken
USDT/USD rate.

| ID | Kraken USD last (bid/ask) | Coinbase USD last (bid/ask) | Binance USDT last → USD | CoinGecko aggregate | Kraken vs Coinbase |
|---|---|---|---|---|---|
| XRP | 0.74194 (0.74178/0.74179) | 0.7417 (0.7416/0.7417) | 0.7429 → 0.74189 | 0.742256 | +3.2 bps |
| QNT | 114.80 (114.79/114.86) | 114.79 (114.75/114.84) | 114.96 → 114.80 | 114.81 | +0.9 bps |
| BTC | 49,387.0 (49,386.9/49,387.0) | 49,382.47 (49,382.46/49,382.47) | 49,453.18 → 49,385.92 | 49,396 | +0.9 bps |

[DERIVED] Kraken and Coinbase, two independent USD venues, agree within 4 bps for all three IDs. Nothing suggests a
copied or stale quote. CoinGecko is an aggregator that may include these venues, so it is **not independent** of them.

## 3. Returns: two independent origins (daily closes at 00:00 UTC, to 2026-12-31T00:00Z)

[FACT/DERIVED] from `raw/kraken_ohlc_*.json` and `raw/coinbase_candles_*.json`, with CoinGecko as a third check.

| ID | 7d | prior 7d | 14d | 30d Kraken / Coinbase / CoinGecko | 90d | 365d (Kraken) |
|---|---|---|---|---|---|---|
| XRP | −2.33% | +5.68% | +3.22% | −19.71% / −19.69% / −19.67% | −49.4% | −59.7% |
| QNT | −4.44% | +5.40% | +0.72% | −19.09% / −19.01% / −19.03% | −53.8% | +61.0% |
| BTC | +6.25% | +6.88% | +13.56% | −16.11% / −16.11% / −16.10% | −41.1% | −43.5% |

The three origins agree within 0.1 percentage points on 30d returns.

**BTC-relative 30d** [DERIVED]: XRP −4.29%, QNT −3.55%. Both underperformed BTC.
**7d momentum vs BTC** [DERIVED]: XRP and QNT were negative over 7d while BTC was +6.3%, so relative 7d momentum is
weak for both alts.

### Volatility and BTC exposure (Kraken daily log returns)

| ID | Vol 30d (ann.) | Vol 90d (ann.) | Beta to BTC 30d / 90d | Corr to BTC 30d / 90d |
|---|---|---|---|---|
| XRP | 75.2% | 61.1% | 0.75 / 0.86 | 0.92 / 0.86 |
| QNT | 90.6% | 86.5% | 0.79 / 0.95 | 0.80 / 0.67 |
| BTC | 91.5% | 60.9% | n/a | n/a |

[INFERENCE] Most of the 30d moves for XRP and QNT are explained by BTC exposure, with correlations of 0.80 to 0.92.
The idiosyncratic part is small and negative. BTC's 30d volatility is inflated by the 2026-12-04/05 shock.

## 4. Liquidity shock in the window (2026-12-04 to 12-05)

- [FACT] Kraken daily closes: BTC went from 58,865.8 (Dec 3 close) to 45,432.7 (Dec 5 close), about −22.8%. XRP went
  from 0.926 to 0.735, about −20.6%. QNT went from 141.95 to 117.09, about −17.5%. The largest intraday range on
  Kraken came on the candle opened 2026-12-04: BTC 25.9%, XRP 34.0%, QNT 28.3%. Kraken USD volume exceeded twice its
  30d median on Dec 3 to 5 for all three IDs.
- [FACT, secondary press; figures conflict] Reports put the BTC intraday low at about $41,666 on Dec 4, with some
  claiming about $40.8k on Dec 5. Crypto-wide liquidations are reported as $3.62B to $3.67B, mostly longs. Cited
  drivers include an NSA post-quantum advisory dated 2 Dec 2026, November spot-ETF outflows, rate expectations and an
  AI-stock selloff. Sources: https://www.gncrypto.news/news/bitcoin-falls-41666-crypto-liquidations-3-62-billion/ ,
  https://liquidate.fun/report/2026-12-04 , https://beforepump.com/blog/crypto-liquidations-december-2026/ ,
  https://cryptonews.net/news/bitcoin/33971662 . **These are low-tier sources, some of which may be AI-generated.**
  The causes are not verified, and liquidation totals were not checked against a primary dataset such as CoinGlass
  [UNKNOWN].
- [INFERENCE] The shock was market-wide and led by BTC. It was not specific to XRP or QNT. Funding rates and open
  interest were **not collected** [UNKNOWN], so funding and liquidation effects cannot be separated from spot
  exposure using this evidence.

## 5. Volume, spreads and executable depth (snapshot at the cutoff)

[FACT/DERIVED] from the order books in `raw/`. Slippage is the average-price shortfall versus best bid when selling
the stated USD notional into the visible book. "Half depth" scales every level to 50% as a stress test.

| ID | Venue | 24h vol USD | Spread bps | Bid depth ±1% USD | Sell $100k slip (full / half depth) | Sell $1M slip (full / half depth) |
|---|---|---|---|---|---|---|
| XRP | Kraken | 23.1M | 0.13 | 2.66M | 2.2 / 3.1 | 15.0 / 26.3 |
| XRP | Coinbase | 85.9M | 1.35 | 4.00M | 3.4 / 5.2 | 22.0 / 37.2 |
| XRP | Binance (USDT) | 98.7M | 1.35 | 1.56M | 3.3 / 4.3 | 16.7 / 67.1 |
| QNT | Kraken | 2.07M | 6.1 | 0.25M | 17.6 / 34.6 | 1,545 / book exhausted |
| QNT | Coinbase | 3.20M | 7.8 | 0.31M | 8.9 / 18.9 | book exhausted |
| QNT | Binance (USDT) | 4.27M | 5.2 | 0.10M | 49.2 / 135.0 | book exhausted |
| BTC | Kraken | 438M | 0.02 | 15.2M | 1.2 / 1.9 | 3.8 / 5.4 |
| BTC | Coinbase | 940M | 0.002 | 15.7M | 0.9 / 1.4 | 4.5 / 9.1 |
| BTC | Binance (USDT) | 1,523M | 0.002 | ≥10.6M* | 0.0 / 0.0 | 1.3 / 3.1 |

\*The Binance BTC book was truncated at 1,000 levels, which cover less than ±0.5%, so depth at wider bands is
understated.

- [FACT] CoinGecko aggregate 24h volume: XRP $1.37B, QNT $46.9M, BTC $32.9B. These are 10 to 30 times the sum of the
  three venues above. [INFERENCE] Aggregate volume likely includes venues with unverified or wash-traded volume, so it
  is not used for capacity estimates.
- [INFERENCE] **QNT is the illiquid exit.** Visible bid depth within ±1% is about $0.1M to $0.3M per venue. An exit
  of $1M or more could not be absorbed by any single visible book without very large impact, and the half-depth stress
  makes this worse. XRP and BTC exits up to $1M cost under 70 bps of slippage at every venue checked, even at half depth.
- Not stress-tested [UNKNOWN]: withdrawal or deposit suspensions, stablecoin depeg (USDT was 0.99864 USD on Kraken at
  the cutoff, about −14 bps), DEX liquidity-pool removal, taxes, and venue fee tiers. **Trading fees are unknown** and
  are left out of every cost number.

## 6. Direction against no change: comparable completed 30d windows

Method [DERIVED]: on Kraken daily closes from 2025-01-11 to 2026-12-31, take every day t that has both a trailing
30d return and a completed forward 30d return. That gives 660 overlapping windows per ID, or 22 non-overlapping ones.
"Up" means forward 30d return > 0.

| ID | Share up (rolling) | Share up (non-overlap, n=22) | Median fwd 30d | p10 / p90 fwd 30d | After negative trailing 30d: share up (n), median | After positive trailing 30d: share up (n), median |
|---|---|---|---|---|---|---|
| XRP | 34.8% | 31.8% | −5.1% | −23.0% / +17.0% | 38.2% (427), −4.2% | 28.8% (233), −6.5% |
| QNT | 38.0% | 36.4% | −5.0% | −21.9% / +28.2% | 40.9% (406), −4.3% | 33.5% (254), −6.3% |
| BTC | 47.9% | 50.0% | −0.5% | −21.8% / +14.5% | 44.0% (339), −1.3% | 52.0% (321), +0.8% |

[DERIVED] More than 92% of windows moved more than 1% in either direction, so "flat" is rarely the realised outcome.

**Bear / base / bull vs flat, after known costs (illustrative, from the empirical p10/median/p90; not a forecast):**
Known round-trip cost is the measured spread plus $100k slippage at full depth, two sides: roughly XRP ≤ 10 bps,
QNT about 30 to 115 bps, BTC ≤ 3 bps. Fees, funding, taxes and withdrawal costs are **unknown** and not included.

| ID | Bear (p10) | Base (median) | Bull (p90) | Flat (no change) |
|---|---|---|---|---|
| XRP | about −23.1% | about −5.2% | about +16.9% | 0% (minus unknown holding costs) |
| QNT | about −22.2% to −23.1% | about −5.3% to −6.2% | about +27.9% to +27.0% | 0% |
| BTC | about −21.8% | about −0.5% | about +14.5% | 0% |

[INFERENCE, low confidence]
- **BTC:** no measurable edge versus no change. The up share is about 48 to 52% and the median is close to zero.
- **XRP and QNT:** historical 30d windows lean negative, with 35 to 38% up and a median of about −5%. However, the
  2025 to 2026 sample is dominated by one drawdown regime: BTC fell from about $126k ATH (2025-10-06) to about $49k.
  The lean reflects that regime and should not be read as a persistent property.
- **Trend persistence:** the evidence for momentum is weak. For XRP and QNT, windows after a negative trailing 30d had
  a *higher* up share than windows after a positive one. That is mild mean reversion, not continuation. The current
  trailing 30d is negative for all three.
- Overlapping windows are highly autocorrelated, so the effective sample is roughly the 22 non-overlapping windows.
  Differences of a few percentage points are **not statistically meaningful**. No claim of skill or of isolation from
  the BTC factor is made.

## 7. Contrary scenario

After a capitulation-style liquidation event (Dec 4 to 5) and a Fear & Greed reading reported near 6, a post-washout
rebound is plausible. BTC has already recovered +13.6% over 14d from the Dec 17 low area. Historically, XRP and QNT
up-shares were *higher* after negative 30d windows. If BTC continues to recover, XRP's beta of about 0.75 to 0.86 and
its 0.9 correlation imply it would participate. QNT's thinner book could amplify moves in either direction. Under this
scenario the downward base-rate lean in §6 would be wrong for this window.

## 8. Adoption, unlocks, development, security, regulation: partial, mostly unknown

| Topic | Finding | Status |
|---|---|---|
| XRPL development | `fixCleanup3_5_0` amendment (xrpld 3.5.0 released 2026-12-04). Estimated activation about 2026-12-31 20:28 UTC if validator support held; 34 supporting validators as of 2026-12-27 per XRPScan as cited. Ripple and others withdrew votes on 2026-12-01 after verification found code issues. Source: https://financefeeds.com/xrp-ledgers-fixcleanup3_5_0-upgrade-could-go-live-december-31-what-it-changes-for-xrp-holders/ ; conflicting "stalls at 8 validators" headline: https://cryptoticker.io/en/xrp-price-prediction-xrpld-3-5-0-eight-validators/ | [FACT, secondary; conflicting] Activation was **not verified** on-ledger before the cutoff. |
| XRPL ecosystem security | Evernode reported a shutdown around 2026-12-23 after attacks (search summary). Source page not opened. | [UNVERIFIED] |
| XRPL use | Reports say tokenized-asset transfers rose but were dominated by one token: https://247wallst.com/investing/cryptocurrency/2026/12/21/the-xrp-ledger-keeps-getting-upgraded-why-isnt-xrps-price-following/ | [UNVERIFIED]. Possible bot or concentration effect. |
| QNT news | The only dated December item found claims QNT reached about $216 on 2026-12-06 (https://cryptonews.com/news/quant-crypto-soars-18-as-qnt-charges-toward-250/). **This conflicts** with Kraken, Coinbase and CoinGecko, which all show QNT between $111 and $144 throughout December (Kraken close 2026-12-06: 111.84). | [CONFLICT] Treat as unreliable or mis-dated. |
| QNT token design / unlocks | Blockworks token-transparency filing exists (https://blockworks.com/token-transparency/filing/quant). Not read. CoinGecko shows circulating ≈ 99.6% of max supply, which implies little unlock overhang, but the Ethplorer supply conflict is noted in §1. | [UNKNOWN] |
| Active addresses 7d vs prior 7d | Not collected for any ID. | [UNKNOWN] |
| Holder concentration net of custodians | Not collected. | [UNKNOWN] |
| Developer activity | The CoinGecko `developer_data` field returned null for all three. | [UNKNOWN] |
| Regulation | Not researched in this assignment. | [UNKNOWN] |

**Price is not used as evidence of adoption anywhere in this report.**

## 9. Common sources and conflicts

- Common sources: CoinGecko is used for identity, supply and aggregate price, and also for one return check. It is
  not independent of the exchanges. Kraken and Coinbase are treated as the two independent price origins. Binance is a
  third venue, but it quotes in USDT and so carries stablecoin basis risk.
- Conflicts found: QNT circulating supply (CoinGecko vs Ethplorer); BTC crash low and liquidation totals across press
  sources; XRPL amendment validator counts (34 vs "8"); the QNT "$216" article vs venue data; and aggregator volume vs
  venue volume (10 to 30 times larger).

## 10. Open questions for the reviewer

1. Get funding rates, open interest and a primary liquidation dataset to separate derivatives effects from spot.
2. Get on-chain active addresses (7d vs prior 7d) for XRPL and for the QNT ERC-20, plus custodian-adjusted holder concentration.
3. Confirm on-ledger whether `fixCleanup3_5_0` activated before the cutoff.
4. Check backing and liquidity of the QNT Energi-chain representation and of wrapped XRP or BTC variants.
5. Fill in venue fee tiers, withdrawal status, and tax treatment. All are currently unknown costs.
6. Use a longer price history (pre-2025) to test whether the negative 30d base rate is specific to this regime.

## Original data URLs (all public, fetched before the cutoff except where noted)

Listed with byte counts in `raw/manifest.txt`. Main endpoints:
- https://api.kraken.com/0/public/Ticker?pair=XBTUSD,XRPUSD,QNTUSD,USDTZUSD
- https://api.kraken.com/0/public/OHLC?pair={XBTUSD|XRPUSD|QNTUSD}&interval=1440
- https://api.kraken.com/0/public/Depth?pair={pair}&count=500
- https://api.exchange.coinbase.com/products/{BTC-USD|XRP-USD|QNT-USD}/{ticker|stats|candles?granularity=86400|book?level=2}
- https://api.binance.com/api/v3/{ticker/24hr|depth?limit=1000}?symbol={BTCUSDT|XRPUSDT|QNTUSDT}
- https://api.coingecko.com/api/v3/simple/price?ids=ripple,quant-network,bitcoin,tether&vs_currencies=usd&include_24hr_vol=true&include_market_cap=true&include_last_updated_at=true
- https://api.coingecko.com/api/v3/coins/{ripple|quant-network|bitcoin} and `/market_chart?vs_currency=usd&days=365&interval=daily`
- https://api.ethplorer.io/getTokenInfo/0x4a220e6096b25eadb88358cb44068a3248254675 (identity only; fetched just after the cutoff)
