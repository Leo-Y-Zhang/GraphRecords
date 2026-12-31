"""Check the ten square-board terms without this repository's counting programs.

Nothing here imports graphrecords, so a mistake in the counting programs cannot hide itself.
The script reads the five files in OEIS-upload/, checks their format, the identities the
problem forces and their growth, recounts every term up to a 6 by 6 board by trying all
choices of squares, and can compare the files with the live OEIS.

    python standalone/verify_terms.py            # offline, a few seconds
    python standalone/verify_terms.py --online   # also against oeis.org, a minute

Every check prints PASS or FAIL, and the exit code is 1 if one fails. Standard library only.
It does not recompute the ten new terms themselves: that takes the counting programs.
"""

from __future__ import annotations

import argparse
import functools
import re
import sys
import time
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "OEIS-upload"

# sequence -> (colour, what it counts)
SEQS = {
    "A290719": ("black", "connected induced subgraphs"),
    "A290769": ("white", "connected induced subgraphs"),
    "A291595": ("both", "connected induced subgraphs"),
    "A289145": ("black", "connected dominating sets"),
    "A289169": ("white", "connected dominating sets"),
}

# How far the OEIS reached before this work. It separates the terms this work contributed
# from the 41 it was checked against: agreeing with somebody else's values is evidence,
# agreeing with our own ten is not.
REACH_BEFORE_THIS_WORK = {
    "A290719": 9, "A290769": 9, "A291595": 9,
    "A289145": 8, "A289169": 8,
}

# The first and last index each file must hold. Every other check compares only the terms
# that are present, so without this a deleted line would withdraw a claim and still pass.
CLAIMED_INDICES = {
    "A290719": (1, 11), "A290769": (2, 11), "A291595": (1, 11),
    "A289145": (1, 10), "A289169": (2, 10),
}

# The largest board recounted by trying every choice: 18 squares a colour, so 2**18 choices
# and about a second. Side 7 would be 2**25.
RECOUNT_MAX_N = 6

# One line of a b-file. int() alone would also accept "+5", "1_000" and spaces around it.
BFILE_LINE = re.compile(r"(0|-?[1-9][0-9]*) (0|-?[1-9][0-9]*)")

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def colour_squares(n: int, parity: int) -> list[tuple[int, int]]:
    """The squares of one colour. (0, 0) is black, parity 0."""
    return [(r, c) for r in range(n) for c in range(n) if (r + c) % 2 == parity]


def bishop_adjacency(squares: list[tuple[int, int]]) -> list[int]:
    """adj[i] has a bit for every other square on one of square i's two diagonals."""
    adj = [0] * len(squares)
    for i, (ri, ci) in enumerate(squares):
        for j, (rj, cj) in enumerate(squares):
            if i != j and (ri + ci == rj + cj or ri - ci == rj - cj):
                adj[i] |= 1 << j
    return adj


def count_connected_subsets(adj: list[int]) -> tuple[int, int]:
    """(connected choices, those that also dominate), by trying every non-empty choice.

    No shortcut, so there is none that could be wrong in the same way as the fast programs.
    """
    k = len(adj)
    everything = (1 << k) - 1
    closed = [adj[v] | (1 << v) for v in range(k)]
    connected = dominating = 0
    for mask in range(1, 1 << k):
        seen = frontier = mask & -mask
        while frontier:
            reached = 0
            while frontier:
                v = (frontier & -frontier).bit_length() - 1
                frontier &= frontier - 1
                reached |= adj[v] & mask
            frontier = reached & ~seen
            seen |= frontier
        if seen == mask:
            connected += 1
            covered, rest = 0, mask
            while rest:
                covered |= closed[(rest & -rest).bit_length() - 1]
                rest &= rest - 1
            dominating += covered == everything
    return connected, dominating


@functools.cache
def recount() -> dict[str, dict[int, tuple[int, int]]]:
    """colour -> n -> (connected, dominating), counted on the board itself."""
    return {colour: {n: count_connected_subsets(bishop_adjacency(colour_squares(n, parity)))
                     for n in range(1, RECOUNT_MAX_N + 1)}
            for colour, parity in (("black", 0), ("white", 1))}


def parse_bfile(text: str) -> dict[int, int]:
    """index -> value, from the lines of two fields. ValueError if one is not a number."""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and not line.startswith("#"):
            out[int(parts[0])] = int(parts[1])
    return out


def read_file(seq: str) -> dict[int, int]:
    """The terms of one file in OEIS-upload/. The format check says what is wrong with a bad one."""
    try:
        return parse_bfile((DATA / f"b{seq[1:]}.txt").read_text(encoding="utf-8-sig"))
    except ValueError:
        return {}


def fetch_published(seq: str) -> dict[int, int]:
    time.sleep(10)      # the pause that oeis.org/robots.txt asks for
    # oeis.org answers the default urllib user agent with HTTP 403.
    request = urllib.request.Request(
        f"https://oeis.org/{seq}/b{seq[1:]}.txt",
        headers={"User-Agent": "GraphRecords term check (weekly, five requests)"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        return parse_bfile(reply.read().decode("utf-8", "replace"))


def check_format(files: dict[str, dict[int, int]]) -> None:
    print("\n1. FILE FORMAT  (the OEIS wants 'n value' lines, LF only, no byte order mark)\n")
    for s in SEQS:
        raw = (DATA / f"b{s[1:]}.txt").read_bytes()
        check(f"{s}: no carriage returns", b"\r" not in raw)
        check(f"{s}: no byte order mark", not raw.startswith(b"\xef\xbb\xbf"))
        lines = [line for line in raw.decode("utf-8").split("\n")[:-1]
                 if not line.startswith("#")] if raw.endswith(b"\n") else []
        well_formed = bool(lines) and all(BFILE_LINE.fullmatch(line) for line in lines)
        check(f"{s}: every line is 'n value' in plain decimal, ending in a newline", well_formed)
        order = [int(line.split()[0]) for line in lines] if well_formed else []
        check(f"{s}: indices strictly increasing, no repeats",
              well_formed and order == sorted(set(order)))
        first, last = CLAIMED_INDICES[s]
        ns = sorted(files[s])
        check(f"{s}: holds exactly the claimed terms", ns == list(range(first, last + 1)),
              f"n = {ns[0]}..{ns[-1]}, claimed {first}..{last}" if ns else "no terms")
        check(f"{s}: all values positive", all(v > 0 for v in files[s].values()))


def check_identities(files: dict[str, dict[int, int]]) -> None:
    print("\n2. IDENTITIES  (these follow from the problem, not from any program)\n")
    black, white, whole = (files[s] for s in ("A290719", "A290769", "A291595"))
    shared = sorted(set(black) & set(white) & set(whole))
    check("black + white = whole board, connected subgraphs",
          bool(shared) and all(black[n] + white[n] == whole[n] for n in shared),
          f"checked n = {shared}")
    for a, b, label in (("A290719", "A290769", "connected subgraphs"),
                        ("A289145", "A289169", "connected dominating sets")):
        both = sorted(set(files[a]) & set(files[b]))
        evens = [n for n in both if n % 2 == 0]
        odds = [n for n in both if n % 2 == 1]
        # A reflection of an even board carries black onto white. An odd board has no such
        # reflection, so equal counts there would mean that both files hold one colour.
        check(f"black = white at even n, {label}",
              bool(evens) and all(files[a][n] == files[b][n] for n in evens),
              f"checked n = {evens}")
        check(f"black differs from white at odd n, {label}",
              bool(odds) and all(files[a][n] != files[b][n] for n in odds),
              f"checked n = {odds}")


def check_growth(files: dict[str, dict[int, int]]) -> None:
    print("\n3. GROWTH  (a count that shrinks on a larger board is wrong)\n")
    for s in SEQS:
        values = [files[s][n] for n in sorted(files[s])]
        check(f"{s}: strictly increasing", values == sorted(set(values)))


def check_recount(files: dict[str, dict[int, int]]) -> None:
    print(f"\n4. RECOUNT  (every choice of squares tried, up to {RECOUNT_MAX_N} by "
          f"{RECOUNT_MAX_N})\n")
    for s, (colour, what) in SEQS.items():
        which = 1 if what == "connected dominating sets" else 0
        colours = ("black", "white") if colour == "both" else (colour,)
        counted = {n: sum(recount()[c][n][which] for c in colours)
                   for n in range(1, RECOUNT_MAX_N + 1) if n in files[s]}
        wrong = [f"a({n}) is {v}, the file says {files[s][n]}"
                 for n, v in counted.items() if v != files[s][n]]
        check(f"{s}: every term up to n = {RECOUNT_MAX_N} recounted", bool(counted) and not wrong,
              "; ".join(wrong) or f"n = {list(counted)}")


def check_published(files: dict[str, dict[int, int]]) -> list[str]:
    """Compare with the live b-files. Returns the sequences that could not be reached."""
    print("\n5. THE PUBLISHED RECORD  (fetched from oeis.org)\n")
    skipped = []
    for s in SEQS:
        try:
            live = fetch_published(s)
        except (OSError, ValueError) as error:
            # Only what an outage can raise. A bare "except Exception" here once let a
            # NameError print ALL CHECKS PASSED while checking nothing.
            print(f"  [SKIP] {s}: could not reach the OEIS ({error})")
            skipped.append(s)
            continue
        earlier = [n for n in files[s] if n <= REACH_BEFORE_THIS_WORK[s]]
        ours = [n for n in files[s] if n > REACH_BEFORE_THIS_WORK[s]]
        # A term missing from the live file has not agreed with anything, so it counts
        # against the check instead of being passed over.
        agree = [n for n in earlier if live.get(n) == files[s][n]]
        check(f"{s}: agrees with every term that predates this work",
              bool(earlier) and agree == earlier, f"{len(agree)} of {len(earlier)}")
        check(f"{s}: the terms this work contributed are published as submitted",
              bool(ours) and all(live.get(n) == files[s][n] for n in ours), f"n = {ours}")
        # Told, not checked: somebody else going further is not a fault here.
        print(f"         the live file reaches n = {max(live, default='-')}")
    return skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--online", action="store_true",
                        help="compare the files with the live OEIS as well")
    parser.add_argument("--require-online", action="store_true",
                        help="the same, and fail if the OEIS cannot be reached")
    args = parser.parse_args(argv)

    failures.clear()
    files = {s: read_file(s) for s in SEQS}
    check_format(files)
    check_identities(files)
    check_growth(files)
    check_recount(files)
    skipped = []
    if args.online or args.require_online:
        skipped = check_published(files)
        if skipped and args.require_online:
            failures.append(f"the OEIS could not be reached for {', '.join(skipped)}")
    else:
        print("\n5. THE PUBLISHED RECORD  not compared; use --online")

    print()
    if failures:
        print(f"FAILED: {len(failures)} check(s): {'; '.join(failures)}")
        return 1
    # The last line carries the caveat, for whoever reads a log from the bottom.
    print("ALL CHECKS PASSED" + (f", but {len(skipped)} sequence(s) were not compared with the "
                                 "OEIS" if skipped else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
