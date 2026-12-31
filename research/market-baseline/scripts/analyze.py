"""Compute market-baseline metrics from raw snapshots. Usage: python3 -I analyze.py <raw_dir> <out_json>"""
import json, math, sys, statistics as st, datetime as dt
raw, out = sys.argv[1], sys.argv[2]
L = lambda f: json.load(open(f"{raw}/{f}"))
CUT = open(f"{raw}/fetched_at_utc.txt").read().strip()
cut_ts = dt.datetime.strptime(CUT, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()
DAY = 86400
ids = {"XRP": ("XRPUSD", "XXRPZUSD", "XRP-USD", "XRPUSDT", "ripple"),
       "QNT": ("QNTUSD", "QNTUSD", "QNT-USD", "QNTUSDT", "quant-network"),
       "BTC": ("XBTUSD", "XXBTZUSD", "BTC-USD", "BTCUSDT", "bitcoin")}
iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def kraken_closes(p, k):
    rows = L(f"kraken_ohlc_{p}.json")["result"][k]
    # row = [open_time, o, h, l, c, vwap, volume, count]; keep completed candles only
    return {int(r[0]) + DAY: (float(r[4]), float(r[6]) * float(r[5]), float(r[2]), float(r[3])) for r in rows if int(r[0]) + DAY <= cut_ts}
def coinbase_closes(p):
    rows = L(f"coinbase_candles_{p}.json")  # [time, low, high, open, close, volume]
    return {int(r[0]) + DAY: (float(r[4]), float(r[5]) * float(r[4]), float(r[2]), float(r[1])) for r in rows if int(r[0]) + DAY <= cut_ts}
def gecko(cid):
    d = L(f"coingecko_chart_{cid}.json")["prices"]
    return {int(t / 1000): p for t, p in d if t / 1000 <= cut_ts and int(t/1000) % DAY == 0}

def ret(c, t, n):
    return c[t][0] / c[t - n * DAY][0] - 1 if (t - n * DAY) in c else None
def logrets(c, ts):
    return [math.log(c[t][0] / c[t - DAY][0]) for t in ts if t - DAY in c]

def depth(bids, asks, pct):
    mid = (bids[0][0] + asks[0][0]) / 2
    b = sum(p * q for p, q in bids if p >= mid * (1 - pct))
    a = sum(p * q for p, q in asks if p <= mid * (1 + pct))
    return mid, b, a
def impact_sell(bids, usd, scale=1.0):
    """Average-price slippage (fraction) to sell `usd` notional into bids with size scaled by `scale`."""
    mid0 = bids[0][0]; left = usd; got_q = 0.0
    for p, q in bids:
        take = min(left, p * q * scale); got_q += take / p; left -= take
        if left <= 1e-9: break
    if left > 1e-9: return None
    return 1 - (usd / got_q) / mid0

kt = L("kraken_ticker.json")["result"]
usdt_usd = float(kt["USDTZUSD"]["c"][0])
cg = L("coingecko_simple.json")
res = {"cutoff_utc": CUT, "usdt_usd_kraken": usdt_usd, "usdt_usd_coingecko": cg["tether"]["usd"], "assets": {}}
K = {s: kraken_closes(v[0], v[1]) for s, v in ids.items()}
C = {s: coinbase_closes(v[2]) for s, v in ids.items()}
G = {s: gecko(v[4]) for s, v in ids.items()}
last = max(K["BTC"])  # last completed daily close (00:00 UTC)
res["last_completed_daily_close_utc"] = iso(last)

for s, (kp, kk, cp, bs, cid) in ids.items():
    a = {}
    # spot quotes
    cbt = L(f"coinbase_ticker_{cp}.json"); bnt = L(f"binance_24h_{bs}.json"); cbs = L(f"coinbase_stats_{cp}.json")
    q = {"kraken_usd": {"bid": float(kt[kk]["b"][0]), "ask": float(kt[kk]["a"][0]), "last": float(kt[kk]["c"][0])},
         "coinbase_usd": {"bid": float(cbt["bid"]), "ask": float(cbt["ask"]), "last": float(cbt["price"]), "time": cbt["time"]},
         "binance_usdt": {"bid": float(bnt["bidPrice"]), "ask": float(bnt["askPrice"]), "last": float(bnt["lastPrice"]), "closeTime_utc": iso(bnt["closeTime"] / 1000)},
         "coingecko_usd_aggregate": {"price": cg[cid]["usd"], "last_updated_utc": iso(cg[cid]["last_updated_at"])}}
    q["binance_usdt"]["last_in_usd_via_kraken_usdtusd"] = q["binance_usdt"]["last"] * usdt_usd
    for v in ("kraken_usd", "coinbase_usd", "binance_usdt"):
        x = q[v]; x["spread_bps"] = (x["ask"] - x["bid"]) / ((x["ask"] + x["bid"]) / 2) * 1e4
    q["kraken_vs_coinbase_last_bps"] = (q["kraken_usd"]["last"] / q["coinbase_usd"]["last"] - 1) * 1e4
    a["quotes"] = q
    # 24h volume USD
    a["volume_24h_usd"] = {"kraken": float(kt[kk]["v"][1]) * float(kt[kk]["p"][1]),
                           "coinbase": float(cbs["volume"]) * float(cbs["last"]),
                           "binance_usdt_quote": float(bnt["quoteVolume"]),
                           "coingecko_aggregate": cg[cid]["usd_24h_vol"]}
    # depth
    kd = L(f"kraken_depth_{kp}.json")["result"]; kd = kd[list(kd)[0]]
    books = {"kraken": ([(float(p), float(qq)) for p, qq, _ in kd["bids"]], [(float(p), float(qq)) for p, qq, _ in kd["asks"]]),
             "coinbase": ([(float(p), float(qq)) for p, qq, _ in L(f"coinbase_book_{cp}.json")["bids"]], [(float(p), float(qq)) for p, qq, _ in L(f"coinbase_book_{cp}.json")["asks"]]),
             "binance_usdt": ([(float(p), float(qq)) for p, qq in L(f"binance_depth_{bs}.json")["bids"]], [(float(p), float(qq)) for p, qq in L(f"binance_depth_{bs}.json")["asks"]])}
    a["depth"] = {}
    for v, (b, k_) in books.items():
        d = {}
        for pct in (0.005, 0.01, 0.02):
            mid, bd, ad = depth(b, k_, pct); d[f"bid_usd_within_{pct*100:g}pct"] = bd; d[f"ask_usd_within_{pct*100:g}pct"] = ad
        for usd in (10_000, 100_000, 1_000_000):
            d[f"sell_{usd}_slippage_bps_full"] = (lambda r: None if r is None else r * 1e4)(impact_sell(b, usd))
            d[f"sell_{usd}_slippage_bps_half_depth"] = (lambda r: None if r is None else r * 1e4)(impact_sell(b, usd, 0.5))
        d["levels_fetched"] = [len(b), len(k_)]
        a["depth"][v] = d
    # returns from two independent origins
    a["returns"] = {}
    for name, src in (("kraken", K[s]), ("coinbase", C[s])):
        a["returns"][name] = {"close_at_last_utc": src[last][0] if last in src else None,
                              **{f"r_{n}d": ret(src, last, n) for n in (7, 14, 30, 90, 365)},
                              "r_prior_7d": (src[last - 7*DAY][0] / src[last - 14*DAY][0] - 1) if last - 14*DAY in src else None}
    gk = G[s]; a["returns"]["coingecko"] = {"r_30d": gk[last] / gk[last - 30*DAY] - 1 if last in gk and last - 30*DAY in gk else None}
    # volatility, BTC beta/corr (Kraken)
    for n in (30, 90):
        ts = [last - i * DAY for i in range(n)]
        r = logrets(K[s], ts); rb = logrets(K["BTC"], ts)
        a[f"vol_ann_{n}d"] = st.stdev(r) * math.sqrt(365)
        if s != "BTC":
            cov = st.covariance(r, rb); a[f"beta_btc_{n}d"] = cov / st.variance(rb); a[f"corr_btc_{n}d"] = st.correlation(r, rb)
    if s != "BTC":
        a["btc_relative_r_30d"] = (1 + a["returns"]["kraken"]["r_30d"]) / (1 + res["assets"]["BTC"]["returns"]["kraken"]["r_30d"]) - 1 if "BTC" in res["assets"] else None
    # base rates: completed 30d windows in Kraken history (daily closes)
    ts = sorted(K[s]); fw = []
    for t in ts:
        if t + 30*DAY in K[s] and t - 30*DAY in K[s]:
            fw.append((K[s][t][0] / K[s][t - 30*DAY][0] - 1, K[s][t + 30*DAY][0] / K[s][t][0] - 1))
    fr = [f for _, f in fw]
    br = {"n_rolling_windows": len(fw), "history_start_utc": iso(ts[0]), "history_end_utc": iso(ts[-1]),
          "share_up": sum(f > 0 for f in fr) / len(fr), "median_fwd_30d": st.median(fr),
          "p10_fwd_30d": sorted(fr)[len(fr)//10], "p90_fwd_30d": sorted(fr)[len(fr)*9//10],
          "share_abs_move_gt_1pct": sum(abs(f) > 0.01 for f in fr) / len(fr)}
    dn = [f for p, f in fw if p < 0]; up = [f for p, f in fw if p > 0]
    br["after_negative_trailing_30d"] = {"n": len(dn), "share_up": sum(f > 0 for f in dn) / len(dn) if dn else None, "median": st.median(dn) if dn else None}
    br["after_positive_trailing_30d"] = {"n": len(up), "share_up": sum(f > 0 for f in up) / len(up) if up else None, "median": st.median(up) if up else None}
    nov = fr[::30]; br["non_overlapping"] = {"n": len(nov), "share_up": sum(f > 0 for f in nov) / len(nov)}
    a["base_rate_30d"] = br
    # liquidity shocks: last 30 completed days, Kraken USD volume and daily range
    days = [last - i * DAY for i in range(30)][::-1]
    vols = [K[s][t][1] for t in days]; med = st.median(vols)
    a["kraken_last30d"] = {"median_daily_usd_volume": med,
        "volume_spike_days_gt_2x_median": [iso(t - DAY)[:10] for t in days if K[s][t][1] > 2 * med],
        "max_daily_range_pct": max((K[s][t][2] / K[s][t][3] - 1) * 100 for t in days),
        "max_range_day": iso(max(days, key=lambda t: K[s][t][2] / K[s][t][3]) - DAY)[:10],
        "closes_daily": {iso(t)[:10]: K[s][t][0] for t in days}}
    res["assets"][s] = a
for s in ("XRP", "QNT"):
    res["assets"][s]["btc_relative_r_30d"] = (1 + res["assets"][s]["returns"]["kraken"]["r_30d"]) / (1 + res["assets"]["BTC"]["returns"]["kraken"]["r_30d"]) - 1
json.dump(res, open(out, "w"), indent=1)
