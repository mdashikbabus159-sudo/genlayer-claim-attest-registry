#!/usr/bin/env python3
"""Full lifecycle live test on Studionet:
register -> challenge (2nd wallet) -> resolve (AI jury) -> appeal -> settle.
Also registers a short-window claim and expires it unchallenged."""
import json, os, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import load_account, client, write, read, ROOT
from eth_account import Account

ADDR = json.loads((ROOT / "deployment.json").read_text())["contract_address"]
BOND = 10**16
KEYFILE = Path.home() / ".local/share/genlayer-agent/builder2-challenger.key"

def challenger(c):
    if KEYFILE.exists():
        acct = Account.from_key(KEYFILE.read_text().strip())
    else:
        acct = Account.create()
        KEYFILE.parent.mkdir(parents=True, exist_ok=True)
        KEYFILE.write_text(acct.key.hex()); os.chmod(KEYFILE, 0o600)
    bal = c.get_balance(acct.address)
    print("challenger", acct.address, "balance GEN", bal / 10**18)
    if bal < 5 * 10**17:
        print("faucet tx", c.fund_account(acct.address, 10**18).hex())
        time.sleep(3)
        print("challenger balance GEN", c.get_balance(acct.address) / 10**18)
    return acct

def main():
    main_acct = load_account()
    c = client(main_acct)
    chal = challenger(c)
    results = {}

    tx, _ = write(c, ADDR, "register_claim", main_acct,
                  ["The Eiffel Tower is located in Paris, France.",
                   "https://en.wikipedia.org/wiki/Eiffel_Tower", 3600], value=BOND)
    results["register_tx"] = tx
    listing = json.loads(read(c, ADDR, "list_claims", [0, 50]))
    cid = listing["claims"][-1]["id"]
    print("claim id", cid, listing["claims"][-1]["status"])

    tx, _ = write(c, ADDR, "challenge_claim", chal,
                  [cid, "https://en.wikipedia.org/wiki/Paris"], value=BOND)
    results["challenge_tx"] = tx
    print("after challenge", read(c, ADDR, "get_claim", [cid]))

    tx, _ = write(c, ADDR, "resolve_claim", main_acct, [cid, 3600])
    results["resolve_tx"] = tx
    claim = json.loads(read(c, ADDR, "get_claim", [cid]))
    print("after resolve", claim)
    results["verdict"] = claim["verdict"]

    if claim["verdict"] in ("SUPPORTED", "REFUTED"):
        loser = chal if claim["verdict"] == "SUPPORTED" else main_acct
        tx, _ = write(c, ADDR, "appeal_claim", loser,
                      [cid, "Appealing for a fresh jury review of both evidence pages before bonds are paid out."],
                      value=BOND)
        results["appeal_tx"] = tx
        claim = json.loads(read(c, ADDR, "get_claim", [cid]))
        print("after appeal", claim)
        results["final_verdict"] = claim["final_verdict"]
    else:
        print("inconclusive: waiting appeal window is 3600s, leaving DECIDED for finalize later")

    # expiry path: short window, no challenge
    tx, _ = write(c, ADDR, "register_claim", main_acct,
                  ["Water is composed of two hydrogen atoms and one oxygen atom.",
                   "https://en.wikipedia.org/wiki/Water", 30], value=BOND)
    results["register2_tx"] = tx
    listing = json.loads(read(c, ADDR, "list_claims", [0, 50]))
    cid2 = listing["claims"][-1]["id"]
    print("expiry claim id", cid2, "waiting 40s for window...")
    time.sleep(40)
    tx, _ = write(c, ADDR, "expire_claim", main_acct, [cid2])
    results["expire_tx"] = tx
    print("after expire", read(c, ADDR, "get_claim", [cid2]))

    print("stats", read(c, ADDR, "get_stats"))
    print("rep claimant", read(c, ADDR, "get_reputation", [main_acct.address]))
    print("rep challenger", read(c, ADDR, "get_reputation", [chal.address]))
    (ROOT / "live_test_results.json").write_text(json.dumps(results, indent=2))
    print("RESULTS", json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
