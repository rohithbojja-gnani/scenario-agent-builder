#!/usr/bin/env python3
"""Rate an existing version 2 scenario_config and list every finding with a fix.

  python3 scripts/review_v2.py CONFIG.json [--languages en-IN,hi-IN] [--tools a,b] [--user-vars a,b] [--json]

Runs check_v2.py first, then reviews the whole flow (reachability, dead ends, loops, hand-off-only steps), prompt size and
latency, variables, wording and compliance basics. Prints a 0-100 score and findings, most important first. Exit code 1 only
when check_v2 reports errors. The score is a guide for comparing before and after a fix, not a pass mark."""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_v2 import validate  # noqa: E402

TRANS_RE = re.compile(r"<transition\b([^>]*)>", re.S)
ATTR_RE = re.compile(r'(\w+)="([^"]*)"')
SAY_RE = re.compile(r"<say>.*?</say>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
END_RE = re.compile(r"\|\s*EOC|end the call|hang up|goodbye", re.I)
# penalty per finding code (checker codes) and cap per code
WEIGHT = {"LINT_EXIT_GATED": (8, 24), "LINT_NO_ESCAPE": (6, 18), "LINT_SAY_ONLY": (5, 15), "LINT_CONTROL_SYNTAX": (5, 15),
          "LINT_EXIT_UNLINKED": (5, 15), "LINT_STOP_WORD": (5, 10), "LINT_NO_FILLER": (2, 10), "LINT_LANGUAGE_MISSING": (3, 9),
          "LINT_SCENARIO_LONG": (3, 12), "LINT_USER_VAR_UNCONFIRMED": (2, 6), "UNREACHABLE_SCENARIO": (6, 18),
          "VARIABLE_NEVER_ASKED": (3, 9), "UPDATE_WITHOUT_DESCRIPTION": (1, 5), "EMPTY_BRANCH": (2, 6),
          "LANGUAGE_NOT_CONFIGURED": (3, 9), "PRIMARY_NOT_FIRST": (1, 3), "FE_NO_VOICE_PAIRS": (2, 6)}
FIX = {
    "LINT_EXIT_GATED": "Keep one mode=\"llm\" exit to that scenario outside the <if>, or ask for the variable first and move only after it is known.",
    "LINT_NO_ESCAPE": "Add a mode=\"llm\" exit for a caller who won't answer (refuses, asks for a call back, hangs on).",
    "LINT_SAY_ONLY": "Add one instruction line (e.g. thank, say goodbye, end the call) so the model runs, or give it a transition.",
    "LINT_CONTROL_SYNTAX": "Delete the [exit:]/@var=/---CONTROL--- text; describe the condition in words and move with <transition>.",
    "LINT_EXIT_UNLINKED": "Add the <transition> to the scenario you name, or remove the mention.",
    "LINT_STOP_WORD": "Rephrase the spoken line so it does not contain 'Note:'.",
    "LINT_NO_FILLER": "Add a 2-6 word <filler> to the transition (no variables, not a question).",
    "LINT_LANGUAGE_MISSING": "Add the missing language line (male + female).",
    "LINT_SCENARIO_LONG": "Move static facts and rules to a global_prompt section, or split the scenario.",
    "LINT_USER_VAR_UNCONFIRMED": "Ask the user to confirm the exact name the campaign/API sends, or remove the variable.",
    "UNREACHABLE_SCENARIO": "Add a transition to it, or delete it.",
    "VARIABLE_NEVER_ASKED": "Add <update var=...> where it is asked, or delete the variable.",
}


def edges_of(cfg):
    """{scenario: [(target, mode, has_filler)]} plus global edges."""
    out = {}
    for name, text in cfg["scenarios"].items():
        items = []
        for m in TRANS_RE.finditer(text):
            a = dict(ATTR_RE.findall(m.group(1)))
            body_end = text.find("</transition>", m.end())
            nxt = text.find("<transition", m.end())
            filler = (not m.group(0).rstrip().endswith("/>")) and 0 <= body_end and (nxt < 0 or body_end < nxt) \
                and "<filler" in text[m.end():body_end]
            if a.get("go_to"):
                items.append((a["go_to"], a.get("mode", ""), bool(filler)))
        out[name] = items
    return out


def review(cfg, langs=None, tools=None, user_vars=None):
    if isinstance(cfg.get("scenario_config"), dict):
        cfg = cfg["scenario_config"]
    rep = validate(cfg, langs, tools, None, None, user_vars)
    finds = []  # (severity 0 blocker 1 important 2 polish, area, where, what, fix)

    def add(sev, area, where, what, fix):
        finds.append((sev, area, where, what, fix))

    for code, path, line, msg in rep.errors:
        add(0, "Blocking", path, f"{code}: {msg}", "Fix this first; the platform rejects the save (see references/validation.md).")
    if rep.errors:
        return rep, finds, {}, 0
    sc, start = cfg["scenarios"], cfg["start"]
    gts = cfg.get("global_transitions") or {}
    edges = edges_of(cfg)
    gt_targets = {g["go_to"] for g in gts.values()}
    adj = {n: {t for t, _m, _f in e} | gt_targets for n, e in edges.items()}
    seen, todo = set(), [start]
    while todo:
        n = todo.pop()
        if n in seen or n not in sc:
            continue
        seen.add(n)
        todo += list(adj[n])
    terminal = {n for n, t in sc.items() if END_RE.search(t)}
    # scenarios that can reach a closing line
    reach = set(terminal)
    for _ in range(len(sc)):
        reach |= {n for n in sc if any(t in reach for t, _m, _f in edges[n])}
    for n in sc:
        if n in seen and n not in reach:
            add(1, "Flow", f"scenarios.{n}", f"'{n}' has no way to reach a closing line: a call that gets here can loop or hang.",
                "Add a transition to a closing scenario, or an instruction to say goodbye and end the call.")
    if not terminal:
        add(0, "Flow", "scenarios", "No scenario ends the call (no line ending in | EOC).", "Add a closing scenario whose last line ends with | EOC.")
    flow_in = defaultdict(int)
    for n, e in edges.items():
        for t, _m, _f in e:
            flow_in[t] += 1
    # hand-off-only steps
    for n, text in sc.items():
        words = TAG_RE.sub(" ", SAY_RE.sub("", text)).split()
        if edges[n] and len(words) < 12 and not SAY_RE.search(text) and n not in terminal:
            add(2, "Latency and cost", f"scenarios.{n}", f"'{n}' only hands off to another step: an extra model turn for no content.",
                "Merge it into the scenario it leads to (or the one that leads to it).")
    # long chains: depth from start without a branch
    # repeated static text across scenarios
    lines = defaultdict(set)
    for n, text in sc.items():
        for ln in TAG_RE.sub("\n", SAY_RE.sub("", text)).split("\n"):
            ln = " ".join(ln.split())
            if len(ln) >= 80:
                lines[ln].add(n)
    for ln, owners in lines.items():
        if len(owners) >= 2:
            add(2, "Latency and cost", "scenarios." + ", ".join(sorted(owners)), f"The same {len(ln)}-character rule is repeated in {len(owners)} scenarios and re-sent uncached each turn.",
                "Move it to a global_prompt section once.")
    # size
    head = sum(len(v) for v in cfg["global_prompt"].values())
    big = max((len(t) for t in sc.values()), default=0)
    if head > 9000:
        add(2, "Latency and cost", "global_prompt", f"Shared rules are {head} characters (~{head // 4} tokens) on every turn.", "Trim to what every scenario needs; move the rest into the scenarios that use it.")
    # compliance basics
    blob = " ".join(cfg["global_prompt"].values()) + " " + " ".join(sc.values())
    if not re.search(r"\bAI\b|artificial|virtual assistant|automated", blob, re.I):
        add(1, "Compliance", "global_prompt", "Nothing says the agent is an AI. Voice agents must disclose this in the opening.", "State the AI disclosure in the greeting and add a global_prompt rule to admit it if asked. [Legal/Compliance review]")
    gtxt = " ".join(f"{k} {g.get('when_llm', '')}" for k, g in gts.items())
    if not re.search(r"dnd|do not call|stop calling|don't call", gtxt + " " + blob, re.I):
        add(1, "Compliance", "global_transitions", "No do-not-call / stop-calling handling found.", "Add a global interrupt for 'stop calling me' that goes to a short closing. [Legal/Compliance review: TRAI/DND]")
    if not re.search(r"human|agent|transfer|TTA|callback|call back", gtxt + " " + blob, re.I):
        add(2, "Compliance", "global_transitions", "No way to reach a human or ask for a call back.", "Add a transfer (TTA tool) or a callback interrupt if the use case allows it.")
    for code, path, line, msg in rep.warnings:
        add(1 if WEIGHT.get(code, (0,))[0] >= 5 else 2, "Flow" if code in ("LINT_EXIT_GATED", "LINT_NO_ESCAPE", "UNREACHABLE_SCENARIO", "LINT_EXIT_UNLINKED") else
            "Latency and cost" if code in ("LINT_SCENARIO_LONG", "LINT_NO_FILLER") else "Variables" if "VAR" in code else "Wording and structure",
            f"{path}{f':{line}' if line else ''}", f"{code}: {msg}", FIX.get(code, "See references/validation.md."))
    # score
    score, per = 100, defaultdict(int)
    for code, *_ in rep.warnings:
        w, cap = WEIGHT.get(code, (1, 3))
        if per[code] + w <= cap:
            per[code] += w
            score -= w
    extra = [f for f in finds if not re.match(r"[A-Z_]+: ", f[3])]  # review-only findings (not checker codes)
    by_area = defaultdict(int)
    for f in extra:
        by_area[f[1]] += {0: 15, 1: 8, 2: 3}[f[0]]
    score -= sum(min(v, 20) for v in by_area.values())
    stats = dict(scenarios=len(sc), reachable=len(seen), closings=len(terminal), global_prompt_chars=head, largest_scenario_chars=big,
                 transitions=sum(len(e) for e in edges.values()), interrupts=len(gts))
    return rep, sorted(finds, key=lambda f: f[0]), stats, max(0, min(100, score))


def band(s):
    return "ready to load" if s >= 90 else "good, fix the listed items" if s >= 75 else "needs work before going live" if s >= 55 else "rework recommended"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--languages", "--langs", dest="langs", default="")
    ap.add_argument("--tools", default=None)
    ap.add_argument("--user-vars", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    langs = [x.strip() for x in a.langs.split(",") if x.strip()]
    tools = None if a.tools is None else [x.strip() for x in a.tools.split(",") if x.strip()]
    uv = None if a.user_vars is None else [x.strip() for x in a.user_vars.split(",") if x.strip()]
    rep, finds, stats, score = review(cfg, langs, tools, uv)
    if a.json:
        print(json.dumps({"score": score, "band": band(score), "stats": stats, "findings": [dict(zip(("severity", "area", "where", "what", "fix"), f)) for f in finds]}, ensure_ascii=False, indent=1))
    else:
        print(f"Score: {score}/100 ({band(score)})" + (f"  | {stats}" if stats else ""))
        names = ("MUST FIX", "SHOULD FIX", "POLISH")
        for sev in (0, 1, 2):
            group = [f for f in finds if f[0] == sev]
            if group:
                print(f"\n{names[sev]} ({len(group)})")
                for _s, area, where, what, fix in group:
                    print(f"- [{area}] {where}\n    {what}\n    Fix: {fix}")
        if not finds:
            print("\nNothing to fix.")
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
