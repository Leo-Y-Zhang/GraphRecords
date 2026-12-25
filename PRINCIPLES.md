# Principles
Checked: 2026-12-25

One page for the next person who changes this code, and for anyone asked to explain it.

## Product principles
- It counts sets of cells on boards where two cells are neighbours when a bishop can move from one to the other. The
  promise is that every number is exact.
- Fourteen of these numbers were new to the OEIS. The page says for each group how it is checked and how it is not.
- One command, `python verify_all.py`, is the judge. It needs no network, and it counts more than any sentence here.
- The ten largest terms are not computed again by that command, because they take too long.
- It is no package and no tool for other pieces or graphs. Speed counts only as far as a new term needs it.

## Design principles
- The slow and plain count comes first, and every fast one must agree with it on small boards, `graphrecords/brute.py`.
- The step from bishops to rooks is checked pair by pair for each board size in use, by two programs that share no code,
  `graphrecords/reduction.py`, `graphrecords/independent_check.py`.
- Two ways of counting that are built differently must give the same number, `graphrecords/connected.py`.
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
| A large term was already wrong when it was sent. The OEIS then repeats the mistake, and comparing with it shows nothing | Black plus white must be the whole board, and on even boards both colours must agree | `tests/test_staged_bfiles.py::test_staged_full_board_is_black_plus_white`, `tests/test_staged_bfiles.py::test_staged_colours_agree_on_even_boards` |
| The same for A289145 a(9) and A289169 a(9): the board is odd and there is no sum to meet | Only the comparison with the OEIS, which holds what was sent from here | OPEN: count both again with a second method and keep the output |
| The ten large terms come from runs that the gate does not repeat, so a later change in the counter is not tried at their size | The identities above, and smaller boards | OPEN: repeat the ten runs once from a clean copy and record time, version and result |
