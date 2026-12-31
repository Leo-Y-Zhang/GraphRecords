"""The bishop counts again, remembering only how large the pieces are.

A cell of the turned board is a pair (row, column), so a set of cells is a set of
edges of a bipartite graph whose vertices are the rows and the columns. The set is
connected as a set of cells exactly when those edges, with the rows and columns
they meet, are one connected graph.

On these boards the columns are *nested*. For the square board take the
anti-diagonals r + c as rows and the diagonals r - c as columns: the diagonal d
meets the anti-diagonals |d|, |d| + 2, ..., 2(n-1) - |d|, and that range lies inside
the range of every longer diagonal of the same colour. On the honeycomb board
column y meets the rows 0 .. n-1-y. So take the columns from the shortest to the
longest. Every row seen so far lies in every column still to come, which means that
the rest of the count cannot tell two rows apart. All that has to be remembered
about the pieces built so far is how many rows each one has: a partition of an
integer.

    a new row       is left empty, or becomes a piece of size 1
    a new column    is left empty, or picks a cell in at least one row of some
                    pieces and joins them: a piece with s rows can be met in
                    2^s - 1 ways

At the end one piece must be left. For a connected *dominating* set a cell may only
stay uncovered by its row if its column is used, so a column can be left empty only
while no row has been left empty. That is one more bit, again because each column
meets all rows seen so far.

Nothing is imported from the rest of the package. The two older counters keep the
partition of the frontier itself, and this one shares neither their state, their
order of work nor their reduction code, so it is a check on both.

    python -m graphrecords.component_sizes A290719 20     prints a b-file to n = 20
"""
import sys
from collections import Counter
from math import comb


def square_cells(n, colour):
    """The (anti-diagonal, diagonal) pairs of the cells of one colour, n x n board."""
    parity = {"black": 0, "white": 1}[colour]
    return [(r + c, r - c) for r in range(n) for c in range(n) if (r + c) % 2 == parity]


def honeycomb_cells(n):
    """The cells (x, y) of the n-triangular honeycomb board, x + y <= n - 1."""
    return [(x, y) for x in range(n) for y in range(n - x)]


def new_rows_per_column(cells):
    """How many rows each column adds, from the shortest column to the longest.

    Raises ValueError if the columns are not nested: the count below would then be
    wrong without any sign of it, so the shape is checked and not assumed.
    """
    columns = {}
    for row, column in cells:
        columns.setdefault(column, set()).add(row)
    steps, seen = [], set()
    for rows in sorted(columns.values(), key=len):
        if not seen <= rows:
            raise ValueError("the columns of this board are not nested")
        steps.append(len(rows) - len(seen))
        seen = rows
    return steps


def _joined(sizes):
    """Every way in which one column can join pieces: (new sizes, number of ways)."""
    ways = [((), 0, 1)]
    for size, copies in sorted(Counter(sizes).items()):
        cells = 2**size - 1
        options = [(copies - k, k * size, comb(copies, k) * cells**k) for k in range(copies + 1)]
        ways = [
            (kept + (size,) * left, met + add, weight * factor)
            for kept, met, weight in ways
            for left, add, factor in options
        ]
    return [(tuple(sorted((*kept, met))), weight) for kept, met, weight in ways if met]


def _sweep(cells, dominating):
    # state: (sizes of the pieces, has a row been left empty, has a column been used)
    states = {((), False, False): 1}
    for new_rows in new_rows_per_column(cells):
        for _ in range(new_rows):
            after = Counter()
            for (sizes, gap, used), count in states.items():
                after[sizes, dominating, used] += count
                after[tuple(sorted((*sizes, 1))), gap, used] += count
            states = after
        after = Counter()
        for (sizes, gap, used), count in states.items():
            if not gap:
                after[sizes, gap, used] += count
            for joined, weight in _joined(sizes):
                after[joined, gap, True] += count * weight
        states = after
    return states


def _count(cells, dominating):
    states = _sweep(cells, dominating)
    return sum(count for (sizes, _, used), count in states.items() if used and len(sizes) == 1)


def connected_sets(cells):
    """Non-empty connected sets of cells."""
    return _count(cells, dominating=False)


def connected_dominating_sets(cells):
    """Connected sets of cells that have every other cell as a neighbour."""
    return _count(cells, dominating=True)


def _full_board(n):
    # no bishop move joins the two colours, so a connected set has one colour
    return sum(connected_sets(square_cells(n, colour)) for colour in ("black", "white"))


SEQUENCES = {
    "A290719": (1, lambda n: connected_sets(square_cells(n, "black"))),
    "A290769": (2, lambda n: connected_sets(square_cells(n, "white"))),
    "A291595": (1, _full_board),
    "A290783": (1, lambda n: connected_sets(honeycomb_cells(n))),
    "A289145": (1, lambda n: connected_dominating_sets(square_cells(n, "black"))),
    "A289169": (2, lambda n: connected_dominating_sets(square_cells(n, "white"))),
    "A381795": (1, lambda n: connected_dominating_sets(honeycomb_cells(n))),
}


def main(argv):
    if len(argv) != 2 or argv[0] not in SEQUENCES or not argv[1].isdecimal():
        print(
            "usage: python -m graphrecords.component_sizes SEQUENCE LAST_N\n"
            f"SEQUENCE is one of {', '.join(SEQUENCES)}",
            file=sys.stderr,
        )
        return 2
    first, count = SEQUENCES[argv[0]]
    for n in range(first, int(argv[1]) + 1):
        print(n, count(n), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
