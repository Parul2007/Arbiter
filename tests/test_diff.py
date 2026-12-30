from arbiter.diff import batches, parse
from benchmarks.cases import DEFECTS, large_diff, make_diff

EDIT = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -10,3 +10,4 @@ def f():
     a = 1
-    return a
+    b = 2
+    return a + b
     # end
"""


def test_line_numbers_match_the_new_file():
    file = parse(EDIT)[0]
    assert file.path == "app.py"
    assert file.added == {11: "    b = 2", 12: "    return a + b"}
    assert file.visible[10] == "    a = 1" and file.visible[13] == "    # end"


def test_every_planted_problem_is_on_an_added_line():
    for _, path, code, _ in DEFECTS:
        diff, bug = make_diff(path, code)
        assert bug in parse(diff)[0].added


def test_large_changes_are_split_and_nothing_is_lost():
    files = parse(large_diff()[0])
    parts = batches(files)
    shown = sum(line.startswith("+") for part in parts for line in part.splitlines())
    assert len(parts) > 1
    assert shown == sum(len(f.added) for f in files)


def test_an_empty_diff():
    assert parse("") == [] and batches([]) == []
