"""Does verify_terms.py notice a wrong file? Damage copies of the files and see.

Each case edits a temporary copy of OEIS-upload/, runs verify_terms.py on it, and requires
exactly the named checks to fail. Without the names, a case could pass because of an
unrelated failure. Most of these edits passed an earlier version of the script.

The comparison with the OEIS is tried the same way, against stand-ins for the live files, so
this never uses the network.

    python standalone/tamper.py

Prints PASS or FAIL for every case and exits 1 if one fails. Standard library only.
"""

from __future__ import annotations

import contextlib
import io
import shutil
import sys
import tempfile
from pathlib import Path

import verify_terms

FILES = verify_terms.DATA

# (what is damaged, [(file, old text, new text)], the checks that must fail).
# An old text of None appends the new one.
DAMAGED = [
    ("nothing", [], []),
    # Black, white and whole board changed together: the sum, the symmetry and the growth
    # all still hold, so only counting the board again can tell.
    ("a(6) of three sequences lowered in step", [
        ("b290719.txt", "6 194751\n", "6 194750\n"),
        ("b290769.txt", "6 194751\n", "6 194750\n"),
        ("b291595.txt", "6 389502\n", "6 389500\n"),
    ], [f"{s}: every term up to n = 6 recounted" for s in ("A290719", "A290769", "A291595")]),
    ("a(6) of both connected dominating sequences lowered in step", [
        ("b289145.txt", "6 176192\n", "6 176191\n"),
        ("b289169.txt", "6 176192\n", "6 176191\n"),
    ], [f"{s}: every term up to n = 6 recounted" for s in ("A289145", "A289169")]),
    ("a(3) of the black and the whole board lowered in step", [
        ("b290719.txt", "3 22\n", "3 21\n"),
        ("b291595.txt", "3 35\n", "3 34\n"),
    ], [f"{s}: every term up to n = 6 recounted" for s in ("A290719", "A291595")]),
    ("a new term of the whole board changed", [
        ("b291595.txt", "11 3399478196199024539\n", "11 3399478196199024538\n"),
    ], ["black + white = whole board, connected subgraphs"]),
    ("a new term of one colour changed on an even board", [
        ("b289145.txt", "10 1073633875253120\n", "10 1073633875253121\n"),
    ], ["black = white at even n, connected dominating sets"]),
    ("a new term of the white squares set to that of the black ones on an odd board", [
        ("b289169.txt", "9 1011850062768\n", "9 2014079802496\n"),
    ], ["black differs from white at odd n, connected dominating sets"]),
    ("a count below zero", [
        ("b289145.txt", "2 3\n", "2 -3\n"),
    ], ["A289145: all values positive",
        "black = white at even n, connected dominating sets",
        "A289145: strictly increasing",
        "A289145: every term up to n = 6 recounted"]),
    ("the last term of three sequences deleted together", [
        ("b290719.txt", "11 2265142469367980614\n", ""),
        ("b290769.txt", "11 1134335726831043925\n", ""),
        ("b291595.txt", "11 3399478196199024539\n", ""),
    ], [f"{s}: holds exactly the claimed terms" for s in ("A290719", "A290769", "A291595")]),
    ("the first term of a sequence deleted", [
        ("b289145.txt", "1 1\n", ""),
    ], ["A289145: holds exactly the claimed terms"]),
    ("a file cut off part-way through its last line", [
        ("b289169.txt", "10 1073633875253120\n", "10 10736"),
    ], ["A289169: every line is 'n value' in plain decimal, ending in a newline",
        "A289169: indices strictly increasing, no repeats",
        "black = white at even n, connected dominating sets",
        "A289169: strictly increasing"]),
    ("the last newline of a file removed", [
        ("b289145.txt", "10 1073633875253120\n", "10 1073633875253120"),
    ], ["A289145: every line is 'n value' in plain decimal, ending in a newline",
        "A289145: indices strictly increasing, no repeats"]),
    ("a line repeated at the end of a file", [
        ("b289145.txt", None, "5 4528\n"),
    ], ["A289145: indices strictly increasing, no repeats"]),
    ("a value written with a digit separator", [
        ("b289145.txt", "9 2014079802496\n", "9 2_014079802496\n"),
    ], ["A289145: every line is 'n value' in plain decimal, ending in a newline",
        "A289145: indices strictly increasing, no repeats"]),
    ("a word in place of a value", [
        ("b289145.txt", "9 2014079802496\n", "9 many\n"),
    ], ["A289145: every line is 'n value' in plain decimal, ending in a newline",
        "A289145: indices strictly increasing, no repeats",
        "A289145: holds exactly the claimed terms",
        "black = white at even n, connected dominating sets",
        "black differs from white at odd n, connected dominating sets",
        "A289145: every term up to n = 6 recounted"]),
    ("a byte order mark at the start of a file", [
        ("b289145.txt", "1 1\n", "\ufeff1 1\n"),
    ], ["A289145: no byte order mark",
        "A289145: every line is 'n value' in plain decimal, ending in a newline",
        "A289145: indices strictly increasing, no repeats"]),
    ("Windows line endings in one line", [
        ("b290719.txt", "3 22\n", "3 22\r\n"),
    ], ["A290719: no carriage returns",
        "A290719: every line is 'n value' in plain decimal, ending in a newline",
        "A290719: indices strictly increasing, no repeats"]),
]

# (what the OEIS serves, {sequence: (old text, new text) or None for no answer}, option,
#  the checks that must fail)
SERVED = [
    ("the same files", {}, "--online", []),
    ("another value for a term of ours",
     {"A289145": ("10 1073633875253120\n", "10 1073633875253121\n")}, "--online",
     ["A289145: the terms this work contributed are published as submitted"]),
    ("a file without one of our terms",
     {"A290719": ("11 2265142469367980614\n", "")}, "--online",
     ["A290719: the terms this work contributed are published as submitted"]),
    ("a file without one of the earlier terms", {"A290769": ("3 13\n", "")}, "--online",
     ["A290769: agrees with every term that predates this work"]),
    ("no answer for one sequence", {"A291595": None}, "--online", []),
    ("no answer for one sequence, when an answer is required", {"A291595": None},
     "--require-online", ["the OEIS could not be reached for A291595"]),
]


def edited(text: str, old: str | None, new: str) -> str:
    if old is None:
        return text + new
    if text.count(old) != 1:
        raise SystemExit(f"FAIL: {old!r} is not in the file once; bring the case up to date")
    return text.replace(old, new)


def failed_checks(folder: Path, option: str | None = None) -> list[str]:
    verify_terms.DATA = folder
    with contextlib.redirect_stdout(io.StringIO()):
        code = verify_terms.main([option] if option else [])
    names = list(verify_terms.failures)
    return names if code == bool(names) else [*names, f"exit code {code}"]


def report(title: str, found: list[str], expected: list[str]) -> bool:
    ok = found == expected
    print(f"[{'PASS' if ok else 'FAIL'}] {title}")
    if not ok:
        print(f"       expected {expected}\n       found    {found}")
    return ok


def main() -> int:
    results = []
    for title, edits, expected in DAMAGED:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / FILES.name
            shutil.copytree(FILES, folder)
            for name, old, new in edits:
                # Bytes, so that Windows adds no line endings of its own to the damage.
                text = (folder / name).read_bytes().decode("utf-8")
                (folder / name).write_bytes(edited(text, old, new).encode("utf-8"))
            results.append(report(f"damaged: {title}", failed_checks(folder), expected))

    for title, changes, option, expected in SERVED:
        def served(seq: str, changes: dict = changes) -> dict[int, int]:
            text = (FILES / f"b{seq[1:]}.txt").read_text(encoding="utf-8")
            if seq in changes:
                if changes[seq] is None:
                    raise OSError("no answer")
                text = edited(text, *changes[seq])
            return verify_terms.parse_bfile(text)

        verify_terms.fetch_published = served
        results.append(report(f"the OEIS serves {title}, {option}",
                              failed_checks(FILES, option), expected))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
