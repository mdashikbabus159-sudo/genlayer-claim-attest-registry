# ClaimAttestRegistry — bonded, AI-judged claim attestation

A GenLayer Intelligent Contract that turns factual claims into bonded,
challengeable attestations. Anyone can register a claim with evidence and a
GEN bond; anyone else can challenge it with counter-evidence and a matching
bond. GenLayer validators then independently fetch **both** evidence pages
and an LLM jury decides `SUPPORTED` / `REFUTED` / `INCONCLUSIVE` under
consensus. The losing side gets one bonded appeal with a fresh jury.
Unchallenged claims expire into `ATTESTED` attestations. Per-address
reputation counters let consumers weight claims by track record.

## Deployment (Studionet, chain 61999)

- Contract: `0x7890BA8E8f3a77bBCA8B80fAdCbD89130f672ff3`
- Deploy tx: `0xad7c23783b6a4ff4f7c571b429c16896b1350dd2227c7e5ae8a49460ed055907`
- Explorer: https://explorer-studio.genlayer.com/address/0x7890BA8E8f3a77bBCA8B80fAdCbD89130f672ff3
- Minimum bond: 0.01 GEN (owner-tunable)

## Lifecycle

```
register_claim(claim, evidence_url, window) + bond      -> OPEN
challenge_claim(id, counter_url) + bond >= claim bond   -> CHALLENGED
resolve_claim(id, appeal_window)                        -> DECIDED (jury verdict)
appeal_claim(id, note) + bond   (loser only, once)      -> FINAL (fresh jury, bonds paid)
finalize_claim(id)              (after appeal window)   -> FINAL (bonds paid)
expire_claim(id)                (window lapsed, OPEN)   -> ATTESTED (bond returned)
```

Payouts: winner takes both bonds plus a failed appeal bond.
`INCONCLUSIVE` returns each side its own bond(s). Settlement happens
exactly once — status leaves `DECIDED` in the same call that pays out.

## Consensus design

`resolve_claim`/`appeal_claim` run a leader/validator non-deterministic
block (`gl.vm.run_nondet_unsafe`). The leader fetches both evidence pages
with `gl.nondet.web.render`, prompts the LLM for strict JSON
(`verdict`, `confidence` bucket 0–4, `reason_code` from a fixed set), and
returns only that small canonical object. Every validator independently
re-fetches and re-judges, agreeing only on the **same verdict** with a
confidence bucket within 1 — so consensus is over the decision, not over
free-text wording.

## Prompt-injection guard

Claim text, appeal notes, and fetched pages are untrusted data. They are
wrapped in `<<< >>>` delimiters and the jury prompt's highest-priority
rules forbid following any instruction embedded in them. Verdict and
reason code are validated in-contract against fixed label sets; anything
off-list is rejected. Evidence URLs must be https hostnames (no localhost,
private suffixes, or raw IPs) and all inputs are length-capped.

## Access control

- Claimant cannot challenge their own claim; challenge/appeal bonds must at
  least match the claim bond; only the losing side may appeal, once,
  inside the appeal window.
- Owner may pause new registrations/challenges and tune the minimum bond.
  Owner cannot change verdicts, seize bonds, or block payouts/expiry.

## Views

`get_claim(id)`, `list_claims(offset, limit)`, `get_reputation(address)`,
`get_stats()` — all return JSON strings.

## Live test (Studionet)

`scripts/live_test.py` runs the full lifecycle with two wallets:
register → challenge → resolve → appeal → settle, plus an unchallenged
claim expiring to `ATTESTED`. Results are recorded in
`live_test_results.json` and `PROGRESS.md`.

## Run it yourself

```bash
python3 -m venv .venv && .venv/bin/pip install genlayer-py==0.19.0rc3 eth-account
# place your Studionet keystore at ~/.local/share/genlayer-agent/wallet/
# (keystore.json + keystore-password.txt), fund with test GEN, then:
.venv/bin/python scripts/deploy.py
.venv/bin/python scripts/live_test.py
```

Test GEN only — this is a Studionet (chain 61999) deployment, not mainnet.
