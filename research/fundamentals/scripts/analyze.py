#!/usr/bin/env python3
"""Recompute the bounded fundamentals metrics from saved public responses."""
import datetime as dt
import gzip
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"


def read(name):
    with open(RAW / name) as stream:
        return json.load(stream)


def two_weeks(points):
    recent = [v for k, v in points.items() if "2026-12-24" <= k <= "2026-12-30"]
    prior = [v for k, v in points.items() if "2026-12-17" <= k <= "2026-12-23"]
    if len(recent) != 7 or len(prior) != 7:
        raise ValueError(f"Incomplete seven-day windows: {len(recent)}, {len(prior)}")
    return {"recent_daily_mean": sum(recent) / 7, "prior_daily_mean": sum(prior) / 7,
            "recent_7d_total": sum(recent), "prior_7d_total": sum(prior),
            "relative_change_pct": 100 * (sum(recent) / sum(prior) - 1)}


def main():
    out = {"cutoff_utc": "2026-12-31T21:46:52Z", "windows_utc_days": {
        "recent": "2026-12-24/2026-12-30", "prior": "2026-12-17/2026-12-23"}}
    out["XRP"] = {"xrpscan_updated_at_utc": read("xrpscan_active_accounts.json")["updated_at"],
                  "daily_metrics": {}}
    for key in ("active_accounts", "new_accounts", "tx_count", "tx_success", "type-Payment",
                "type-Batch", "exchanges", "fees_xrp"):
        points = {p["date"]: p["value"] for p in read(f"xrpscan_{key}.json")["days"]}
        out["XRP"]["daily_metrics"][key] = two_weeks(points)
    ledger = read("xrpl_cutoff_ledger.json")["result"]["ledger"]
    out["XRP"]["cutoff_ledger"] = {"index": int(ledger["ledger_index"]),
                                    "close_time_utc": ledger["close_time_iso"],
                                    "total_xrp": int(ledger["total_coins"]) / 1e6}
    amendment = "7300E10109D19BF1E87ACE63D3A79CD4ED6B9851C37D93ED94DE9BD41CF56835"
    out["XRP"]["fixCleanup3_5_0_enabled_at_cutoff"] = amendment in read("xrpl_cutoff_amendments.json")["result"]["node"]["Amendments"]

    out["BTC"] = {"daily_metrics": {}}
    for name in ("unique_addresses_new", "n-transactions", "transaction-fees", "hash-rate"):
        points = {dt.datetime.fromtimestamp(p["x"], dt.timezone.utc).date().isoformat(): p["y"]
                  for p in read(f"btc_{name}.json")["values"]}
        out["BTC"]["daily_metrics"][name] = two_weeks(points)
    b = read("btc_reference_block.json")
    height = b["height"]
    # 3.125 BTC per block in the current epoch; this is a scheduled maximum,
    # not a claim that every coinbase output collected its entire subsidy.
    scheduled_max = (50 + 25 + 12.5 + 6.25) * 210000 + (height - 840000 + 1) * 3.125
    out["BTC"]["reference_block_near_cutoff"] = {"height": height, "hash": b["hash"], "timestamp_utc": b["timestamp"],
                                                   "scheduled_max_issued_by_block_btc": scheduled_max}
    btc_supply = read("btc_total-bitcoins.json")["values"]
    out["BTC"]["latest_finished_day_supply_btc"] = btc_supply[-1]

    state = read("qnt_state.json")
    activity = read("qnt_activity.json")
    with gzip.open(RAW / "qnt_mint_logs.json.gz", "rt") as stream:
        mint_logs = json.load(stream)
    assert all(log["address"].lower() == state["contract"] and
               log["topics"][1].lower() == "0x" + "0" * 64 for log in mint_logs)
    assert max(int(log["blockNumber"], 16) for log in mint_logs) == state["latest_zero_sender_transfer_block"]["number"]
    minted_qnt = sum(int(log["data"], 16) for log in mint_logs) / 1e18
    self_qnt = int(state["self_balance_hex"], 16) / 1e18
    out["QNT"] = {"ethereum_cutoff_block": state["blocks"]["cutoff"],
                  "decimals": int(state["decimals_hex"], 16),
                  "contract_total_supply_call_qnt": int(state["totalSupply_hex"], 16) / 1e18,
                  "zero_sender_transfer_event_count": len(mint_logs),
                  "zero_sender_transfer_event_qnt": minted_qnt,
                  "latest_zero_sender_transfer_block": state["latest_zero_sender_transfer_block"],
                  "contract_self_balance_qnt": self_qnt,
                  "event_minted_minus_self_balance_qnt": minted_qnt - self_qnt,
                  "zero_address_balance_qnt": int(state["zero_balance_hex"], 16) / 1e18,
                  "crowdsale_address": state["crowdsale_address"],
                  "crowdsale_code_bytes": state["crowdsale_code_bytes"],
                  "crowdsale_owner": "0x" + state["crowdsale_owner_hex"][-40:],
                  "crowdsale_inSale": bool(int(state["crowdsale_inSale_hex"], 16)),
                  "crowdsale_inPresale": bool(int(state["crowdsale_inPresale_hex"], 16)),
                  "activity": activity,
                  "recent_vs_prior_distinct_parties_pct": 100 * (activity["recent_7d"]["distinct_parties"] /
                                                                  activity["prior_7d"]["distinct_parties"] - 1),
                  "recent_vs_prior_transfers_pct": 100 * (activity["recent_7d"]["transfers"] /
                                                           activity["prior_7d"]["transfers"] - 1),
                  "recent_vs_prior_gross_qnt_pct": 100 * (activity["recent_7d"]["gross_qnt"] /
                                                            activity["prior_7d"]["gross_qnt"] - 1)}
    holders = read("qnt_top20_cutoff_balances.json")["holders"]
    out["QNT"]["sampled_top20_excluding_self_qnt"] = sum(int(h["balance_wei"]) for h in holders[1:]) / 1e18
    out["QNT"]["sampled_top5_excluding_self_qnt"] = sum(int(h["balance_wei"]) for h in holders[1:6]) / 1e18
    historically_disclosed_binance = {"0x5a52e96bacdabb82fd05763e25335261b270efcb",
                                     "0xf977814e90da44bfa03b6295a0616a897441acec"}
    out["QNT"]["sampled_historically_disclosed_binance_qnt"] = sum(
        int(h["balance_wei"]) for h in holders if h["address"].lower() in historically_disclosed_binance) / 1e18
    out["QNT"]["sampled_excluding_self_and_historical_binance_qnt"] = (
        out["QNT"]["sampled_top20_excluding_self_qnt"] -
        out["QNT"]["sampled_historically_disclosed_binance_qnt"])
    with gzip.open(RAW / "qnt_transfer_logs.json.gz", "rt") as stream:
        logs = json.load(stream)
    for win, info in activity.items():
        senders = Counter()
        gross = Counter()
        parties = set()
        transfer_count = 0
        for log in logs:
            if info["from_block"] <= int(log["blockNumber"], 16) <= info["to_block"]:
                assert log["address"].lower() == state["contract"]
                sender = "0x" + log["topics"][1][-40:]
                recipient = "0x" + log["topics"][2][-40:]
                parties.update((sender, recipient))
                transfer_count += 1
                senders[sender] += 1
                gross[sender] += int(log["data"], 16)
        assert transfer_count == info["transfers"]
        assert len(parties) == info["distinct_parties"]
        assert abs(sum(gross.values()) / 1e18 - info["gross_qnt"]) < 1e-6
        out["QNT"]["activity"][win]["largest_sender_transfer_share_pct"] = 100 * senders.most_common(1)[0][1] / info["transfers"]
        out["QNT"]["activity"][win]["largest_sender_gross_qnt_share_pct"] = 100 * gross.most_common(1)[0][1] / sum(gross.values())
    (ROOT / "metrics.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"XRP": out["XRP"]["daily_metrics"]["active_accounts"],
                      "BTC": out["BTC"]["daily_metrics"]["unique_addresses_new"],
                      "QNT": out["QNT"]["recent_vs_prior_distinct_parties_pct"]}, indent=2))


if __name__ == "__main__":
    main()
