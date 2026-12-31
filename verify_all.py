"""Re-check every claim in this repository from cold.

Exits 0 only if every verification level passes. Believe this over any prose,
here or anywhere else.

  L0  the reduction theorem, checked exhaustively, then again independently
  L1  fast counter against exhaustive enumeration
  L2  fast counter against every published OEIS term, indexed by true n
  L3  two independent fast algorithms against each other
  L4  structural identities that hold for the problem, not just for our code
  L5  the terms this repo claims as new, re-derived and measured against the probe
  L6  every term of all seven sequences, all fourteen new ones included, counted again
      by a third method that imports nothing from the rest of the package
"""
import json
import pathlib
import subprocess
import sys

from graphrecords.boards import (
    adjacency_masks,
    honeycomb_adjacent,
    honeycomb_cells,
)
from graphrecords.brute import (
    brute_connected_bishop,
    brute_dominating_bishop,
    brute_total_dominating_bishop,
    connected_dominating_count,
    connected_induced_count,
)
from graphrecords.cds_peeling import peeling_connected_dominating
from graphrecords.component_sizes import SEQUENCES, connected_sets
from graphrecords.connected import frontier_connected, peeling_connected
from graphrecords.connected_domination import connected_dominating_sets
from graphrecords.domination import dominating_sets, total_dominating_sets
from graphrecords.independent_check import (
    check_bishop_certificate,
    check_honeycomb_certificate,
    moved_certificate,
    swapped_certificate,
)
from graphrecords.reduction import HONEYCOMB, class_grid, rook_coords, verify_isomorphism
from graphrecords.targets import bfile_terms_by_n, terms_by_n

# total domination is far more expensive than plain domination and cannot reach
# its own published ceiling; the gate checks it only as far as it stays cheap
TOTAL_LIMIT = 9

# How far the honeycomb sweeps are re-run from cold. n=10 is the reach of this
# work, and re-deriving it here costs about 90 s of the gate's runtime -- paid
# deliberately, because a claimed term that nothing re-derives is a number in a
# file rather than a result.
HONEYCOMB_LIMIT = 10

# A290941 counts dominating sets of the honeycomb bishop graph and its b-file,
# published in 2017, reaches n=50. Agreeing with that far past where brute force
# stops (n=6) is the strongest evidence available that the staircase really is
# this graph, so it is worth more than any DATA line. It is independent of this
# work -- another method, years earlier, no shared code -- but NOT by another
# author: every sequence used here, target and anchor, is Eric W. Weisstein's.
# It is NOT a contribution target, and neither is A304553: both are already at
# n=50, which is exactly the misreading that wasted a day on A289164/A295898.
ANCHOR_LIMIT = 20

NEW_TERMS = pathlib.Path(__file__).resolve().parent / "data" / "honeycomb_new_terms.json"

CHECKS = []


def check(name, ok):
    CHECKS.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    sys.stdout.flush()


def l2_term_matches(n, colour, term):
    """Whether the frontier count for (n, colour) equals `term`.

    Factored out of the L2 loop below so the self-test right after it can
    hand this the same comparison a deliberately wrong term, through the
    same code real callers use, rather than duplicating the `==` in a
    second place a mutation of the first would never touch.
    """
    return frontier_connected(n, colour) == term


def main():
    # L0: the reduction itself
    for n in range(1, 13):
        for colour in ("black", "white"):
            try:
                verify_isomorphism(n, colour)
                check(f"L0 isomorphism n={n} {colour}", True)
            except AssertionError as exc:
                check(f"L0 isomorphism n={n} {colour}: {exc}", False)

    # L0 self-test: a corrupted certificate must be rejected. Mutation testing
    # (audit/mutants/SAT_checkers.md, GraphRecords M2) found that dropping
    # verify_isomorphism's adjacency-equivalence check -- keeping only
    # injectivity -- survives the entire gate, pytest suite included: nothing
    # else re-derives the bishop-to-rook reduction a second, independent way,
    # so a broken reduction check goes unnoticed as long as the real board
    # data stays right, which it does. Corrupt one committed rook-coordinate
    # certificate in memory -- never on disk -- and confirm verify_isomorphism
    # still catches it. This runs inside the first second of the gate, so a
    # gutted checker fails long before the seven-minute run would finish.
    #
    # The corruption has to defeat the adjacency check specifically, not just
    # injectivity (which a truncated checker still keeps): swapping two cells'
    # images is still injective -- it permutes the same set of values -- but
    # generally breaks which pairs share an x- or y-class, which is exactly
    # what only the adjacency-equivalence half of the theorem notices.
    tamper_n, tamper_colour = 4, "black"
    tamper_coords = rook_coords(tamper_n, tamper_colour)
    cell_a, cell_b = sorted(tamper_coords)[:2]
    tampered_coords = dict(tamper_coords)
    tampered_coords[cell_a], tampered_coords[cell_b] = (
        tamper_coords[cell_b],
        tamper_coords[cell_a],
    )
    try:
        verify_isomorphism(tamper_n, tamper_colour, coords=tampered_coords)
        rejected = False
    except AssertionError:
        rejected = True
    check(
        f"L0 corrupted certificate is rejected (rook-coord tampered, "
        f"n={tamper_n} {tamper_colour})",
        rejected,
    )

    # L0, a second time, through code that shares nothing with
    # verify_isomorphism: the same certificates -- rook_coords for every board
    # the L0 loop and the tests cover, and the honeycomb identification -- are
    # held to being a bijection onto the occupied class grid with adjacency
    # preserved pair by pair, with both graphs rebuilt from their definitions.
    # verify_isomorphism was the only check of the reduction anywhere in the
    # gate (M2 above); a wrong certificate now fails here whatever state that
    # function is in. The whole sweep costs well under a second.
    for n in range(1, 13):
        for colour in ("black", "white"):
            try:
                check_bishop_certificate(n, colour)
                check(f"L0 independent isomorphism n={n} {colour}", True)
            except AssertionError as exc:
                check(f"L0 independent isomorphism n={n} {colour}: {exc}", False)
    for rows in range(1, 7):
        for cols in range(1, 7):
            if rows == cols:
                continue
            for colour in ("black", "white"):
                try:
                    check_bishop_certificate(rows, colour, cols=cols)
                    check(f"L0 independent isomorphism {rows}X{cols} {colour}", True)
                except AssertionError as exc:
                    check(f"L0 independent isomorphism {rows}X{cols} {colour}: {exc}", False)
    for n in range(1, 13):
        try:
            check_honeycomb_certificate(n)
            check(f"L0 independent honeycomb staircase n={n}", True)
        except AssertionError as exc:
            check(f"L0 independent honeycomb staircase n={n}: {exc}", False)

    # ...and the independent check has to be able to fail, half by half: one
    # entry moved to a row and column nothing else uses is still injective and
    # is caught only by the onto-the-target half; two entries swapped is still
    # a bijection onto the same image and is caught only by the adjacency
    # half. On each, the two checkers must agree -- verify_isomorphism has no
    # target and sees both only through adjacency, so this is where a
    # verify_isomorphism reduced to injectivity alone shows up.
    for label, bad in (
        ("one entry moved", moved_certificate(tamper_coords)),
        ("two entries swapped", swapped_certificate(tamper_coords)),
    ):
        try:
            check_bishop_certificate(tamper_n, tamper_colour, coords=bad)
            rejected = False
        except AssertionError:
            rejected = True
        check(
            f"L0 independent check rejects a tampered certificate "
            f"({label}, n={tamper_n} {tamper_colour})",
            rejected,
        )
        try:
            verify_isomorphism(tamper_n, tamper_colour, coords=bad)
            agrees = False
        except AssertionError:
            agrees = True
        check(
            f"L0 verify_isomorphism agrees with the independent check "
            f"({label}, n={tamper_n} {tamper_colour})",
            agrees,
        )

    # L1: fast vs exhaustive
    for n in range(1, 7):
        for colour in ("black", "white"):
            check(
                f"L1 frontier == brute n={n} {colour}",
                frontier_connected(n, colour) == brute_connected_bishop(n, colour),
            )

    # L2: published terms, indexed by true n (offsets are not uniform)
    for aid, colour in (("A290719", "black"), ("A290769", "white")):
        for n, term in sorted(terms_by_n(aid).items()):
            check(f"L2 {aid} a({n})", l2_term_matches(n, colour, term))

    # L2 self-test (audit/mutants/SAT_checkers.md, GraphRecords M6): forcing
    # the loop above's check to True regardless of the comparison survives
    # the entire gate, pytest suite included -- L3's frontier == peeling
    # cross-check compares the two fast counters to EACH OTHER, never back
    # to the published term this bypasses, so nothing downstream re-examines
    # that specific comparison. Feed a deliberately wrong term through the
    # same l2_term_matches the loop above uses and confirm it is rejected,
    # so a gutted comparison fails inside the first second of the gate.
    l2_tamper_aid, l2_tamper_colour, l2_tamper_n = "A290719", "black", 4
    l2_real_term = terms_by_n(l2_tamper_aid)[l2_tamper_n]
    l2_wrong_term = l2_real_term + 1
    check(
        f"L2 self-test: {l2_tamper_aid} a({l2_tamper_n}) rejects a deliberately "
        f"wrong published term ({l2_wrong_term} != {l2_real_term})",
        not l2_term_matches(l2_tamper_n, l2_tamper_colour, l2_wrong_term),
    )

    # L3: two independent fast algorithms
    for n in range(1, 9):
        for colour in ("black", "white"):
            check(
                f"L3 frontier == peeling n={n} {colour}",
                frontier_connected(n, colour) == peeling_connected(n, colour),
            )

    # L4: structural identities
    for n, term in sorted(terms_by_n("A291595").items()):
        check(
            f"L4 A291595 a({n}) == black + white",
            frontier_connected(n, "black") + frontier_connected(n, "white") == term,
        )
    for n in (2, 4, 6, 8):
        check(
            f"L4 colours isomorphic on even board n={n}",
            frontier_connected(n, "black") == frontier_connected(n, "white"),
        )

    # the class grid must be 0/1 -- the domination counters rely on it
    for n in range(1, 13):
        for colour in ("black", "white"):
            grid, _, _ = class_grid(n, colour)
            check(
                f"L0 class grid is 0/1 n={n} {colour}",
                all(v in (0, 1) for row in grid for v in row),
            )

    # domination: fast vs exhaustive, then against published terms
    for n in range(1, 7):
        for colour in ("black", "white"):
            check(
                f"L1 dominating == brute n={n} {colour}",
                dominating_sets(n, colour) == brute_dominating_bishop(n, colour),
            )
            check(
                f"L1 total dominating == brute n={n} {colour}",
                total_dominating_sets(n, colour)
                == brute_total_dominating_bishop(n, colour),
            )
    for aid, colour in (("A289164", "black"), ("A289170", "white")):
        for n, term in sorted(terms_by_n(aid).items()):
            check(f"L2 {aid} a({n})", dominating_sets(n, colour) == term)
    for aid, colour in (("A303145", "black"), ("A303147", "white")):
        for n, term in sorted(terms_by_n(aid).items()):
            if n <= TOTAL_LIMIT:
                check(f"L2 {aid} a({n})", total_dominating_sets(n, colour) == term)

    # L4: dominating sets MULTIPLY across the two components (connected ones add)
    for n, term in sorted(terms_by_n("A295898").items()):
        check(
            f"L4 A295898 a({n}) == black * white",
            dominating_sets(n, "black") * dominating_sets(n, "white") == term,
        )

    # --- the n-triangular honeycomb bishop board ---------------------------
    #
    # A different board reaching the same engines. Its bishop graph is the rook
    # graph on the staircase {(x,y) : x+y <= n-1}, so every counter above gets
    # there through the class grid alone and nothing downstream changed. The
    # graph is CONNECTED -- there is no colour split, so the black-plus-white
    # identity has no analogue here and its place is taken by the containment
    # inequalities at L4 and by A290941's published b-file at L2.
    hive_cis = {}
    hive_cds = {}
    hive_dom = {}
    for n in range(1, HONEYCOMB_LIMIT + 1):
        hive_cis[n] = frontier_connected(n, HONEYCOMB)
        hive_cds[n] = connected_dominating_sets(n, HONEYCOMB)
        hive_dom[n] = dominating_sets(n, HONEYCOMB)

    # L1: against brute force over the graph built from BARYCENTRIC COORDINATES,
    # never from the class grid. A grid checked against itself proves nothing;
    # this is the check that would catch a wrong grid.
    for n in range(1, 7):
        nbr = adjacency_masks(honeycomb_cells(n), honeycomb_adjacent)
        check(
            f"L1 honeycomb connected == brute n={n}",
            hive_cis[n] == connected_induced_count(nbr),
        )
        check(
            f"L1 honeycomb connected dominating == brute n={n}",
            hive_cds[n] == connected_dominating_count(nbr),
        )

    # L2: published terms of the two honeycomb sequences this work extends
    for n, term in sorted(terms_by_n("A290783").items()):
        check(f"L2 A290783 a({n})", hive_cis[n] == term)
    for n, term in sorted(terms_by_n("A381795").items()):
        check(f"L2 A381795 a({n})", hive_cds[n] == term)

    # L2: the anchor -- a b-file for this same graph, computed some other way
    anchor = bfile_terms_by_n("A290941")
    for n in range(1, ANCHOR_LIMIT + 1):
        check(f"L2 A290941 anchor a({n})", dominating_sets(n, HONEYCOMB) == anchor[n])
    for n, term in sorted(terms_by_n("A304553").items()):
        if n <= TOTAL_LIMIT:
            check(
                f"L2 A304553 anchor a({n})",
                total_dominating_sets(n, HONEYCOMB) == term,
            )

    # L3: the frontier sweeps against the exact-support peeling counters, which
    # share no code path with them beyond the class grid
    for n in range(1, 9):
        check(
            f"L3 honeycomb frontier == peeling n={n}",
            hive_cis[n] == peeling_connected(n, HONEYCOMB),
        )
        check(
            f"L3 honeycomb cds == cds peeling n={n}",
            hive_cds[n] == peeling_connected_dominating(n, HONEYCOMB),
        )

    # L4: containment, which relates three engines that share no counting logic.
    # A connected dominating set is in particular a non-empty connected induced
    # subgraph, and in particular a dominating set.
    for n in range(1, HONEYCOMB_LIMIT + 1):
        check(f"L4 honeycomb cds <= connected n={n}", hive_cds[n] <= hive_cis[n])
        check(f"L4 honeycomb cds <= dominating n={n}", hive_cds[n] <= hive_dom[n])

    # L5: the terms claimed as new. Each is re-derived from cold here, and each
    # is measured against the probed b-file rather than against a memory --
    # claiming a term someone else already published is the failure this repo
    # has already made once, and it is now a gate rather than a memory.
    #
    # A term has two lives, so the question the gate asks has to change when the
    # term does. Before submission, "is this new" means the b-file must stop
    # short of it. After approval the term IS the b-file, and asking whether
    # upstream still stops short would assert something that approval made
    # false: the check would have to be broken to keep passing. So an approved
    # record is checked the other way round -- upstream must now reach at least
    # as far as the approval, and must serve every claimed term with exactly the
    # value claimed here. `upstream_last_n` stays in the record as the archival
    # pre-submission reach, which is what made each term a contribution.
    claimed = json.loads(NEW_TERMS.read_text(encoding="utf-8"))
    computed = {"A290783": hive_cis, "A381795": hive_cds}
    for aid, record in sorted(claimed.items()):
        published_to = bfile_terms_by_n(aid)
        approved_through = record.get("approved_through")
        if approved_through is not None:
            check(
                f"L5 {aid} upstream now reaches the approved a({approved_through})",
                max(published_to) >= approved_through,
            )
        else:
            check(
                f"L5 {aid} upstream reach still n={record['upstream_last_n']}",
                max(published_to) == record["upstream_last_n"],
            )
        for n_text, term in sorted(record["terms"].items(), key=lambda kv: int(kv[0])):
            n = int(n_text)
            check(f"L5 {aid} a({n}) re-derives", computed[aid][n] == term)
            if approved_through is not None:
                check(
                    f"L5 {aid} upstream serves a({n}) as claimed",
                    published_to.get(n) == term,
                )
            else:
                check(f"L5 {aid} a({n}) is genuinely new", n > record["upstream_last_n"])

    # L6: the counters above need up to half an hour for one of the largest terms, so
    # the gate used to stop short of them. graphrecords/component_sizes.py remembers
    # only how large the pieces are and needs a fraction of a second for all of them.
    for aid, (first, count) in SEQUENCES.items():
        published = bfile_terms_by_n(aid)
        check(f"L6 {aid} starts at n={first}", first == min(published))
        for n, term in sorted(published.items()):
            check(f"L6 {aid} a({n}) counted by component sizes", count(n) == term)
    # Its one assumption is that the columns are nested, and it must refuse a board on
    # which they are not instead of returning a number for it.
    try:
        connected_sets([(0, 0), (1, 0), (1, 1), (2, 1)])
        refused = False
    except ValueError:
        refused = True
    check("L6 a board without nested columns is refused", refused)

    # the test suite is part of the gate
    rc = subprocess.call([sys.executable, "-m", "pytest", "-q"])
    check("pytest suite", rc == 0)

    failed = [name for name, ok in CHECKS if not ok]
    print(f"\n{len(CHECKS) - len(failed)} passed / {len(failed)} failed")
    if failed:
        print("FAILURES:")
        for name in failed:
            print("  ", name)
        return 1
    print(f"verify_all: ALL {len(CHECKS)} CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
