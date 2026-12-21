#!/usr/bin/env python3
"""Analytical verification script for Paper 1 (ULTIMATICS): KLM sensitivity & FSM/RBAC matrix."""

import csv
import json
import math
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

OP = {"P": 1.10, "BB": 0.20, "K": 0.28, "M": 1.35}
R_FILTER_DEFAULT = 0.50
R_L2_DEFAULT = 1.00
R_EXPAND_DEFAULT = 0.50

def t1_filtered(r_filter: float = R_FILTER_DEFAULT) -> float:
    return 2 * OP["M"] + 4 * (OP["P"] + OP["BB"]) + r_filter

def t1_flat(n: int, rows_per_screen: int = 10) -> float:
    screens = math.ceil((n / 2.0) / rows_per_screen)
    return OP["M"] + screens * (OP["M"] + 3 * OP["K"])

def t2_tiered(r_l2: float = R_L2_DEFAULT) -> float:
    return 2 * OP["M"] + (OP["P"] + OP["BB"]) + r_l2

def t2_flat(r_expand: float = R_EXPAND_DEFAULT) -> float:
    return 2 * OP["M"] + (OP["P"] + OP["BB"]) + r_expand + 3 * OP["K"]

def break_even_n(r_filter: float = R_FILTER_DEFAULT, rows_per_screen: int = 10, max_n: int = 500) -> int:
    tf = t1_filtered(r_filter)
    for n in range(1, max_n + 1):
        if t1_flat(n, rows_per_screen) > tf:
            return n
    return -1

STATES = ["Open", "Dispatched to PIC", "In Progress", "Closed"]
STATE_INDEX = {s: i for i, s in enumerate(STATES)}
ROLES = ["TKB", "PIC", "Subholding", "Unauthorized"]
ROLE_PRIORITY = ["TKB", "PIC", "Subholding", "Unauthorized"]

LEGAL_TRANSITIONS = {
    ("Open", "Dispatched to PIC"): {"TKB"},
    ("Dispatched to PIC", "In Progress"): {"PIC", "Subholding"},
    ("In Progress", "Closed"): {"TKB", "PIC", "Subholding"},
}

def resolve_effective_role(assigned_roles: set[str]) -> str:
    for role in ROLE_PRIORITY:
        if role in assigned_roles:
            return role
    return "Unauthorized"

def evaluate_transition(src: str, dst: str, role: str) -> tuple[str, bool, str]:
    if src == dst:
        return ("Self-loop", False, "No-op state transition rejected")
    if (src, dst) in LEGAL_TRANSITIONS:
        if role in LEGAL_TRANSITIONS[(src, dst)]:
            return ("Legal, authorized role", True, "Accepted")
        return ("Legal, unauthorized role", False, f"Role {role} not permitted for {src} -> {dst}")
    if STATE_INDEX[dst] > STATE_INDEX[src] + 1:
        return ("Forward, skipping state(s)", False, "State skipping prohibited")
    return ("Backward transition", False, "Backward reversal prohibited")

def main() -> None:
    klm_curve = []
    for n in range(1, 201):
        klm_curve.append({
            "N": n,
            "T1_tiered_0.5s": round(t1_filtered(0.50), 2),
            "T1_tiered_1.5s": round(t1_filtered(1.50), 2),
            "T1_tiered_8.0s": round(t1_filtered(8.00), 2),
            "T1_flat_r10": round(t1_flat(n, 10), 2),
            "T1_flat_r5": round(t1_flat(n, 5), 2),
            "T1_flat_r15": round(t1_flat(n, 15), 2),
        })
    key_ns = [20, 60, 61, 100, 150, 200]
    klm_table = []
    for n in key_ns:
        tf = round(t1_filtered(0.50), 2)
        fl = round(t1_flat(n, 10), 2)
        diff = round(fl - tf, 2)
        klm_table.append({"task": f"T1, N = {n}", "tiered_s": tf, "flat_s": fl, "delta_s": diff})
    t2_t = round(t2_tiered(1.00), 2)
    t2_f = round(t2_flat(0.50), 2)
    klm_table.append({"task": "T2 (any N)", "tiered_s": t2_t, "flat_s": t2_f, "delta_s": round(t2_f - t2_t, 2)})

    t1_sensitivity = [
        {"R_filter_s": rf, "T1_tiered_s": round(t1_filtered(rf), 2),
         "breakeven_N_r5": break_even_n(rf, 5), "breakeven_N_r10": break_even_n(rf, 10), "breakeven_N_r15": break_even_n(rf, 15)}
        for rf in [0.25, 0.50, 1.00, 1.50, 2.00, 3.00, 8.00]
    ]
    t2_sensitivity = [
        {"R_L2_s": rl2, "T2_tiered_s": round(t2_tiered(rl2), 2), "T2_flat_s": t2_f, "delta_s": round(t2_tiered(rl2) - t2_f, 2)}
        for rl2 in [0.50, 1.00, 1.50, 2.00, 3.00]
    ]

    distinct_cases, self_loop_cases, category_counts = [], [], {}
    for src in STATES:
        for dst in STATES:
            for role in ROLES:
                cat, acc, reason = evaluate_transition(src, dst, role)
                rec = {"from_state": src, "to_state": dst, "role": role, "category": cat, "outcome": "Accepted" if acc else "Rejected", "reason": reason}
                if src == dst:
                    self_loop_cases.append(rec)
                else:
                    distinct_cases.append(rec)
                    category_counts[cat] = category_counts.get(cat, 0) + 1

    assert len(distinct_cases) == 48
    assert len([c for c in distinct_cases if c["outcome"] == "Accepted"]) == 6
    assert len([c for c in distinct_cases if c["outcome"] == "Rejected"]) == 42
    assert all(c["outcome"] == "Rejected" for c in self_loop_cases)

    role_priority_tests = [
        {"case_id": "RP-1", "assigned_roles": ["TKB"], "expected": "TKB"},
        {"case_id": "RP-2", "assigned_roles": ["TKB", "PIC"], "expected": "TKB"},
        {"case_id": "RP-3", "assigned_roles": ["PIC"], "expected": "PIC"},
        {"case_id": "RP-4", "assigned_roles": ["PIC", "Subholding"], "expected": "PIC"},
        {"case_id": "RP-5", "assigned_roles": ["Subholding"], "expected": "Subholding"},
        {"case_id": "RP-6", "assigned_roles": [], "expected": "Unauthorized"},
    ]
    for t in role_priority_tests:
        t["actual"] = resolve_effective_role(set(t["assigned_roles"]))
        t["passed"] = t["actual"] == t["expected"]
        assert t["passed"]

    with (OUT_DIR / "klm_curve.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(klm_curve[0].keys()))
        w.writeheader()
        w.writerows(klm_curve)
    with (OUT_DIR / "fsm_transition_matrix.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(distinct_cases[0].keys()))
        w.writeheader()
        w.writerows(distinct_cases)
    with (OUT_DIR / "verification_results.json").open("w", encoding="utf-8") as f:
        json.dump({"klm_table": klm_table, "t1_sensitivity": t1_sensitivity, "t2_sensitivity": t2_sensitivity, "category_counts": category_counts, "role_priority_tests": role_priority_tests}, f, indent=2)
    print("Verification passed: 48 distinct-pair cases (6 accepted, 42 rejected), 16 self-loops rejected, 6/6 role-priority tests passed.")

if __name__ == "__main__":
    main()
