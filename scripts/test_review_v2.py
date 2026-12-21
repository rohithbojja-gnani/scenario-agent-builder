#!/usr/bin/env python3
"""Self-check for review_v2.py: python3 scripts/test_review_v2.py"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from review_v2 import review  # noqa: E402

CFG = json.load(open(os.path.join(HERE, "..", "assets", "example_emi_v2.json"), encoding="utf-8"))
L, T = ["en-IN", "hi-IN"], ["check_payment_status", "send_payment_link"]


def run(mut):
    c = copy.deepcopy(CFG)
    mut(c)
    _rep, finds, _stats, score = review(c, L, T)
    return score, " | ".join(f[3] for f in finds)


fails = []
score, _ = run(lambda c: None)
if score != 100:
    fails.append(f"example should score 100, got {score}")


def check(name, mut, needle, lower=True):
    sc, text = run(mut)
    if needle not in text:
        fails.append(f"{name}: missing finding {needle!r} in {text[:200]}")
    if lower and sc >= 100:
        fails.append(f"{name}: score did not drop")


def no_ai(c):
    for k, v in c["global_prompt"].items():
        c["global_prompt"][k] = v.replace("AI", "assistant").replace("artificial", "x").replace("automated", "x").replace("virtual assistant", "x")
    for n, t in c["scenarios"].items():
        c["scenarios"][n] = t.replace("AI", "assistant")


check("no AI disclosure", no_ai, "AI")
check("hand-off only", lambda c: c["scenarios"].__setitem__("hop", 'Hold on.\n<transition type="inline" go_to="closing" mode="llm"/>'), "only hands off")
check("trap with no close", lambda c: c["scenarios"].__setitem__("loop_a", 'Ask again.\n<transition type="inline" go_to="loop_a2" mode="llm"/>') or c["scenarios"].__setitem__("loop_a2", 'Ask again.\n<transition type="inline" go_to="loop_a" mode="llm"/>') or c["global_transitions"].clear() or c.__setitem__("start", "loop_a"), "no way to reach a closing")
sc, text = run(lambda c: c["scenarios"].__setitem__("xyz", "bad & text"))
if sc != 0 or "XML_MALFORMED" not in text:
    fails.append("a blocking error should give score 0 and list it")
print("\n".join(fails) or "ok: review checks pass")
sys.exit(1 if fails else 0)
