"""Aufgabenbauer, Leiter, Symmetrie und Zufallsquelle an kleinen, nachrechenbaren Größen."""

import pytest

from axu_aufgaben import make_puzzle, solution_picture
from axu_core import Problem, make_problem, solve
from axu_instanzen import PENTOMINOES, domino, orientations, parse_shape, pentomino, placements, queens, renumber_items
from axu_leiter import count_all_subsets, count_conflict_free
from axu_rng import SplitMix64
from axu_symmetrie import board_images, picture, symmetry_classes


def test_orientations_of_the_twelve_pentominos():
    assert list(PENTOMINOES) == sorted(PENTOMINOES)
    counts = [len(orientations(shape)) for shape in PENTOMINOES.values()]
    assert counts == [8, 2, 8, 8, 8, 4, 4, 4, 4, 1, 8, 4] and sum(counts) == 63
    assert all(len(parse_shape(s)) == 5 for s in PENTOMINOES.values())


def test_placements_of_a_domino_shape():
    """XX auf 2×3: waagrecht 2·2 = 4 Lagen, dazu über beide Zeilen senkrecht 3."""
    lagen = orientations("XX")
    assert len(lagen) == 2
    assert sum(len(placements(2, 3, lage)) for lage in lagen) == 7


@pytest.mark.parametrize("key, per_piece", [("p24", [8, 12, 8]), ("p35", [16, 12, 16])])
def test_small_tilings_options_per_piece(key, per_piece):
    puzzle = make_puzzle(key)
    pieces = [puzzle.option_piece(o) for o in range(puzzle.problem.n_options)]
    assert [pieces.count(name) for name in puzzle.pieces] == per_piece


@pytest.mark.parametrize("rows, fixed, free", [(3, 1182, 1236), (4, 1618, 1696), (5, 1846, 1936), (6, 1960, 2056)])
def test_pentomino_option_counts(rows, fixed, free):
    assert pentomino(rows, 60 // rows).problem.n_options == fixed
    assert pentomino(rows, 60 // rows, fix_v=False).problem.n_options == free


def test_pentomino_needs_sixty_cells():
    with pytest.raises(ValueError):
        pentomino(5, 5)


def test_pentomino_numbering():
    """Spaltenweise: Item 1 ist Zeile 2, Spalte 1; zeilenweise: Zeile 1, Spalte 2."""
    assert pentomino(3, 20).problem.items[:4] == ("Z1S1", "Z2S1", "Z3S1", "Z1S2")
    assert pentomino(3, 20, numbering="rows").problem.items[:2] == ("Z1S1", "Z1S2")
    with pytest.raises(ValueError):
        pentomino(3, 20, numbering="diagonal")


def test_domino_items_and_options():
    puzzle = domino(2, 3)
    assert puzzle.problem.n_items == 6 and puzzle.problem.n_options == 7
    assert domino(6, 6).problem.n_options == 60
    assert domino(2, 2, removed=((0, 0),)).problem.n_options == 2


def test_queens_items_options_and_cells():
    puzzle = queens(4)
    assert puzzle.problem.n_primary == 8 and puzzle.problem.n_items == 8 + 2 * 7 and puzzle.problem.n_options == 16
    assert puzzle.option_cells(6) == ((1, 2),)
    assert queens(8).problem.n_options == 64


def test_renumber_items_keeps_primary_and_secondary_apart():
    p = make_problem(("a", "b"), ("x",), (("a", "x"), ("b",)))
    q = renumber_items(p, [1, 0, 2])
    assert q.items == ("b", "a", "x") and q.options == ((1, 2), (0,))
    with pytest.raises(ValueError):
        renumber_items(p, [2, 0, 1])


def test_conflict_free_selections(hand):
    """Leer 1, einzelne 7, Paare 10, Tripel 2 = 20 von 128 Teilmengen."""
    assert count_conflict_free(hand) == 20 and count_all_subsets(hand) == 128
    assert count_conflict_free(Problem((), 0, ())) == 1


def test_conflict_free_memo_limit():
    with pytest.raises(MemoryError):
        count_conflict_free(make_puzzle("dom44").problem, memo_limit=3)


@pytest.mark.parametrize("key", ["p24", "p35"])
def test_small_tilings_have_four_solutions_in_one_class(key):
    puzzle = make_puzzle(key)
    r = solve(puzzle.problem, store_limit=None)
    pictures = [solution_picture(puzzle, s) for s in r.found]
    assert r.solutions == 4 and len(set(pictures)) == 4
    assert [len(c) for c in symmetry_classes(pictures)] == [4]


def test_hand_pictures_of_the_small_tilings():
    """Je eine Lösung zum Nachrechnen; die anderen drei sind ihre Drehungen und Spiegelungen."""
    expected = {"p24": ("LL1M", "LMMM"), "p35": ("LLLLT", "LYTTT", "YYYYT")}
    for key, rows in expected.items():
        puzzle = make_puzzle(key)
        pictures = {solution_picture(puzzle, s) for s in solve(puzzle.problem, store_limit=None).found}
        assert tuple(tuple(row) for row in rows) in pictures


def test_board_images_of_a_square_and_a_rectangle():
    square = (("a", "b"), ("c", "d"))
    assert len(set(board_images(square))) == 8
    rectangle = (("a", "b", "c"), ("d", "e", "f"))
    assert len(set(board_images(rectangle))) == 4


def test_picture_marks_free_cells():
    assert picture(1, 3, [("A", ((0, 0), (0, 2)))]) == (("A", ".", "A"),)


def test_splitmix64_reference_value():
    """Erster Wert von SplitMix64 mit Startwert 0 (bekannter Referenzwert der Veröffentlichung des Generators)."""
    assert SplitMix64(0).next_u64() == 0xE220A8397B1DCDAF
