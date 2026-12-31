"""The seven sequences by colouring instead of joining: the check on component_sizes.py.

Beyond the published terms nothing outside this repository can say whether
component_sizes.py is right. This is a second count that does not look at connected
pieces at all.

Take a graph and q colours. For each way to colour its vertices multiply 1 + 1 for
every edge whose ends have one colour and 1 for every other edge. The sum over all
colourings is the sum of q^(number of components) over all sets of edges (Fortuin and
Kasteleyn, 1972). So the factor of q in that polynomial counts the sets of edges that
connect all vertices. Here the vertices are the rows and columns of the turned board,
the edges are its cells, and every row and column may also be left out.

The columns see each row by its colour only, and the lines of these boards are nested,
so all that has to be remembered is how many lines have each colour. The first line of
a new colour can take it in q - k ways when k colours are in use, and everything is
worked out modulo q^2, with numbers of both signs. component_sizes.py takes the
columns one by one and remembers the pieces their rows form; this takes the rows one by
one and remembers the colours of the columns.

The two do start from the same picture: the turned board, that its lines are nested, and
what makes a set dominating. A mistake there would be in both, and only the comparison with
real bishop moves on small boards can show it. On a board that is its own mirror image the
lines also come in the same order. The counting itself has nothing in common.

Nothing is imported from the rest of the package.

    python -m graphrecords.colour_count A290719 20     prints a b-file to n = 20
"""
import sys
from collections import Counter
from itertools import pairwise


def board(kind, n):
    """Cells as (diagonal, anti-diagonal), or (y, x) on the honeycomb board."""
    if kind == "honeycomb":
        return [(y, x) for y in range(n) for x in range(n) if x + y < n]
    odd = kind == "white"
    return [(r - c, r + c) for r in range(n) for c in range(n) if (r + c) % 2 == odd]


def _nested_steps(cells):
    """How many new columns each row meets, from the shortest row to the longest."""
    rows = {}
    for column, row in cells:
        rows.setdefault(row, set()).add(column)
    lines = sorted(rows.values(), key=len)
    for shorter, longer in pairwise(lines):
        if not shorter <= longer:
            raise ValueError("the rows of this board are not nested")
    return [len(b) - len(a) for a, b in pairwise([set(), *lines])]


def connected(cells, dominating=False):
    """Non-empty connected sets of cells; if dominating, those next to every other cell."""
    steps = _nested_steps(cells)
    # state: (columns of each colour, was a column left out) -> (a, b), which stands for a + b q
    states = {((), False): (1, 0)}

    def add(where, key, a, b):
        old = where.get(key, (0, 0))
        where[key] = old[0] + a, old[1] + b

    for new_columns in steps:
        for _ in range(new_columns):
            after = {}
            for (sizes, gap), (a, b) in states.items():
                # the column is left out, takes a colour in use, or a new one in q - used ways
                add(after, (sizes, True), a, b)
                for size, colours in Counter(sizes).items():
                    grown = list(sizes)
                    grown[grown.index(size)] += 1
                    add(after, (tuple(sorted(grown)), gap), a * colours, b * colours)
                used = len(sizes)
                add(after, (tuple(sorted((*sizes, 1))), gap), -used * a, a - used * b)
            states = after
        after = {}
        for (sizes, gap), (a, b) in states.items():
            # the row takes a colour: 2^s ways for one that s columns have, 1 for each other
            ways = sum(2**size - 1 for size in sizes)
            add(after, (sizes, gap), ways * a, ways * b + a)
            if not (dominating and gap):  # or is left out
                add(after, (sizes, gap), a, b)
        states = after
    # a single line without a cell is connected as well, but it is no set of cells
    columns, rows = sum(steps), len(steps)
    lone = (rows == 1) + (columns == 1) if dominating else rows + columns
    return sum(b for _, b in states.values()) - lone


SEQUENCES = {
    "A290719": (1, ["black"], False),
    "A290769": (2, ["white"], False),
    "A291595": (1, ["black", "white"], False),
    "A290783": (1, ["honeycomb"], False),
    "A289145": (1, ["black"], True),
    "A289169": (2, ["white"], True),
    "A381795": (1, ["honeycomb"], True),
}


def term(sequence, n):
    _, kinds, dominating = SEQUENCES[sequence]
    boards = [board(kind, n) for kind in kinds]
    return sum(connected(cells, dominating) for cells in boards if cells)


def main(argv):
    if len(argv) != 2 or argv[0] not in SEQUENCES or not argv[1].isdecimal():
        print(
            "usage: python -m graphrecords.colour_count SEQUENCE LAST_N\n"
            f"SEQUENCE is one of {', '.join(SEQUENCES)}",
            file=sys.stderr,
        )
        return 2
    for n in range(SEQUENCES[argv[0]][0], int(argv[1]) + 1):
        print(n, term(argv[0], n), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
