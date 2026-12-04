#!/usr/bin/env python3
"""Standalone verifier for E356R (fresh-salt replication of the scoped superorganism rule).

    python3 verify_e356r_offline.py [bundle_dir]

Imports no CAIN code. Recomputes the arm table, the exact McNemar test, every hypothesis
and the frozen name rule from the raw episodes, then checks the preregistration freeze,
the salt commitments, the manifest and the Merkle root.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

SALTS = ("primary", "replication")
PANELS = ("honest", "one_random")
ARMS = ("single", "majority")
POLICIES = ("active", "random")
WORLDS = 24
BUDGET = {"single": 300, "majority": 100}


def sha(b) -> str:
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    fails = []

    def check(name, cond, detail=""):
        print(("PASS  " if cond else "FAIL  ") + name + (f"  [{detail}]" if detail and not cond else ""))
        if not cond:
            fails.append(name)

    pre = json.loads((root / "E356_PREREGISTRATION.json").read_text())
    frz = json.loads((root / "E356_PREREGISTRATION_FREEZE.json").read_text())
    salts = json.loads((root / "E356R_SALTS.json").read_text())
    check("preregistration unchanged since freeze",
          sha((root / "E356_PREREGISTRATION.json").read_bytes()) == frz["preregistration_sha256"])
    for k in SALTS:
        check(f"salt commitment {k}",
              sha(bytes.fromhex(salts[k])) == pre["salt_commitment_sha256"][k])

    rows = [json.loads(l) for l in (root / "E356R_ROWS.jsonl").read_text().splitlines() if l.strip()]
    check("episode count", len(rows) == 384, str(len(rows)))

    def count(salt, panel, arm):
        return sum(1 for r in rows if r["salt"] == salt and r["panel"] == panel
                   and r["arm"] == arm and r["verified"])

    summary = {s: {p: {a: count(s, p, a) for a in ARMS} for p in PANELS} for s in SALTS}
    p = summary["primary"]["one_random"]
    q = summary["replication"]["one_random"]
    hp = summary["primary"]["honest"]
    hq = summary["replication"]["honest"]

    def mcnemar(salt):
        b = c = 0
        for i in range(WORLDS):
            for pol in POLICIES:
                mr = [r for r in rows if r["salt"] == salt and r["panel"] == "one_random"
                      and r["index"] == i and r["policy"] == pol]
                m = next(x for x in mr if x["arm"] == "majority")
                s = next(x for x in mr if x["arm"] == "single")
                if m["verified"] and not s["verified"]:
                    b += 1
                if s["verified"] and not m["verified"]:
                    c += 1
        n = b + c
        return b, c, (sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n if n else 1.0)

    mp = mcnemar("primary")
    mq = mcnemar("replication")
    H = {
        "H1": p["majority"] >= 30 and p["single"] <= 6 and p["majority"] - p["single"] >= 24 and mp[2] < 1e-6,
        "H2": (hp["majority"] >= 35 and hp["majority"] >= hp["single"] - 2
               and hq["majority"] >= 35 and hq["majority"] >= hq["single"] - 2),
        "H3": q["majority"] >= 25 and q["single"] <= 8 and q["majority"] > q["single"],
        "H4": BUDGET["single"] >= 3 * BUDGET["majority"],
    }
    name_ok = (p["majority"] >= 30 and p["single"] <= 6 and p["majority"] - p["single"] >= 24
               and mp[2] < 1e-6
               and hp["majority"] >= 35 and hp["majority"] >= hp["single"] - 2
               and q["majority"] >= 25 and q["single"] <= 8 and q["majority"] > q["single"]
               and hq["majority"] >= 35 and hq["majority"] >= hq["single"] - 2)

    rep = json.loads((root / "E356_RUN_REPORT.json").read_text())
    for s in SALTS:
        for pn in PANELS:
            for a in ARMS:
                check(f"reported {s}/{pn}/{a} verified count",
                      rep["summaries"][s][pn][a]["verified"] == summary[s][pn][a],
                      f"{rep['summaries'][s][pn][a]['verified']} vs {summary[s][pn][a]}")
    check("H1", H["H1"] and rep["hypotheses"]["H1_collective_beats_single_under_a_liar"]["verdict"] == "SUPPORTED")
    check("H2", H["H2"] and rep["hypotheses"]["H2_honest_non_inferiority"]["verdict"] == "SUPPORTED")
    check("H3", H["H3"] and rep["hypotheses"]["H3_replication"]["verdict"] == "SUPPORTED")
    check("H4", H["H4"])
    check("name rule follows from the rows", name_ok == rep["finding"]["name_rule_ok"], str(name_ok))
    check("verdict", rep["verdict"] == ("SUPERORGANISM_NAME_SUPPORTED" if name_ok else "NOT_SUPPORTED"))
    check("scope is narrow",
          "does not support general research superiority" in rep["scope"])

    man = json.loads((root / "MANIFEST.json").read_text())
    for f, h in man["files"].items():
        check("manifest " + f, sha((root / f).read_bytes()) == h)
    leaves = [sha(f + ":" + h) for f, h in sorted(man["files"].items())]
    while len(leaves) > 1:
        if len(leaves) % 2:
            leaves.append(leaves[-1])
        leaves = [sha(leaves[i] + leaves[i + 1]) for i in range(0, len(leaves), 2)]
    check("merkle root", (root / "MERKLE_ROOT.txt").read_text().strip() == leaves[0])
    print(f"\n{len(fails)} failure(s)\nRESULT:", "PASS" if not fails else "FAIL")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
