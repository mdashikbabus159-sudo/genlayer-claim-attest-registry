"""Shared helpers: load dedicated agent wallet, Studionet client, fee-aware writes.
Private key is decrypted locally and never printed."""
import json, time
from pathlib import Path
from eth_account import Account
from genlayer_py import create_client
from genlayer_py.chains import studionet

WALLET_DIR = Path.home() / ".local/share/genlayer-agent/wallet"
ROOT = Path(__file__).resolve().parent.parent

def load_account():
    pw = (WALLET_DIR / "keystore-password.txt").read_text().strip()
    ks = json.loads((WALLET_DIR / "keystore.json").read_text())
    return Account.from_key(Account.decrypt(ks, pw))

def client(account=None):
    return create_client(chain=studionet, account=account)

def fees_for(c, address, fn, account, args, value=0):
    for i in range(3):
        try:
            est = c.estimate_transaction_fees_for_write(address=address, function_name=fn, account=account, args=args, value=value)
            break
        except Exception as e:
            print(f"fee estimate try {i+1} failed: {str(e)[:200]}", flush=True); time.sleep(5)
    else:
        est = c.estimate_transaction_fees()
    fees = {"distribution": est["distribution"], "feeValue": est["feeValue"]}
    if est.get("messageAllocations") is not None:
        fees["messageAllocations"] = est["messageAllocations"]
    return fees

def tx_hex(tx):
    h = tx.hex() if isinstance(tx, (bytes, bytearray)) else str(tx)
    return h if h.startswith("0x") else "0x" + h

def wait(c, tx, timeout=900):
    return c.wait_for_transaction_receipt(tx, wait_until="decided", interval=3000, retries=max(10, timeout // 3), full_transaction=True)

def write(c, address, fn, account, args=None, value=0):
    args = args or []
    fees = fees_for(c, address, fn, account, args, value)
    tx = tx_hex(c.write_contract(address=address, function_name=fn, account=account, args=args, value=value, fees=fees))
    print(f"{fn} tx {tx}", flush=True)
    receipt = wait(c, tx)
    print(f"{fn} receipt status={receipt.get('status') if isinstance(receipt, dict) else receipt}", flush=True)
    return tx, receipt

def read(c, address, fn, args=None):
    return c.read_contract(address=address, function_name=fn, args=args or [])
