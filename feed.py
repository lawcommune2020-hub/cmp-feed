#!/usr/bin/env python3
"""Writes cmp.json: last traded price, day high/low and volume for the data-room companies, from Upstox market quotes.
Run by GitHub Actions on a schedule in market hours (see .github/workflows/cmp.yml). The Upstox token is a repository secret passed in the
environment; this file and keys.json hold no credentials (instrument keys are public identifiers)."""
import json, os, sys, urllib.parse, urllib.request, time
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
keys = json.load(open("keys.json"))
url = "https://api.upstox.com/v2/market-quote/quotes?instrument_key=" + ",".join(urllib.parse.quote(k) for k in keys)
req = urllib.request.Request(url, headers={"Authorization": "Bearer " + os.environ["UPSTOX_ACCESS_TOKEN"], "Accept": "application/json"})
data = None
for i in range(4):
    try:
        j = json.load(urllib.request.urlopen(req, timeout=30))
        if j.get("status") == "success":
            data = j["data"]
            break
        print("Upstox said:", str(j)[:200])
    except Exception as e:
        print("attempt", i + 1, "failed:", type(e).__name__, str(e)[:120])
    time.sleep(10 * (i + 1))
if data is None:
    sys.exit("no quotes")
out = {}
for v in data.values():
    sym = keys.get(v.get("instrument_token"))
    ltt = int(v.get("last_trade_time") or 0)
    if not sym or not ltt or not (v.get("last_price") or 0) > 0:
        continue
    t = datetime.fromtimestamp(ltt / 1000, IST)
    o = v.get("ohlc") or {}
    out[sym] = {"ltp": round(v["last_price"], 2), "date": t.strftime("%Y-%m-%d"), "at": t.strftime("%H:%M"), "high": o.get("high"), "low": o.get("low"), "volume": v.get("volume")}
if not out:
    sys.exit("no usable quotes")
json.dump({"asof": datetime.now(IST).strftime("%Y-%m-%d %H:%M"), "q": out}, open("cmp.json", "w"), separators=(",", ":"))
print(len(out), "quotes")
