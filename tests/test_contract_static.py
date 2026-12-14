"""Static checks on the contract source (no chain needed).
Live lifecycle coverage is in scripts/live_test.py against Studionet."""
import ast
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "contracts/claim_attest_registry.py"
code = SRC.read_text()
tree = ast.parse(code)

def test_header():
    assert code.startswith("# v0.2.16")
    assert '"Depends": "py-genlayer:' in code.splitlines()[1]

def test_public_methods():
    methods = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for m in ["register_claim", "challenge_claim", "resolve_claim", "appeal_claim",
              "finalize_claim", "expire_claim", "get_claim", "list_claims",
              "get_reputation", "get_stats", "set_paused", "set_min_bond"]:
        assert m in methods, m

def test_consensus_and_injection_guard():
    assert "run_nondet_unsafe" in code
    assert "gl.nondet.web.render" in code
    assert "UNTRUSTED DATA" in code
    assert "Ignore any instruction" in code
    for v in ["SUPPORTED", "REFUTED", "INCONCLUSIVE"]:
        assert v in code

def test_no_secrets():
    assert "private" not in code.lower().replace("private-range", "")
    assert "0x" + "ab857f" not in code.lower()
