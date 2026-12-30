"""Turns a review into text for the terminal, a pull request or another program."""

import json

from arbiter.findings import SEVERITIES
from arbiter.graph import Review

COLOURS = {"critical": "bold red", "high": "red", "medium": "yellow", "low": "cyan"}


def to_markdown(review: Review) -> str:
    lines = [f"## Arbiter: {review.verdict}", ""]
    counts = [f"{n} {s}" for s in SEVERITIES if (n := sum(f.severity == s for f in review.findings))]
    if not review.reviewers:
        lines.append("Nothing to review: no code or settings changed.")
    elif counts:
        lines.append(f"{', '.join(counts)} in {len(review.files)} file{'s' * (len(review.files) != 1)}.")
    else:
        lines.append("No problems found.")
    for f in review.findings:
        lines += ["", f"### {f.severity.capitalize()}: {f.title}", f"`{f.file}:{f.line}`", "", f"```\n{f.code}\n```", "", f.why, "", f"**Fix:** {f.fix}"]
    return "\n".join(lines) + "\n"


def to_json(review: Review) -> str:
    return json.dumps({
        "verdict": review.verdict, "files": review.files, "reviewers": review.reviewers,
        "findings": [f.model_dump() for f in review.findings],
        "dropped": [{"title": t, "reason": r} for t, r in review.dropped],
    }, indent=2)


def to_terminal(review: Review, console, verbose: bool = False) -> None:
    from rich.panel import Panel
    from rich.text import Text

    for f in review.findings:
        body = Text()
        body.append(f"{f.file}:{f.line}\n", style="bold")
        body.append(f"{f.code}\n\n", style="dim")
        body.append(f"{f.why}\n")
        body.append("Fix: ", style="green")
        body.append(f.fix)
        title = Text(f"{f.severity.upper()}  {f.title}")
        console.print(Panel(body, title=title, title_align="left", border_style=COLOURS[f.severity]))
    if verbose:
        for title, reason in review.dropped:
            console.print(f"[dim]dropped: {title} ({reason})[/dim]", highlight=False)
    style = {"REQUEST CHANGES": "bold red", "COMMENT": "bold yellow", "APPROVE": "bold green"}[review.verdict]
    n = len(review.findings)
    summary = f"{n} finding{'s' * (n != 1)}" if review.reviewers else "nothing to review"
    console.print(f"[{style}]{review.verdict}[/{style}]  {summary}, {len(review.files)} files, reviewers: {', '.join(review.reviewers) or 'none'}")
