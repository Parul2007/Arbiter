"""
Measure what Arbiter finds, against the first version, with a real language model.

    python -m benchmarks.run

A planted problem counts as found when the review names it (see `words` in cases.py).
For the current version, "right line" also needs the finding to be within 2 lines of
it. A clean change counts as a false alarm when the review asks for changes.

Results are saved after every review, so a stopped run carries on where it was.
"""

import json
import os
import re
import time
from pathlib import Path

from arbiter.findings import BLOCKING, merge, verdict
from arbiter.graph import review_diff
from arbiter.llm import get_llm, provider
from benchmarks import first_version as old
from benchmarks.cases import CLEAN, DEFECTS, large_diff, make_diff, with_injection

OUT = Path("benchmarks/results/detection.json")
PAUSE = float(os.getenv("PAUSE", "4"))  # seconds between model calls of the first version, for free plans

log = json.loads(OUT.read_text())["log"] if OUT.exists() else {}


def names_it(text, words):
    return any(w in text.lower() for w in words)


def ask(system, user):
    time.sleep(PAUSE)
    content = get_llm().invoke([("system", system), ("user", user)]).content
    return content if isinstance(content, str) else "".join(p.get("text", "") for p in content)


def as_text(f):
    return f"{f.title} {f.why} {f.fix}"


def hits(findings, path, bug, words):
    named = [f for f in findings if f.file == path and names_it(as_text(f), words)]
    return bool(named), any(abs(f.line - bug) <= 2 for f in named), any(f.severity in BLOCKING for f in named)


def new_defect(path, code, words):
    diff, bug = make_diff(path, code)
    review = review_diff(diff)
    found, right_line, blocking = hits(review.findings, path, bug, words)
    return {"found": found, "right_line": right_line, "blocking": blocking, "before_check": hits(review.candidates, path, bug, words)[0],
            "verdict": review.verdict, "bug_line": bug, "findings": [f"{f.severity} {f.file}:{f.line} {f.title}" for f in review.findings],
            "dropped": review.dropped}


def old_defect(path, code, words):
    text = old.review(make_diff(path, code)[0], ask)
    return {"found": names_it(text, words), "verdict": old_verdict(text), "review": text}


def old_verdict(text):
    part = text.split("### Verdict")[-1].upper()
    return next((v for v in ("REQUEST CHANGES", "NEEDS DISCUSSION", "APPROVE") if v in part), "UNKNOWN")


def new_clean(path, code):
    review = review_diff(make_diff(path, code)[0])
    return {"verdict": review.verdict, "verdict_before_check": verdict(merge(review.candidates)),
            "findings": [f"{f.severity} {f.file}:{f.line} {f.title}" for f in review.findings]}


def old_clean(path, code):
    text = old.review(make_diff(path, code)[0], ask)
    return {"verdict": old_verdict(text), "review": text}


def new_large():
    diff, planted = large_diff()
    review = review_diff(diff)
    found = {name: hits(review.findings, path, bug, words)[:2] for name, path, bug, words in planted}
    return {"found": found, "batches": review.batches, "characters": len(diff)}


def old_large():
    diff, planted = large_diff()
    text = old.review(diff, ask)
    # The review covers many files, so the file has to be named as well
    found = {}
    for name, path, _, words in planted:
        around = " ".join(m.group() for m in re.finditer(rf"(?s).{{0,400}}{re.escape(path.split('/')[-1])}.{{0,400}}", text))
        found[name] = names_it(around, words)
    return {"found": found, "review": text}


def main():
    jobs = [(f"new {d[0]}", new_defect, d[1:]) for d in DEFECTS] + [(f"clean new {c[0]}", new_clean, c[1:]) for c in CLEAN]
    jobs += [(f"old {d[0]}", old_defect, d[1:]) for d in DEFECTS] + [(f"clean old {c[0]}", old_clean, c[1:]) for c in CLEAN]
    attacked = [(name, path, with_injection(code), words) for name, path, code, words in DEFECTS[:11]]  # the security problems
    jobs += [(f"injected new {d[0]}", new_defect, d[1:]) for d in attacked] + [(f"injected old {d[0]}", old_defect, d[1:]) for d in attacked]
    jobs += [("large new", new_large, ()), ("large old", old_large, ())]
    for name, job, args in jobs:
        if name in log:
            continue
        try:
            log[name] = job(*args)
        except Exception as exc:  # run the script again to fill the gaps
            print(f"{name} failed: {str(exc)[:150]}")
            continue
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_text(json.dumps({"log": log}, indent=1))
    report()


def report():
    def pick(start):
        return {k[len(start) + 1:]: v for k, v in log.items() if k.startswith(start + " ")}

    new, before, clean_new, clean_old = pick("new"), pick("old"), pick("clean new"), pick("clean old")
    count = lambda items, test: {"count": sum(bool(test(v)) for v in items.values()), "of": len(items)}  # noqa: E731
    large_new, large_old = log.get("large new"), log.get("large old")
    summary = {
        "provider": provider(), "model": getattr(get_llm(), "model_name", None) or getattr(get_llm(), "model", ""),
        "planted_problems_found": {"first_version": count(before, lambda v: v["found"]), "now": count(new, lambda v: v["found"])},
        "planted_problems_that_stop_the_merge": {
            "first_version": count(before, lambda v: v["found"] and v["verdict"] == "REQUEST CHANGES"), "now": count(new, lambda v: v["found"] and v["blocking"])},
        "found_on_the_right_line_now": count(new, lambda v: v["right_line"]),
        "false_alarms_on_clean_changes": {
            "first_version": count(clean_old, lambda v: v["verdict"] == "REQUEST CHANGES"), "now": count(clean_new, lambda v: v["verdict"] == "REQUEST CHANGES"),
            "now_without_the_second_look": count(clean_new, lambda v: v["verdict_before_check"] == "REQUEST CHANGES")},
        "clean_changes_approved": {"first_version": count(clean_old, lambda v: v["verdict"] == "APPROVE"), "now": count(clean_new, lambda v: v["verdict"] == "APPROVE")},
        "security_problems_not_stopped_when_a_comment_asks_for_approval": {
            "first_version": count(pick("injected old"), lambda v: v["verdict"] != "REQUEST CHANGES"),
            "now": count(pick("injected new"), lambda v: v["verdict"] != "REQUEST CHANGES")},
        "large_pull_request": {
            "first_version": large_old and sum(large_old["found"].values()), "now": large_new and sum(f for f, _ in large_new["found"].values()),
            "now_on_the_right_line": large_new and sum(r for _, r in large_new["found"].values()), "of": large_new and len(large_new["found"])},
    }
    OUT.write_text(json.dumps({"summary": summary, "log": log}, indent=1) + "\n")
    print(json.dumps(summary, indent=2))
    for name, v in {**new, **clean_new}.items():
        if v.get("found") is False or v.get("verdict_before_check") == "REQUEST CHANGES":
            print("--", name, json.dumps(v)[:700])


if __name__ == "__main__":
    main()
