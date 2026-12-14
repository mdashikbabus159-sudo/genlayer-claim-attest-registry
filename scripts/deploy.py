#!/usr/bin/env python3
"""Deploy ClaimAttestRegistry to Studionet (chain 61999), min bond 0.01 GEN."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import load_account, client, tx_hex, wait, read, ROOT

def main():
    account = load_account()
    c = client(account)
    print("deployer", account.address, "balance GEN", c.get_balance(account.address) / 10**18)
    code = (ROOT / "contracts/claim_attest_registry.py").read_text()
    # schema preflight
    try:
        schema = c.get_contract_schema_for_code(code)
        print("schema methods:", sorted(schema.get("methods", {}).keys()) if isinstance(schema, dict) else schema)
    except Exception as e:
        print("schema check failed:", str(e)[:500])
    min_bond = 10**16  # 0.01 GEN
    est = c.estimate_transaction_fees()
    fees = {"distribution": est["distribution"], "feeValue": est["feeValue"]}
    if est.get("messageAllocations") is not None:
        fees["messageAllocations"] = est["messageAllocations"]
    print("feeValue wei", est["feeValue"])
    tx = tx_hex(c.deploy_contract(code=code, account=account, args=[min_bond], fees=fees))
    print("deploy tx", tx, flush=True)
    receipt = wait(c, tx)
    print("receipt", json.dumps(receipt, default=str)[:2000])
    addr = None
    if isinstance(receipt, dict):
        addr = receipt.get("contract_address") or receipt.get("contractAddress") or receipt.get("to")
        data = receipt.get("data") or {}
        if not addr and isinstance(data, dict):
            addr = data.get("contract_address")
    if not addr:
        # fall back: transaction lookup
        t = c.get_transaction(tx)
        print("tx lookup", json.dumps(t, default=str)[:2000])
        if isinstance(t, dict):
            addr = t.get("contract_address") or t.get("to_address") or t.get("recipient")
    print("CONTRACT_ADDRESS", addr)
    if addr:
        print("stats", read(c, addr, "get_stats"))
        (ROOT / "deployment.json").write_text(json.dumps(
            {"contract_address": addr, "deploy_tx": tx, "chain_id": 61999,
             "deployer": account.address, "min_bond_wei": str(min_bond)}, indent=2))
    return 0 if addr else 1

if __name__ == "__main__":
    raise SystemExit(main())
