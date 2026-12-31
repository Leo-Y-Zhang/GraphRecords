# Principles
Checked: 2026-12-31

One page for the next person who changes this code, and for anyone asked to explain it.

## Product principles
- It counts sets of cells on boards where two cells are neighbours when a bishop can move from one to the other. The
  promise is that every number is exact.
- Fourteen of these numbers were new to the OEIS. The page says for each group how it is checked and how it is not.
- One command, `python verify_all.py`, is the judge. It needs no network, and it counts more than any sentence here.
- That command counts every term of the seven sequences again, the fourteen new ones included.
- It is no package and no tool for other pieces or graphs. Speed counts only as far as a new term needs it.

## Design principles
- The slow and plain count comes first, and every fast one must agree with it on small boards, `graphrecords/brute.py`.
- The step from bishops to rooks is checked pair by pair for each board size in use, by two programs that share no code,
  `graphrecords/reduction.py`, `graphrecords/independent_check.py`.
- Two ways of counting that are built differently must give the same number, `graphrecords/connected.py`.
- A third count, for the size at which the other two take minutes to hours, shares no code with them and knows only how large the
  pieces are. It refuses a board on which that is not enough, `graphrecords/component_sizes.py`.
- Terms are looked up by their n and never by their place in a list, since the sequences do not begin at the same n,
  `graphrecords/targets.py`.
- A check is itself checked with a wrong input that it must refuse, `verify_all.py`, `standalone/tamper.py`.

## Threat model
Worth protecting: fourteen published numbers. A wrong one looks like a right one, and others build on it. There is no
attacker; the danger is a mistake that all checks share. Left out on purpose: a machine-checked proof of the method.

| What could go wrong | What stops it | Proof |
| :-- | :-- | :-- |
| The board is turned wrongly, so another graph is counted | All pairs of cells are compared for each size, in two programs. With a wrong map both turned red at n = 2 | `tests/test_reduction.py::test_bishop_graph_is_a_rook_graph`, `tests/test_independent_check.py::test_square_certificate_is_an_isomorphism` |
| The column by column count also counts sets that are not connected | It is compared with a second way of counting and with published terms. Two places in the code ask for one piece; with either one loosened alone the numbers stayed right, with both loosened it turned red at n = 3 | `tests/test_connected_frontier.py::test_agrees_with_the_peeling_counter` |
| The second way of counting is wrong too | It is compared with trying all sets on small boards | `tests/test_connected_peeling.py::test_agrees_with_brute_force` |
| A term is stored under the wrong n, because the white board begins at n = 2 | The first index of each sequence is read from the OEIS offset | `tests/test_target_indexing.py::test_published_terms_use_the_first_offset_component` |
| A large term was already wrong when it was sent. The OEIS then repeats the mistake, and comparing with it shows nothing | Every term is counted again on each run by a method that shares no code with the one that found it. Black plus white must be the whole board, and on even boards both colours must agree | `tests/test_component_sizes.py::test_reproduces_every_term_of_the_published_b_file`, `tests/test_staged_bfiles.py::test_staged_full_board_is_black_plus_white`, `tests/test_staged_bfiles.py::test_staged_colours_agree_on_even_boards` |
| The third count is right on small boards and wrong on large ones | All states together have a closed formula, compared at n = 16 to 18, and the two colours, whose sweeps differ, agree on even boards to n = 18. Seen red with sizes cut off at 12. A fourth count, by colourings and with no code in common, agrees on all seven sequences. Both start from the same turned board, which the first row checks | `tests/test_component_sizes.py::test_nothing_is_lost_or_counted_twice_at_sizes_nobody_can_enumerate`, `tests/test_component_sizes.py::test_the_colours_agree_on_even_boards_far_past_the_published_terms`, `tests/test_colour_count.py::test_both_counts_agree_beyond_the_published_terms` |
| The third count is used on a board whose columns are not nested, where sizes are not enough | It checks the shape and refuses | `tests/test_component_sizes.py::test_a_board_whose_columns_are_not_nested_is_refused` |
| The two older counters are changed later and go wrong only at the size of the ten large square-board terms | Smaller boards, and the third count for the terms themselves | OPEN: run both once more at n = 10 and 11 after such a change |
