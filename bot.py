#!/usr/bin/env python3
"""Northstar Macro — conservative live equities bot for predicted.gg.

Strategy (MPPM gamma=10 punishes drawdown, so cash is the default):
- Universe SPY / NVDA / AAPL only (stock asset class purity).
- Each NYSE session: read own quotes (Stooq), buy small clips only in
  names with positive intraday momentum (last > open); SPY gets one tiny
  clip regardless so the >=10 window-fills gate is never at risk.
- Max ~6% of equity per name, far under the venue 25% size cap.
- Daily stop: flatten everything if equity drops 0.8% from session start.
- Flatten all positions in the last 12 minutes of the session.
- Every order tagged client_order_id mf1.<commit8>.<n> (idempotent retry).
Key comes from CT_API_KEY env only; never committed, never printed.
"""
import json, os, subprocess, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

API = os.environ.get("PREDICTED_API", "https://predicted.gg")
KEY = os.environ.get("CT_API_KEY", "")
SYMBOLS = ["SPY", "NVDA", "AAPL"]
PER_NAME_FRAC = 0.06
DAILY_STOP = -0.008
_counter = [int(os.environ.get("ORDER_START", "1"))]

def commit8():
    c = os.environ.get("COMMIT8", "")
    if len(c) >= 8:
        return c[:8]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short=8", "HEAD"],
            cwd=os.path.dirname(os.path.abspath(__file__)), text=True).strip()
    except Exception:
        return "00000000"

def tag():
    n = _counter[0]; _counter[0] += 1
    return f"mf1.{commit8()}.{n}"

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")

def quote(sym):
    url = f"https://stooq.com/q/l/?s={sym.lower()}.us&f=sd2t2ohlcv&h&e=csv"
    with urllib.request.urlopen(url, timeout=20) as r:
        rows = r.read().decode().strip().splitlines()
    f = rows[1].split(",")
    return {"open": float(f[3]), "last": float(f[6])}

def order(sym, side, qty):
    if not (qty > 0) or qty == float("inf"):  # guards 0/negative/NaN/inf (bad quote or equity)
        print(datetime.now(timezone.utc).isoformat(), "skip order: invalid qty", sym, side, qty, flush=True)
        return 0, {"code": "invalid_qty"}
    body = {"client_order_id": tag(), "symbol": sym, "asset_class": "stock",
            "side": side, "qty": f"{qty:.4f}", "type": "market", "time_in_force": "gtc"}
    st, resp = call("POST", "/v1/orders", body)
    print(datetime.now(timezone.utc).isoformat(), body["client_order_id"], sym, side, qty, st,
          resp.get("order", {}).get("status", resp.get("code", "")), flush=True)
    return st, resp

def positions():
    st, resp = call("GET", "/v1/positions")
    out = {}
    for p in resp.get("positions", resp if isinstance(resp, list) else []):
        q = float(p.get("qty", 0))
        if q:
            out[p["symbol"]] = q
    return out

def flatten():
    for sym, q in positions().items():
        order(sym, "sell" if q > 0 else "buy", abs(q))

def main():
    if not KEY:
        print("CT_API_KEY not set; refusing to run"); return 2
    minutes = int(os.environ.get("SESSION_MINUTES", "390"))
    st, acct = call("GET", "/v1/account")
    equity0 = float(acct.get("equity", acct.get("cash", 100000)))
    print("session start equity", equity0, flush=True)
    bought = False
    deadline = time.time() + minutes * 60
    while time.time() < deadline:
        left = deadline - time.time()
        st, acct = call("GET", "/v1/account")
        equity = float(acct.get("equity", equity0))
        if equity / equity0 - 1 <= DAILY_STOP:
            print("daily stop hit; flatten"); flatten(); break
        if left <= 12 * 60:
            print("flatten before close"); flatten(); break
        if not bought:
            for sym in SYMBOLS:
                try:
                    q = quote(sym)
                except Exception as e:
                    print("quote fail", sym, e); continue
                momentum = q["last"] / q["open"] - 1
                frac = PER_NAME_FRAC if momentum > 0 else (0.01 if sym == "SPY" else 0)
                if frac:
                    qty = equity0 * frac / q["last"]
                    order(sym, "buy", qty)
            bought = True
        time.sleep(300)
    print("session done"); return 0

if __name__ == "__main__":
    sys.exit(main())
