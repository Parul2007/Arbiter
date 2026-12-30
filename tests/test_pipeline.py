"""The whole pipeline and the command, with a scripted model."""

import json

import pytest

from arbiter import cli, graph
from arbiter.findings import Finding, Findings
from arbiter.graph import Decision, Decisions
from benchmarks.cases import DEFECTS, make_diff

DIFF, BUG = make_diff(*DEFECTS[0][1:3])
REAL = Finding(file="app/users.py", line=BUG, code="cursor.execute(f\"SELECT id, name", severity="critical", title="SQL injection", why="w", fix="f")
INVENTED = REAL.model_copy(update={"code": "eval(password)", "title": "Eval of a password"})


class Model:
    def __init__(self, real=True):
        self.real, self.calls = real, 0

    def with_structured_output(self, schema):
        self.schema = schema
        model = self

        class Call:
            def invoke(self, _):
                model.calls += 1
                if schema is Findings:
                    return Findings(findings=[REAL, INVENTED])
                return Decisions(decisions=[Decision(number=1, real=model.real, reason="checked")])

        return Call()


@pytest.fixture
def model(monkeypatch):
    model = Model()
    monkeypatch.setattr(graph, "get_llm", lambda *a: model)
    return model


def test_reviewers_agree_and_invented_findings_are_dropped(model):
    review = graph.review_diff(DIFF)
    assert review.verdict == "REQUEST CHANGES"
    assert [(f.title, f.line) for f in review.findings] == [("SQL injection", BUG)]
    assert "Eval of a password" in {title for title, _ in review.dropped}
    assert model.calls == len(review.reviewers) + 1


def test_the_second_look_can_remove_a_finding(model):
    model.real = False
    review = graph.review_diff(DIFF)
    assert review.verdict == "APPROVE" and review.candidates


def test_no_model_call_when_only_a_lock_file_changed(model):
    review = graph.review_diff("diff --git a/uv.lock b/uv.lock\n--- a/uv.lock\n+++ b/uv.lock\n@@ -1 +1 @@\n-a\n+b\n")
    assert review.reviewers == [] and model.calls == 0


def test_command_writes_json_and_fails_the_build(model, tmp_path, capsys):
    path = tmp_path / "change.diff"
    path.write_text(DIFF)
    assert cli.main(["--file", str(path), "--format", "json", "--fail-on", "high"]) == 1
    assert json.loads(capsys.readouterr().out)["findings"][0]["line"] == BUG


def test_command_reports_a_missing_file():
    assert cli.main(["--file", "nowhere.diff"]) == 2
