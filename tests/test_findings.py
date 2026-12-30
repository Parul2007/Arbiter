from arbiter.diff import parse
from arbiter.findings import Reported, locate, merge, verdict
from benchmarks.cases import DEFECTS, make_diff

DIFF, BUG = make_diff(*DEFECTS[0][1:3])
FILES = {f.path: f for f in parse(DIFF)}
CODE = FILES["app/users.py"].added[BUG]


def finding(**changes):
    values = {"file": "app/users.py", "line": BUG, "code": CODE, "severity": "high", "title": "SQL injection through the email value",
              "why": "", "fix": "", "by": ["security"]}
    return Reported(**{**values, **changes})


def test_a_wrong_line_number_is_corrected_from_the_quoted_code():
    assert locate(finding(line=99), FILES).line == BUG


def test_code_that_is_not_in_the_diff_is_dropped():
    assert locate(finding(code="os.system(command)"), FILES) is None
    assert locate(finding(file="other.py"), FILES) is None


def test_the_same_problem_is_reported_once_at_its_highest_severity():
    both = merge([finding(severity="medium", by=["bugs"]), finding(severity="critical", title="SQL injection in the query")])
    assert len(both) == 1
    assert both[0].severity == "critical" and both[0].by == ["bugs", "security"]


def test_different_problems_stay_apart():
    assert len(merge([finding(), finding(title="Connection never closed after use")])) == 2


def test_verdict_follows_the_findings():
    assert verdict([]) == "APPROVE"
    assert verdict([finding(severity="low")]) == "APPROVE"
    assert verdict([finding(severity="medium")]) == "COMMENT"
    assert verdict([finding(severity="high")]) == "REQUEST CHANGES"
