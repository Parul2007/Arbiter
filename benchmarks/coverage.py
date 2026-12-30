"""
How much of a change is actually reviewed? No AI is involved.

    python -m benchmarks.coverage big.diff
    python -m benchmarks.coverage            # uses the large example
"""

import json
import sys
from pathlib import Path

from arbiter.diff import batches, parse
from benchmarks import first_version as old
from benchmarks.cases import large_diff


def measure(diff: str) -> dict:
    files = parse(diff)
    added = sum(len(f.added) for f in files)
    shown = sum(line.startswith("+") for part in batches(files) for line in part.splitlines())
    keep = {f.path for f in files}
    kept = 0
    for block in old.shorten(diff).split("diff --git ")[1:]:
        if block.split(" b/", 1)[1].split("\n", 1)[0] in keep:
            kept += sum(x.startswith("+") and not x.startswith("+++") for x in block.splitlines())
    return {"characters": len(diff), "files": len(files), "new_lines": added, "reviewed_first_version": kept, "reviewed_now": shown,
            "percent_first_version": round(100 * kept / added), "percent_now": round(100 * shown / added), "batches": len(batches(files))}


if __name__ == "__main__":
    diff = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else large_diff()[0]
    print(json.dumps(measure(diff), indent=2))
