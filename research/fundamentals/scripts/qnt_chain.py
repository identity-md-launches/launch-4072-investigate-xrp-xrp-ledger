#!/usr/bin/env python3
"""Read QNT ERC-20 state and Transfer logs around a fixed UTC cutoff.

Set ETH_RPC to a read-only Ethereum JSON-RPC endpoint. This script makes only
eth_blockNumber, eth_getBlockByNumber, eth_getCode, eth_call and eth_getLogs requests.
"""
import datetime as dt
import gzip
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "raw"
OUT.mkdir(exist_ok=True)
RPC = os.environ["ETH_RPC"]
CONTRACT = "0x4a220e6096b25eadb88358cb44068a3248254675"
TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
CUTOFF = int(dt.datetime.fromisoformat("2026-12-31T21:46:52+00:00").timestamp())


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for attempt in range(4):
        try:
            req = urllib.request.Request(RPC, body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.load(resp)
            if "error" in result:
                raise RuntimeError(result["error"])
            return result["result"]
        except Exception:
            if attempt == 3:
                raise
            time.sleep(0.5 * (attempt + 1))


def block(n):
    return rpc("eth_getBlockByNumber", [hex(n), False])


def block_at_or_before(timestamp, hi):
    lo = max(0, hi - 500000)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if int(block(mid)["timestamp"], 16) <= timestamp:
            lo = mid
        else:
            hi = mid - 1
    return lo


def call(data, at):
    return rpc("eth_call", [{"to": CONTRACT, "data": data}, hex(at)])


def main():
    latest = int(rpc("eth_blockNumber", []), 16)
    blocks = {
        name: block_at_or_before(CUTOFF - days * 86400, latest)
        for name, days in (("cutoff", 0), ("seven_days", 7), ("fourteen_days", 14))
    }
    state = {"cutoff_utc": "2026-12-31T21:46:52Z", "blocks": {}, "contract": CONTRACT}
    for name, n in blocks.items():
        b = block(n)
        state["blocks"][name] = {"number": n, "hash": b["hash"], "timestamp": int(b["timestamp"], 16)}
    n = blocks["cutoff"]
    state["contract_code_bytes"] = (len(rpc("eth_getCode", [CONTRACT, hex(n)])) - 2) // 2
    for name, selector in (("name", "0x06fdde03"), ("symbol", "0x95d89b41"), ("decimals", "0x313ce567"), ("totalSupply", "0x18160ddd")):
        state[name + "_hex"] = call(selector, n)
    for name, address in (("self", CONTRACT), ("zero", "0x" + "0" * 40)):
        state[name + "_balance_hex"] = call("0x70a08231" + address[2:].lower().rjust(64, "0"), n)
    state["crowdsale_call_hex"] = call("0x9c1e03a0", n)  # crowdsale()
    crowdsale = "0x" + state["crowdsale_call_hex"][-40:]
    state["crowdsale_address"] = crowdsale
    state["crowdsale_code_bytes"] = (len(rpc("eth_getCode", [crowdsale, hex(n)])) - 2) // 2
    for name, selector in (("owner", "0x8da5cb5b"), ("inSale", "0x8008d5bc"),
                           ("inPresale", "0x7d2402d6"), ("token", "0xfc0c546a"),
                           ("totalRegularTokensSold", "0x7df042a2"),
                           ("totalPresaleTokensSold", "0x7365e2d7")):
        state["crowdsale_" + name + "_hex"] = rpc("eth_call", [{"to": crowdsale, "data": selector}, hex(n)])
    zero_topic = "0x" + "0" * 64
    mint_logs = []
    for low in range(0, n + 1, 2000000):
        high = min(n, low + 1999999)
        mint_logs.extend(rpc("eth_getLogs", [{"fromBlock": hex(low), "toBlock": hex(high),
                                               "address": CONTRACT, "topics": [TOPIC, zero_topic]}]))
    with gzip.open(OUT / "qnt_mint_logs.json.gz", "wt") as stream:
        json.dump(mint_logs, stream, separators=(",", ":"))
    last_mint_block = max(int(log["blockNumber"], 16) for log in mint_logs)
    last_mint_header = block(last_mint_block)
    state["latest_zero_sender_transfer_block"] = {"number": last_mint_block,
                                                   "hash": last_mint_header["hash"],
                                                   "timestamp": int(last_mint_header["timestamp"], 16)}
    (OUT / "qnt_state.json").write_text(json.dumps(state, indent=2) + "\n")

    logs = []
    start = blocks["fourteen_days"] + 1
    end = blocks["cutoff"]
    while start <= end:
        stop = min(end, start + 999)
        batch = rpc("eth_getLogs", [{"fromBlock": hex(start), "toBlock": hex(stop), "address": CONTRACT, "topics": [TOPIC]}])
        logs.extend(batch)
        start = stop + 1
        if start % 20000 < 1000:
            print(f"through {stop}: {len(logs)} logs", file=sys.stderr, flush=True)
    with gzip.open(OUT / "qnt_transfer_logs.json.gz", "wt") as stream:
        json.dump(logs, stream, separators=(",", ":"))
    results = {}
    windows = (("recent_7d", blocks["seven_days"] + 1, blocks["cutoff"]),
               ("prior_7d", blocks["fourteen_days"] + 1, blocks["seven_days"]))
    for name, low, high in windows:
        chosen = [x for x in logs if low <= int(x["blockNumber"], 16) <= high]
        parties = set()
        sent = set()
        received = set()
        total = 0
        for x in chosen:
            sender, receiver = ("0x" + t[-40:] for t in x["topics"][1:3])
            parties.update((sender, receiver))
            sent.add(sender)
            received.add(receiver)
            total += int(x["data"], 16)
        results[name] = {"from_block": low, "to_block": high, "transfers": len(chosen),
                         "distinct_parties": len(parties), "distinct_senders": len(sent),
                         "distinct_receivers": len(received), "gross_qnt": total / 1e18}
    (OUT / "qnt_activity.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
