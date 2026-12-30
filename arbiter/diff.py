"""
Reads a unified diff and prepares it for the reviewers.

Every line gets its real line number, so findings can point at an exact place and
be checked afterwards. A large diff is divided into batches, and all of them are
reviewed: nothing is cut off.
"""

import re
from dataclasses import dataclass, field

BATCH_CHARS = 24_000

HUNK = re.compile(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
SKIP = re.compile(
    r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|uv\.lock|poetry\.lock|Cargo\.lock|go\.sum|composer\.lock)$"
    r"|\.(min\.js|min\.css|map|svg|png|jpe?g|gif|ico|pdf|csv|snap|ipynb)$"
    r"|(^|/)(node_modules|vendor|dist|build)/"
)


@dataclass
class ChangedFile:
    path: str
    lines: list[tuple[str, int | None, str]] = field(default_factory=list)  # kind (+, -, space or @), new line number, text

    @property
    def added(self) -> dict[int, str]:
        return {number: text for kind, number, text in self.lines if kind == "+"}

    @property
    def visible(self) -> dict[int, str]:
        return {number: text for kind, number, text in self.lines if number is not None}


def parse(diff: str) -> list[ChangedFile]:
    """The changed files in a diff. Deleted, binary, generated and lock files are left out."""
    files: list[ChangedFile] = []
    current, number, in_hunk = None, 0, False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            current, in_hunk = None, False
        elif line.startswith("--- ") and not (in_hunk and current):
            current = None
        elif line.startswith("+++ ") and current is None:
            path = line[4:].split("\t")[0].strip().strip('"')
            path = path[2:] if path.startswith("b/") else path
            if path != "/dev/null":
                current = ChangedFile(path)
                files.append(current)
        elif current and (match := HUNK.match(line)):
            number, in_hunk = int(match.group(1)), True
            current.lines.append(("@", None, line))
        elif current and in_hunk:
            if line.startswith("+"):
                current.lines.append(("+", number, line[1:]))
                number += 1
            elif line.startswith("-"):
                # A new file header in a diff without "diff --git" lines
                if line.startswith("--- a/"):
                    current, in_hunk = None, False
                    continue
                current.lines.append(("-", None, line[1:]))
            elif not line.startswith("\\"):
                current.lines.append((" ", number, line[1:]))
                number += 1
    return [f for f in files if f.added or any(k == "-" for k, *_ in f.lines) if not SKIP.search(f.path)]


def _show(kind: str, number: int | None, text: str) -> str:
    if kind == "@":
        return text
    return f"{kind}{number if number is not None else '':>5} | {text}"


def batches(files: list[ChangedFile], limit: int = BATCH_CHARS) -> list[str]:
    """The diff as text with line numbers, in parts of at most about `limit` characters."""
    parts, part = [], ""
    for file in files:
        header = f"\n=== {file.path} ===\n"
        block = header
        for line in file.lines:
            text = _show(*line) + "\n"
            if len(block) + len(text) > limit:
                parts.append(block)
                block = header.replace(" ===\n", " (continued) ===\n")
            block += text
        if len(part) + len(block) > limit and part:
            parts.append(part)
            part = ""
        part += block
    if part:
        parts.append(part)
    return parts
