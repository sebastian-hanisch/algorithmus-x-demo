"""Randfälle: keine Items, Item ohne Option, doppelte Option, nur sekundäre Items, winzige Bretter, Budget 0."""

import pytest

import axu_links
import axu_mengen
import axu_sparse
from axu_core import DEAD, SOLUTION, Problem, make_problem, solve, trace
from axu_instanzen import domino, queens
from axu_leiter import count_conflict_free

VERSIONS = [(axu_links.LinksMatrix, axu_links.search), (axu_mengen.SetMatrix, axu_mengen.search),
            (axu_sparse.SparseMatrix, axu_sparse.search)]


def test_no_items_means_the_empty_selection_is_the_only_solution():
    p = Problem((), 0, ())
    r = solve(p, store_limit=None)
    assert r.solutions == 1 and r.nodes == 0 and r.found == ((),)
    assert [f.kind for f in trace(p).frames] == [SOLUTION]
    assert count_conflict_free(p) == 1


def test_item_without_option_is_a_dead_end_at_once():
    p = make_problem(("a",))
    r = solve(p)
    assert (r.solutions, r.nodes, r.dead_ends) == (0, 0, 1)
    assert trace(p).frames[0].kind == DEAD


def test_two_equal_options_count_as_two_solutions():
    p = make_problem(("a",), (), (("a",), ("a",)))
    r = solve(p)
    assert (r.solutions, r.nodes) == (2, 2)


def test_three_pairs_on_three_items_have_no_cover():
    p = make_problem(("a", "b", "c"), (), (("a", "b"), ("b", "c"), ("a", "c")))
    r = solve(p)
    assert (r.solutions, r.nodes) == (0, 2)


def test_only_secondary_items_give_the_empty_solution():
    p = make_problem((), ("x",), ())
    assert solve(p).solutions == 1 and count_conflict_free(p) == 1


def test_option_without_primary_item_is_rejected():
    with pytest.raises(ValueError):
        make_problem(("a",), ("x",), (("x",),))


@pytest.mark.parametrize("rows, cols, solutions", [(1, 1, 0), (1, 2, 1), (2, 2, 2), (3, 3, 0), (1, 4, 1)])
def test_tiny_domino_boards(rows, cols, solutions):
    assert solve(domino(rows, cols).problem).solutions == solutions


@pytest.mark.parametrize("n, solutions", [(1, 1), (2, 0), (3, 0)])
def test_tiny_queens(n, solutions):
    assert solve(queens(n).problem).solutions == solutions


@pytest.mark.parametrize("matrix_class, search", VERSIONS)
def test_edge_cases_in_all_versions(matrix_class, search):
    for p in (make_problem(("a",)), make_problem(("a",), (), (("a",),)), make_problem(("a",), (), (("a",), ("a",))),
              make_problem(("a", "b"), (), (("a",),)), make_problem(("a",), ("x",), (("a", "x"),)), Problem((), 0, ())):
        core = solve(p)
        r = search(matrix_class(p))
        assert (r.nodes, r.solutions, r.dead_ends) == (core.nodes, core.solutions, core.dead_ends)


def test_node_budget_zero():
    r = solve(domino(2, 2).problem, node_budget=0)
    assert r.aborted and r.nodes == 0 and r.states == 1


@pytest.mark.parametrize("matrix_class, search", VERSIONS)
def test_node_budget_in_all_versions(matrix_class, search):
    r = search(matrix_class(domino(4, 4).problem), node_budget=5)
    assert r.aborted and r.nodes == 5
