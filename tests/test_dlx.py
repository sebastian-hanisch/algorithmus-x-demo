"""Einheiten der drei Fassungen an der Handmatrix und die Zählkonstanten an zählenden Listen."""

import pytest

import axu_links
import axu_mengen
import axu_sparse
from axu_aufgaben import dlx_run, make_puzzle
from axu_zugriffe import LINKS_COSTS, SPARSE_COSTS, links_accesses, sparse_accesses
from conftest import set_search

A, B, C, D, E, F = range(6)
O1, O2, O3, O4, O5, O6, O7 = range(7)


# ------------------------------------------------------------------------------------------------ Einheiten: Links

def test_links_cover_b_removes_two_entries_plus_header(hand):
    m = axu_links.LinksMatrix(hand)
    before = m.lists()
    m.cover(B)
    assert m.updates == 3                                  # Kopf B, dazu A@O1 und C@O5
    assert m.list_of(A) == (O2, O3, O4) and m.list_of(C) == (O2,) and B not in m.open_items()
    m.uncover(B)
    assert m.lists() == before and m.open_items() == [A, B, C, D, E, F]


def test_links_choose(hand):
    m = axu_links.LinksMatrix(hand)
    assert m.choose() == B
    m.cover(B)
    m.cover(A)                                             # Option O1 = {A,B} gesetzt
    assert m.choose() == C and m.length[C + 1] == 0


def test_links_search_restores_every_list_in_the_old_order(hand):
    for key in ("hand", "p24", "p35", "dom66", "q8"):
        m = axu_links.LinksMatrix(make_puzzle(key).problem)
        before = m.lists()
        axu_links.search(m)
        assert m.lists() == before and m.open_items() == list(range(m.problem.n_primary))


def test_links_first_solution(hand):
    r = axu_links.search(axu_links.LinksMatrix(hand), first_only=True)
    assert r.first_solution_nodes == 4 and r.found == ((O3, O5, O7),)


# ------------------------------------------------------------------------------------------------ Einheiten: Mengen

def test_sets_cover_and_restore_from_the_kept_set(hand):
    m = axu_mengen.SetMatrix(hand)
    before = m.lists()
    taken = m.cover(B)
    assert taken == {O1, O5} and B not in m.sets and m.sets[A] == {O2, O3, O4}
    assert m.updates == 3 and m.aside == [(B, taken)]
    m.uncover(B, taken)
    assert m.lists() == before and m.aside == []


def test_sets_choose(hand):
    m = axu_mengen.SetMatrix(hand)
    assert m.choose(range(6)) == B
    m.cover(B)
    m.cover(A)
    assert m.choose([C, D, E, F]) == C


# ------------------------------------------------------------------------------------------------ Einheiten: Sparse Sets

def test_sparse_cover_swaps_with_the_last_entry(hand):
    """B zudecken entfernt O1 aus A: A = [O1,O2,O3,O4] wird [O4,O2,O3] mit Länge 3, in C bleibt O2."""
    m = axu_sparse.SparseMatrix(hand)
    m.cover(B)
    assert m.list_of(A) == (O4, O2, O3) and m.size[A] == 3 and m.list_of(C) == (O2,)
    assert m.updates == 3 and not m.is_active(B)


def test_sparse_save_and_restore(hand):
    m = axu_sparse.SparseMatrix(hand)
    m.cover(B)
    saved = m.save()
    assert m.saved_pairs == 5 and m.protocol_values == 10       # fünf aktive Items
    m.cover(A)
    m.restore(saved)
    assert m.na == 5 and set(m.list_of(C)) == {O2} and m.size[A] == 3 and m.is_active(A)


def test_sparse_choose_with_number_and_position_tie(hand):
    m = axu_sparse.SparseMatrix(hand)
    assert m.choose("number") == B and m.choose("position") == B


def test_sparse_first_solution_differs_because_of_the_order(hand):
    """Nach dem Zurücknehmen stehen die Einträge vertauscht, die erste Lösung ist {O4,O5,O6} statt {O3,O5,O7}."""
    r = axu_sparse.search(axu_sparse.SparseMatrix(hand), first_only=True)
    assert r.first_solution_nodes == 4 and r.found == ((O4, O5, O6),)


def test_sparse_option_order_by_number_gives_the_links_first_solution(hand):
    r = axu_sparse.search(axu_sparse.SparseMatrix(hand), first_only=True, option_order="number")
    assert r.found == ((O3, O5, O7),)


def _set_order(problem, **kwargs):
    order = []
    axu_sparse.search(axu_sparse.SparseMatrix(problem), observer=lambda e, x: order.append(x) if e == "set" else None, **kwargs)
    return [o + 1 for o in order]


def test_sparse_visit_order_on_the_hand_matrix(hand):
    links = []
    axu_links.search(axu_links.LinksMatrix(hand), observer=lambda e, x: links.append(x + 1) if e == "set" else None)
    assert links == [1, 5, 3, 7, 4, 6]                              # ab der dritten gesetzten Option anders
    assert _set_order(hand) == [1, 5, 4, 6, 3, 7]
    assert _set_order(hand, tie="position") == [1, 5, 7, 3, 4, 6]    # nach O5 über E statt über A


def test_sparse_rejects_unknown_settings(hand):
    with pytest.raises(ValueError):
        axu_sparse.search(axu_sparse.SparseMatrix(hand), tie="zufall")


# ------------------------------------------------------------------------------------------------ Aushängungen

def test_handmatrix_has_22_updates_in_all_versions_and_from_sets_alone(hand):
    assert set_search(hand)[0]["updates"] == 22
    assert [dlx_run("hand", v)["updates"] for v in ("links", "mengen", "sparse")] == [22, 22, 22]
    assert dlx_run("hand", "sparse")["protocol_values"] == 16           # zwei Sicherungen: 5 und 3 aktive Items


def test_updates_per_cover_on_the_hand_matrix(hand):
    steps = []
    m = axu_links.LinksMatrix(hand)
    last = [0]

    def observe(event, item):
        if event == "cover":
            steps.append((hand.items[item], m.updates - last[0]))
        last[0] = m.updates

    axu_links.search(m, observer=observe)
    assert steps == [("B", 3), ("A", 4), ("C", 2), ("A", 3), ("D", 2), ("E", 2), ("F", 1), ("E", 2), ("D", 2), ("F", 1)]


def test_end_state_order(hand):
    assert dlx_run("hand", "links")["order_restored"] is True
    assert dlx_run("hand", "sparse")["order_restored"] is False and dlx_run("hand", "sparse")["sets_restored"] is True
    assert dlx_run("hand", "mengen")["order_restored"] is None and dlx_run("hand", "mengen")["sets_restored"] is True


# ------------------------------------------------------------------------------------------------ Zugriffskonstanten

class CountingList(list):
    """Zählt jedes Lesen und Schreiben einer Zelle (Zählmodell A)."""

    count = 0

    def __getitem__(self, i):
        CountingList.count += 1
        return list.__getitem__(self, i)

    def __setitem__(self, i, value):
        CountingList.count += 1
        list.__setitem__(self, i, value)


def _count(function, *args) -> int:
    CountingList.count = 0
    function(*args)
    return CountingList.count


def test_links_constants_of_model_a_against_the_real_functions():
    n = 8
    item, up, down, length, left, right = (CountingList(range(n)) for _ in range(6))
    assert _count(axu_links.unlink_node, 2, item, up, down, length) == LINKS_COSTS["A"]["unlink"] == 7
    assert _count(axu_links.relink_node, 2, item, up, down, length) == LINKS_COSTS["A"]["relink"] == 7
    assert _count(axu_links.unlink_header, 2, left, right) == LINKS_COSTS["A"]["header_unlink"] == 4
    assert _count(axu_links.relink_header, 2, left, right) == LINKS_COSTS["A"]["header_relink"] == 4


def test_sparse_constants_of_model_a_against_the_real_functions():
    item = CountingList([0, 0, 0])
    loc = CountingList([0, 1, 2])
    size = CountingList([3])
    cells = [CountingList([0, 1, 2])]
    assert _count(axu_sparse.swap_remove, 0, item, loc, size, cells) == SPARSE_COSTS["A"]["remove"] == 9
    assert list(cells[0]) == [2, 1, 0]
    act, pos = CountingList(range(4)), CountingList(range(4))
    assert _count(axu_sparse.deactivate, 1, pos, act, 4) == SPARSE_COSTS["A"]["header"] == 6
    act, size4 = CountingList(range(4)), CountingList([3, 2, 1, 0])
    trail_item, trail_size = CountingList([0] * 4), CountingList([0] * 4)
    assert _count(axu_sparse.save_pair, 1, act, size4, trail_item, trail_size) == SPARSE_COSTS["A"]["save"] == 4
    assert _count(axu_sparse.restore_pair, 1, trail_item, trail_size, size4) == SPARSE_COSTS["A"]["restore"] == 3


def test_access_formulas_from_hand_set_counters():
    class Events:
        removed, rows, headers, lengths_read = 10, 4, 3, 5
        choose_active, choose_primary, saved_pairs, restored_pairs = 6, 5, 2, 1

    # A: 10·14 + 4·2 + 3·8 + 5·2 = 182; B: 10·10 + 4·2 + 3·6 + 5·1 = 131
    assert links_accesses(Events, "A") == 182 and links_accesses(Events, "B") == 131
    # A: 10·9 + 4 + 3·6 + 6 + 5 + 2·4 + 1·3 = 134; B: 10·8 + 4 + 18 + 6 + 5 + 2·3 + 1·2 = 121
    assert sparse_accesses(Events, "A") == 134 and sparse_accesses(Events, "B") == 121


def test_model_b_constants_are_the_ones_in_the_readme_table():
    assert LINKS_COSTS["B"] == {"unlink": 5, "relink": 5, "row_cover": 1, "row_uncover": 1, "header_unlink": 3,
                                "header_relink": 3, "length_read": 1}
    assert SPARSE_COSTS["B"] == {"remove": 8, "row": 1, "header": 6, "choose_active": 1, "choose_primary": 1,
                                 "save": 3, "restore": 2}
