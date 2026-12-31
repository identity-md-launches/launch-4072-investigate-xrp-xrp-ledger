#!/usr/bin/env bash
# Fetch raw public market data snapshots into ../raw (run from repo root).
set -u
R=research/market-baseline/raw
date -u +%FT%TZ > $R/fetched_at_utc.txt
g(){ curl -s -m 30 "$2" -o "$R/$1"; echo "$1 $(wc -c <"$R/$1") $2" >> $R/manifest.txt; }
: > $R/manifest.txt
for p in XBTUSD XRPUSD QNTUSD; do
  g kraken_ohlc_$p.json "https://api.kraken.com/0/public/OHLC?pair=$p&interval=1440"
  g kraken_depth_$p.json "https://api.kraken.com/0/public/Depth?pair=$p&count=500"
done
g kraken_ticker.json "https://api.kraken.com/0/public/Ticker?pair=XBTUSD,XRPUSD,QNTUSD,USDTZUSD"
for p in BTC-USD XRP-USD QNT-USD; do
  g coinbase_candles_$p.json "https://api.exchange.coinbase.com/products/$p/candles?granularity=86400"
  g coinbase_book_$p.json "https://api.exchange.coinbase.com/products/$p/book?level=2"
  g coinbase_ticker_$p.json "https://api.exchange.coinbase.com/products/$p/ticker"
  g coinbase_stats_$p.json "https://api.exchange.coinbase.com/products/$p/stats"
done
for s in BTCUSDT XRPUSDT QNTUSDT; do
  g binance_depth_$s.json "https://api.binance.com/api/v3/depth?symbol=$s&limit=1000"
  g binance_24h_$s.json "https://api.binance.com/api/v3/ticker/24hr?symbol=$s"
done
g coingecko_simple.json "https://api.coingecko.com/api/v3/simple/price?ids=ripple,quant-network,bitcoin,tether&vs_currencies=usd&include_24hr_vol=true&include_market_cap=true&include_last_updated_at=true"
for id in ripple quant-network bitcoin; do
  g coingecko_chart_$id.json "https://api.coingecko.com/api/v3/coins/$id/market_chart?vs_currency=usd&days=365&interval=daily"
  g coingecko_coin_$id.json "https://api.coingecko.com/api/v3/coins/$id?localization=false&tickers=false&community_data=false&developer_data=true"
  sleep 3
done
