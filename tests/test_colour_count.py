"""Two counts that share no code and no idea have to agree, also where nobody has published a term.

component_sizes.py joins pieces; colour_count.py never sees a piece. Each is tried here on
small boards against every set of cells, then on every published term, then against the other.
"""
import ast
import pathlib
import random

import pytest

from graphrecords import colour_count, component_sizes
from graphrecords.targets import bfile_terms_by_n
from tests.test_component_sizes import plain_counts


def both(cells):
    return colour_count.connected(cells), colour_count.connected(cells, dominating=True)


@pytest.mark.parametrize("kind", ["black", "white", "honeycomb"])
def test_small_boards_agree_with_trying_every_set(kind):
    for n in range(1, 6):
        cells = colour_count.board(kind, n)
        if cells:
            assert both(cells) == plain_counts(cells), n


def test_any_nested_shape_agrees_with_trying_every_set():
    dice = random.Random(20261231)
    for _ in range(60):
        lengths = [dice.randint(1, 4) for _ in range(dice.randint(1, 4))]
        cells = [(c, r) for r, length in enumerate(lengths) for c in range(length)]
        dice.shuffle(cells)
        assert both(cells) == plain_counts(cells), lengths


def test_a_board_that_is_not_nested_is_refused():
    with pytest.raises(ValueError):
        colour_count.connected([(0, 0), (1, 1)])


@pytest.mark.parametrize("sequence", colour_count.SEQUENCES)
def test_every_published_term_comes_out(sequence):
    published = bfile_terms_by_n(sequence)
    assert len(published) >= 9
    assert {n: colour_count.term(sequence, n) for n in published} == published


@pytest.mark.parametrize("sequence", colour_count.SEQUENCES)
def test_both_counts_agree_beyond_the_published_terms(sequence):
    first, count = component_sizes.SEQUENCES[sequence]
    assert first == colour_count.SEQUENCES[sequence][0]
    last = max(bfile_terms_by_n(sequence))
    for n in range(last + 1, 17):
        assert colour_count.term(sequence, n) == count(n), n


def test_the_two_counts_share_no_code():
    for module, other in ((colour_count, "component_sizes"), (component_sizes, "colour_count")):
        source = pathlib.Path(module.__file__).read_text(encoding="utf-8")
        named = {
            name
            for node in ast.walk(ast.parse(source))
            if isinstance(node, (ast.Import, ast.ImportFrom))
            for name in [getattr(node, "module", None), *(a.name for a in node.names)]
            if name
        }
        assert not any("graphrecords" in name or other in name for name in named)


def test_the_command_prints_a_b_file(capsys):
    assert colour_count.main(["A289169", "4"]) == 0
    assert capsys.readouterr().out == "2 3\n3 9\n4 128\n"
    assert colour_count.main(["A289169"]) == 2
