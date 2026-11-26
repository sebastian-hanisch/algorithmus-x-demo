"""Aufzeichnungen und Abbildungen der Anzeige an der Handmatrix; PDF mit Umlauten."""

import pytest

import axu_visualization as V
from axu_ansicht import record_moments, tree_layout
from axu_aufgaben import make_puzzle
from axu_core import build_masks, solve, trace
from axu_pdf_export import build_pdf, latin1

O1, O3, O4, O5, O6, O7 = 0, 2, 3, 4, 5, 6


@pytest.mark.parametrize("version", ["links", "mengen", "sparse"])
def test_moments_start_and_two_per_node(version):
    moments = record_moments(version)
    assert len(moments) == 13 and moments[0].event == "start"
    assert [m.event for m in moments[1:]].count("covered") == 6
    covered = [m.option for m in moments if m.event == "covered"]
    assert sorted(covered) == [O1, O3, O4, O5, O6, O7]


def test_links_after_undo_equals_the_state_before():
    moments = record_moments("links")
    # nach dem Zudecken von O1 (nur B zu Beginn zugedeckt) und ihrer Rücknahme steht wieder nur B zugedeckt
    assert moments[1].snapshot["open"] == [2, 3, 4, 5]
    back = next(m for m in moments if m.event == "unset" and m.option == O1)
    assert back.snapshot["open"] == [0, 2, 3, 4, 5] and back.snapshot["lists"][0] == (1, 2, 3)
    assert back.restored


def test_sparse_marks_the_last_option_without_restore():
    moments = record_moments("sparse")
    unset = {m.option: m for m in moments if m.event == "unset"}
    assert unset[O1].restored                         # danach kommt noch O5
    assert not unset[O5].restored                     # letzte Option an der Wurzel
    after_o1 = unset[O1].snapshot
    assert set(after_o1["cells"][0][:after_o1["size"][0]]) == {1, 2, 3}     # A wieder {O2, O3, O4}
    assert after_o1["cells"][4][:2] == (O7, O4) and after_o1["cells"][3][:2] == (O6, O3)   # andere Folge


def test_tree_layout_of_the_hand_matrix():
    record = trace(make_puzzle("hand").problem)
    positions = tree_layout(record)
    assert positions[1][1] == 0 and positions[2] == (0.0, 1)
    assert positions[3][0] == (positions[4][0] + positions[6][0]) / 2


@pytest.mark.parametrize("key", ["hand", "p24", "p35"])
def test_figures_build_for_every_state(key):
    puzzle = make_puzzle(key)
    record = trace(puzzle.problem)
    masks = build_masks(puzzle.problem)
    positions = tree_layout(record)
    for frame in record.frames:
        assert V.build_matrix(puzzle, frame, masks).data
        assert V.build_tree(record, positions, frame.number).data
        if puzzle.kind == "polyomino":
            V.build_board(puzzle, frame.chosen)


@pytest.mark.parametrize("key", ["dom66", "q8"])
def test_boards_for_domino_and_queens(key):
    puzzle = make_puzzle(key)
    solution = solve(puzzle.problem, first_only=True, store_limit=1).found[0]
    figure = V.build_board(puzzle, solution)
    assert len(figure.layout.shapes) >= len(solution)


def test_option_labels():
    assert V.option_label(make_puzzle("hand"), 0) == "O1 {A, B}"
    assert V.option_label(make_puzzle("q4"), 6) == "O7 Dame 2/3"
    assert V.option_label(make_puzzle("p24"), 0).startswith("O1 1: 1/1")


def test_ladder_does_not_draw_a_bar_for_huge_powers():
    values = {"subsets": 2 ** 1182, "conflict_free": 10 ** 13, "fixed_states": 39047, "smallest_states": 21803, "solutions": 2}
    figure = V.build_ladder(values, 1182)
    assert figure.data[0].x[0] == 0.0 and "eine Zahl mit 356 Stellen" in figure.data[0].text[0]


def test_pdf_with_umlauts_and_quotes():
    assert latin1("„Lösung“ → ✓") == '"Lösung" -> ja'
    data = build_pdf("Titel ä", "Aufgabe", "**Verdikt** „ü“", [("1", "0", "B", "2", "Verzweigung", "O1")], ["{O3, O5, O7}"])
    assert data.startswith(b"%PDF")
