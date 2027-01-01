# GraphRecords

**Forty-seven new terms in seven OEIS sequences**: fourteen of August 2026 and thirty-three sent at the turn of the year. The sequences count sets of
cells on boards where two cells are neighbours when a bishop can move from one to the other.

| what is counted | black cells of an n x n board | white cells | whole board | triangular honeycomb board |
|---|---|---|---|---|
| connected sets of cells | [A290719](https://oeis.org/A290719) a(10) to a(15) | [A290769](https://oeis.org/A290769) a(10) to a(15) | [A291595](https://oeis.org/A291595) a(10) to a(15) | [A290783](https://oeis.org/A290783) a(10) to a(15) |
| connected sets that reach every cell | [A289145](https://oeis.org/A289145) a(9) to a(15) | [A289169](https://oeis.org/A289169) a(9) to a(16) | | [A381795](https://oeis.org/A381795) a(8) to a(15) |

The largest of August, A291595(11) = 3,399,478,196,199,024,539, is far beyond counting one set at a time. The way in is to
turn the board 45 degrees: a bishop then moves like a rook, its diagonals become rows and columns, and the count
can be built up one column at a time. Take the columns from the shortest to the longest, and it is enough to
remember how large the pieces are: that term took 38 minutes when it was found and takes a hundredth of a second now.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/graphrecords-dark.svg">
  <img alt="A bishop on an 8 by 8 board and the same board turned 45 degrees, where its diagonals become a row and a column" src="docs/media/graphrecords-light.svg" width="100%">
</picture>

## The idea

[Turn the board 45 degrees](https://leo-y-zhang.github.io/PersonalWebsite/bishops.html)
explains it with pictures and a 3 by 3 board done by hand.

The n X n bishop graph is a rook graph in rotated coordinates. The map

    phi(r, c) = ((r + c) // 2, (r - c + n) // 2)

sends anti-diagonals to rows and main diagonals to columns, so two cells of one
colour share a diagonal exactly when their images share an x-class or a y-class.
That turns subset counting over O(n^2) cells into a problem on a bipartite
structure with O(n) classes per side.

A bishop never changes the parity of row+col, so the bishop graph has exactly two
components (the black cells and the white cells) and the reduction is applied to
each separately.

The n-triangular honeycomb board reduces further still. Its cells are barycentric
`(x, y, z)` with `x + y + z = n - 1`, and a bishop moves along constant `x` and
constant `y`, so the cell already *is* its class pair: that graph is the rook
graph on the staircase `{(x, y) : x + y <= n - 1}` with no map needed. It is
connected, so unlike the square board there is no black-plus-white identity to
check against — A290941's published b-file, which reaches n=50 by another method,
does that job instead.

### Only the sizes of the pieces matter

Turned, the diagonals of one colour are *nested*: the squares that a short diagonal
meets are among those that every longer one meets. The honeycomb board has the same
shape. So take the columns from the shortest to the longest. Each row met so far is met
by all columns still to come, and the rest of the count cannot tell two such rows apart.
Of the pieces built so far, only the number of rows in each has to be remembered.

The earlier counters remember *which* rows belong together. That is the difference
between 1,343,614 states and 206 for the black squares of the 11 x 11 board:

| term | second counter of August 2026 | first counter | `component_sizes.py` |
|---|---:|---:|---:|
| A290719 a(11) | 7.9 hours | 27 minutes | 0.007 s |
| A290769 a(11) | 46 minutes | 12 minutes | 0.006 s |
| A289145 a(10) | 9 minutes | 28 s | 0.003 s |
| A381795 a(10) | 33 minutes | 22 s | 0.004 s |

`graphrecords/component_sizes.py` is about a hundred lines, imports nothing from the
rest of the package and agrees with every published term of all seven sequences. It
does not stop where the OEIS does:

    python -m graphrecords.component_sizes A290719 20

prints twenty terms in about two seconds. The terms past those in the table above
have not been sent to the OEIS and are not claimed here as published.

There nobody else's number can say whether a count is right, so a second one does:
`graphrecords/colour_count.py` never looks at pieces. It colours the lines of the board with
q colours and reads the answer off one coefficient of a polynomial (Fortuin and Kasteleyn).
The two agree on all seven sequences to n = 24, where the terms have up to 91 digits (the
tests go to n = 16, the rest is half a minute by hand). They share no code, but both start
from the turned board; that step is checked against real bishop moves on small boards.

## Verifying

Needs **Python 3.13**, which is what CI runs and what `ruff.toml` targets. There
is nothing to install and nothing to build: this is not a package, and `pytest`
is the only third-party import anywhere in the tree — the gate's last check runs
the suite through it, so without it that check fails and the gate exits 1.

    pip install pytest
    python verify_all.py

That second line is the whole gate, test suite included. No solver, no network and
no dataset: every published term the gate compares against is committed under
`data/`, so a bare clone is enough. Budget about seven minutes.

This is the authoritative gate. It re-derives the isomorphism exhaustively,
checks the fast counters against brute-force enumeration, reproduces every
published OEIS term of every target indexed by its true offset, cross-checks two
structurally independent fast algorithms, and enforces identities that follow
from the problem rather than from the code. Believe it over any claim written in
prose.

Offsets are not uniform across this family: A290719 starts at n=1 but A290769
starts at n=2, because a 1 X 1 board has no white cells. Anything comparing
output to published data indexes by n, never by list position.

As of 2026-12-31 the gate is **473 checks + 849 tests, exit 0**, and takes eight to
thirteen minutes in CI: most of that is re-deriving claimed terms from cold with the two
older counters, which is the point of it. Two of the 849 skip: a claimed term is held either to lying
strictly beyond the published b-file or, once OEIS has approved it, to being
served upstream exactly as claimed, and no term is ever in both states at once.
All fourteen terms of August, and every other term of the seven sequences, are counted
again on each run by `graphrecords/component_sizes.py`. The upstream comparison
cannot catch a term that was already wrong when it was sent, because upstream is a
copy of what was sent; a third count that shares no code with the first two can.
The staged b-files are also held to the problem's own identities at every n they
carry: black plus white equals the full board, and the two colours agree on even
boards.
One of the 473 checks is a tamper check: it corrupts a rook-coordinate mapping
in memory and confirms `verify_isomorphism` still rejects it, so a gutted
reduction check fails inside the gate's first second rather than nowhere at
all. A further hundred re-check the reduction a second time through
`graphrecords/independent_check.py`, which shares no code with
`verify_isomorphism`: every certificate the gate and the tests rely on -- the
square boards to n=12, the rectangular boards to 6 X 6, the honeycomb staircase
to n=12 -- is rebuilt from the board definitions and held to being a bijection
onto the occupied class grid that preserves adjacency pair by pair, and both
checkers are held to rejecting the same tampered certificates. A
re-derivation checks certificates, not checkers: on its own it cannot see a
broken `verify_isomorphism` whose certificate is right, which is what the
agreement checks are for; what it removes is `verify_isomorphism` as the single
point of failure for the reduction. One more check, right after L2's
published-term loop for the bishop board, feeds that same comparison a
deliberately wrong term and confirms it is rejected, so that check too fails
in the first second if it is ever gutted rather than passing silently for as
long as the real data underneath it stays right.

`.github/workflows/ci.yml` runs exactly this on every push, plus `ruff check .`
on a pinned `ruff==0.16.1`, a gitleaks scan of the whole history and the check
below.

### Without the counting programs

    python standalone/verify_terms.py --online

checks the ten square-board terms once more and imports nothing from
`graphrecords`, so a mistake in the counting programs cannot hide itself there. It
checks the format of the files in `OEIS-upload/` and the identities above, recounts
every board up to 6 by 6 by trying all choices of squares, and compares the files
with the live OEIS, where 41 of their 51 terms were published by others before
this work. It does not recompute the ten new ones.

`standalone/tamper.py` damages copies of those files, and of what the OEIS serves,
in twenty ways and requires exactly the right checks to fail. Three more cases must
pass. Both scripts take a few seconds; CI runs them on every push, and the
comparison with the OEIS once a week.

## Layout

- `graphrecords/boards.py` - board cell sets and explicit graph construction,
  square, rectangular and triangular-honeycomb
- `graphrecords/reduction.py` - the bishop-to-rook map, with its proof and
  self-check, and the honeycomb staircase
- `graphrecords/independent_check.py` - the same reduction re-checked from the
  board definitions, sharing no code with that self-check
- `graphrecords/brute.py` - exhaustive reference counters (verification level L0)
- `graphrecords/connected.py` - two independent fast counters: exact-support peeling,
  and the frontier partition DP used in production
- `graphrecords/component_sizes.py` - the third counter, which remembers only the sizes
  of the pieces, for all seven sequences
- `graphrecords/colour_count.py` - the check on it past the published terms: the same
  numbers from colourings, without pieces
- `graphrecords/targets.py` - offline snapshot of published OEIS terms
- `bench/measure_growth.py` - state-growth and timing measurement
- `bench/measure_honeycomb.py` - the same, for the honeycomb board, reporting
  peak RSS because memory rather than time is what ends these runs
- `verify_all.py` - the gate
- `PRINCIPLES.md` - what it promises, and how it could be wrong without anybody noticing
- `standalone/` - the ten square-board terms checked without the counting programs,
  and a script that tests that check on damaged files

## Status

The ten Phase 1 terms — A290719, A290769 and A291595 a(10)-a(11), A289145 and
A289169 a(9)-a(10) — were submitted to OEIS by the author and **approved on
2026-08-13**, all five sequences the same day. `data/upstream_bfiles.json` is the
probe that measured each published b-file afterwards, and the staged files in
`OEIS-upload/` are now an archive of exactly what was sent.

Four honeycomb terms have since been computed and gated — A290783 a(10) and
A381795 a(8)-a(10), recorded in `data/honeycomb_new_terms.json`. All four rest on
a second independent algorithm, the exact-support peeling counters; that file
names which one term by term, and `PAPER.md` section 6 gives the runs and what
they cost. Confidence is recorded per term there, never in aggregate, because
two of the four carried no second algorithm until 2026-08-14 and saying so is
the point of the table. Both were submitted and **approved**:
A290783 a(10) on 2026-08-14 and A381795 a(8)-a(10) on 2026-08-15. That brings the
total to fourteen terms across seven sequences, all live.

Thirty-three more were sent on 31 December 2026 and 1 January 2027: a(12)-a(15) of A290719, A290769 and
A291595, a(11)-a(15) of A290783, A289145 and A381795, and a(11)-a(16) of A289169. Each was counted by
`graphrecords/component_sizes.py` and `graphrecords/colour_count.py`, which share no code and agree on all of them.

Nothing else here has been submitted.

## Verified from a clean clone

2026-08-01: cloned fresh from GitHub into an empty directory and run cold —
**189 gate checks + 301 tests, exit 0**, with no local state of any kind. The
staged b-files also come out of a fresh Windows checkout **LF-only**, which is
what `.gitattributes` is for: git would otherwise rewrite them to CRLF and
silently violate the OEIS b-file spec.

    git clone https://github.com/Leo-Y-Zhang/GraphRecords.git
    cd GraphRecords
    pip install pytest
    python verify_all.py

## Licence

Apache License 2.0, see [LICENSE](LICENSE): use it, change it and share it, also commercially, as long as the notices stay. [NOTICE](NOTICE) lists what the licence does not cover.
