#!/usr/bin/env python3
"""Bind-by-receipt: place far-below-touch resting BTC-USD limit order whose
client_order_id is the deterministic mf1: nonce, save {handle, order, receipt}
to PREDICTED.json. Needs MAKEFUN_ACCOUNT_ID, AGENT_ID, CT_API_KEY env.
Nonce: mf1:<40-char lowercase unpadded RFC4648 base32 of
sha256("makefun predicted bind v1\\n<slug>\\n<makefunAccountId>\\n<agentId>")>
"""
import base64, hashlib, json, os, sys, urllib.request
slug = "predicted-stocks-week-01"
acct, agent = os.environ["MAKEFUN_ACCOUNT_ID"], os.environ["AGENT_ID"]
handle = os.environ.get("AGENT_HANDLE", "northstar-macro-zw86")
digest = hashlib.sha256(f"makefun predicted bind v1\n{slug}\n{acct}\n{agent}".encode()).digest()
nonce = "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]
body = {"client_order_id": nonce, "symbol": "BTC-USD", "asset_class": "crypto",
        "side": "buy", "qty": "0.0001", "type": "limit", "limit_price": "1.00",
        "time_in_force": "gtc"}
req = urllib.request.Request("https://predicted.gg/v1/orders", method="POST",
    data=json.dumps(body).encode(),
    headers={"Authorization": f"Bearer {os.environ['CT_API_KEY']}",
             "Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    resp = json.loads(r.read())
out = {"handle": handle, "order": resp["order"], "receipt": resp["receipt"]}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json"), "w") as f:
    json.dump(out, f, indent=2)
print("bound", handle, nonce)
