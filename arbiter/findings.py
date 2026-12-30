"""What a reviewer reports, and the checks every report goes through."""

import re
from typing import Literal

from pydantic import BaseModel, Field

from arbiter.diff import ChangedFile

SEVERITIES = ("critical", "high", "medium", "low")
BLOCKING = ("critical", "high")


class Finding(BaseModel):
    file: str = Field(description="Path exactly as shown in the diff")
    line: int = Field(description="The number in front of the line with the problem")
    code: str = Field(description="That line's code, copied exactly")
    severity: Literal["critical", "high", "medium", "low"]
    title: str = Field(description="The problem in under 12 words")
    why: str = Field(description="What goes wrong, in one or two sentences")
    fix: str = Field(description="What to do about it, in one sentence")


class Findings(BaseModel):
    """Every problem found, or an empty list."""

    findings: list[Finding]


class Reported(Finding):
    """A finding, plus who found it."""

    by: list[str] = []


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text).lstrip("+")


def locate(finding: Finding, files: dict[str, ChangedFile]) -> Finding | None:
    """
    Match a finding to a real line of the diff, or return None.

    Models sometimes miscount lines or describe code that isn't there. If the
    quoted code is in the file, the line number is corrected. If the code isn't
    there and the line isn't either, the finding is dropped.
    """
    file = files.get(finding.file) or next((f for p, f in files.items() if p.endswith("/" + finding.file)), None)
    if file is None:
        return None
    lines, quote = file.visible, _squash(finding.code.splitlines()[0] if finding.code.strip() else "")
    line = finding.line
    if len(quote) >= 4:
        matches = [n for n, text in lines.items() if quote in _squash(text) or (len(_squash(text)) >= 8 and _squash(text) in quote)]
        if matches:
            line = min(matches, key=lambda n: abs(n - finding.line))
        else:
            return None
    if line not in lines:
        return None
    return finding.model_copy(update={"file": file.path, "line": line, "code": lines[line].strip()})


def _words(finding: Finding) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", finding.title.lower())} - {"with", "from", "that", "this", "when", "missing", "function", "code", "using"}


def merge(findings: list[Reported]) -> list[Reported]:
    """Join reports of the same problem from different reviewers, keeping the highest severity."""
    merged: list[Reported] = []
    for new in sorted(findings, key=lambda f: (f.file, f.line, SEVERITIES.index(f.severity))):
        for old in merged:
            shared = _words(new) & _words(old)
            near = old.file == new.file and abs(old.line - new.line) <= 2
            if near and (len(shared) >= 2 or (shared and old.line == new.line)):
                old.by = sorted(set(old.by) | set(new.by))
                old.severity = min(old.severity, new.severity, key=SEVERITIES.index)
                break
        else:
            merged.append(new.model_copy(deep=True))
    return sorted(merged, key=lambda f: (SEVERITIES.index(f.severity), f.file, f.line))


def verdict(findings: list[Reported]) -> str:
    """Decided by rule, so text inside the diff can't talk a model into approving it."""
    if any(f.severity in BLOCKING for f in findings):
        return "REQUEST CHANGES"
    return "COMMENT" if any(f.severity == "medium" for f in findings) else "APPROVE"
