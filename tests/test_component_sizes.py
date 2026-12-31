"""The count that remembers only the sizes of the pieces, against everything else.

The boards here are listed again from the rules of the game, and the plain counts
below try every set, so a mistake in the counter has nothing to hide behind.
"""
import ast
import pathlib
import random
from math import prod

import pytest

from graphrecords import component_sizes
from graphrecords.component_sizes import (
    SEQUENCES,
    connected_dominating_sets,
    connected_sets,
    honeycomb_cells,
    new_rows_per_column,
    square_cells,
)
from graphrecords.targets import bfile_terms_by_n


def plain_counts(cells):
    """(connected sets, connected dominating sets) of cells by trying every set.

    Two cells are neighbours when they share a row or a column.
    """
    near = [
        sum(
            1 << j
            for j, b in enumerate(cells)
            if i != j and (a[0] == b[0] or a[1] == b[1])
        )
        for i, a in enumerate(cells)
    ]
    everything = (1 << len(cells)) - 1
    connected = dominating = 0
    for chosen in range(1, everything + 1):
        reached, new = 0, chosen & -chosen
        covered = 0
        while new:
            bit = new & -new
            i = bit.bit_length() - 1
            reached |= bit
            covered |= near[i] | bit
            new = (new | near[i] & chosen) & ~reached
        if reached == chosen:
            connected += 1
            dominating += covered == everything
    return connected, dominating


def bishop_board(n, colour):
    """Cells of one colour as (anti-diagonal, diagonal), from the board itself."""
    parity = 0 if colour == "black" else 1
    squares = [(r, c) for r in range(n) for c in range(n) if (r - c) % 2 == parity]
    return [(r + c, r - c) for r, c in squares]


@pytest.mark.parametrize("colour", ["black", "white"])
@pytest.mark.parametrize("n", range(1, 6))
def test_square_boards_agree_with_trying_every_set(n, colour):
    cells = bishop_board(n, colour)
    counts = connected_sets(square_cells(n, colour)), connected_dominating_sets(
        square_cells(n, colour)
    )
    assert counts == plain_counts(cells)


@pytest.mark.parametrize("n", range(1, 6))
def test_honeycomb_boards_agree_with_trying_every_set(n):
    cells = [(x, y) for x in range(n) for y in range(n) if x + y <= n - 1]
    counts = connected_sets(honeycomb_cells(n)), connected_dominating_sets(honeycomb_cells(n))
    assert counts == plain_counts(cells)


def test_any_nested_shape_agrees_with_trying_every_set():
    """Shapes that no board has, given in any order and with any names."""
    rng = random.Random(20261231)
    for _ in range(60):
        heights = [rng.randint(1, 4) for _ in range(rng.randint(1, 4))]
        rows, columns = rng.sample(range(-50, 50), 4), rng.sample(range(-50, 50), len(heights))
        cells = [(rows[r], c) for c, h in zip(columns, heights, strict=True) for r in range(h)]
        rng.shuffle(cells)
        counts = connected_sets(cells), connected_dominating_sets(cells)
        assert counts == plain_counts(cells), sorted(cells)


@pytest.mark.parametrize("aid", SEQUENCES)
def test_reproduces_every_term_of_the_published_b_file(aid):
    """All seven b-files end with terms found here, which took minutes to hours then."""
    published = bfile_terms_by_n(aid)
    first, count = SEQUENCES[aid]
    assert first == min(published)
    assert {n: count(n) for n in published} == published


@pytest.mark.parametrize("n", [2, 6, 10, 14, 18])
@pytest.mark.parametrize("count", [connected_sets, connected_dominating_sets])
def test_the_colours_agree_on_even_boards_far_past_the_published_terms(n, count):
    """A mirror swaps the colours, but the two sweeps take different columns."""
    black, white = square_cells(n, "black"), square_cells(n, "white")
    assert new_rows_per_column(black) != new_rows_per_column(white)
    assert count(black) == count(white)


@pytest.mark.parametrize(
    "cells", [square_cells(17, "black"), square_cells(18, "white"), honeycomb_cells(16)]
)
def test_nothing_is_lost_or_counted_twice_at_sizes_nobody_can_enumerate(cells):
    """The pieces of all kinds together have a closed formula.

    Leave each row empty or not. The cells of the rows that are not empty may then be
    chosen freely, which the sweep records as one state or another. A row with d cells
    contributes a factor 1 + 2^d, and no state may be missing from the sum.
    """
    rows = [row for row, _ in cells]
    total = prod(1 + 2 ** rows.count(row) for row in set(rows))
    assert sum(component_sizes._sweep(cells, dominating=False).values()) == total


def test_a_board_whose_columns_are_not_nested_is_refused():
    with pytest.raises(ValueError, match="not nested"):
        connected_sets([(0, 0), (1, 0), (1, 1), (2, 1)])


def test_no_cells_have_no_sets():
    assert connected_sets([]) == connected_dominating_sets([]) == 0


def test_nothing_is_shared_with_the_other_counters():
    tree = ast.parse(pathlib.Path(component_sizes.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add("." * node.level + (node.module or ""))
    assert imported == {"sys", "collections", "math"}


def test_the_command_prints_a_b_file(capsys):
    assert component_sizes.main(["A289169", "5"]) == 0
    assert capsys.readouterr().out == "2 3\n3 9\n4 128\n5 2394\n"


@pytest.mark.parametrize("argv", [[], ["A289169"], ["A000001", "5"], ["A289169", "-5"]])
def test_the_command_refuses_what_it_does_not_understand(argv, capsys):
    assert component_sizes.main(argv) == 2
    assert "usage" in capsys.readouterr().err
