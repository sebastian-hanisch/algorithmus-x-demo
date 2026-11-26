"""Jede Einheit des Kerns an der Handmatrix von Hand gerechnet (DEMO-PLAYBOOK §1b). Optionen und Items ab 0 nummeriert."""

import ast
import sys
from pathlib import Path

import pytest

from axu_core import (BRANCH, DEAD, FORCED, SOLUTION, Problem, Step, apply_option, bits, build_masks, candidates, choose_item,
                      choose_smallest, classify, is_exact_cover, is_solved, make_problem, root_state, solve, trace, trace_steps)

ROOT = Path(__file__).resolve().parent.parent
A, B, C, D, E, F = range(6)
O1, O2, O3, O4, O5, O6, O7 = range(7)


def test_build_masks_lists_and_conflicts(hand):
    m = build_masks(hand)
    assert bits(m.lists[B]) == (O1, O5)
    assert bits(m.conflicts[O1]) == (O1, O2, O3, O4, O5)          # alle mit A oder B, sie selbst eingeschlossen
    assert bits(m.covers[O1]) == (A, B) and bits(m.primary) == (A, B, C, D, E, F)


def test_choose_item_follows_the_standard_rule(hand):
    m = build_masks(hand)
    root = root_state(m)
    assert choose_item(m, root) == (B, 2)                          # A hat Länge 4, B bis F je 2: kleinste Nummer
    assert choose_item(m, apply_option(m, root, O1)) == (C, 0)
    assert choose_item(m, apply_option(m, root, O5)) == (A, 2)


def test_choose_first_takes_the_lowest_open_item_whatever_its_length(hand):
    m = build_masks(hand)
    assert choose_item(m, root_state(m), "first") == (A, 4)


def test_candidates_in_number_order_and_apply_option(hand):
    m = build_masks(hand)
    after_o5 = apply_option(m, root_state(m), O5)
    assert candidates(m, after_o5, A) == (O3, O4)
    after_o1 = apply_option(m, root_state(m), O1)
    assert bits(after_o1.active) == (O6, O7) and bits(after_o1.covered) == (A, B)
    assert not is_solved(m, after_o1)


def test_apply_option_leaves_the_old_state_unchanged(hand):
    m = build_masks(hand)
    root = root_state(m)
    apply_option(m, root, O1)
    assert root == root_state(m)                                   # Zurücknehmen = den alten Zustand wieder benutzen


def test_classify():
    assert [classify(k) for k in (0, 1, 2, 7)] == [DEAD, FORCED, BRANCH, BRANCH]
    with pytest.raises(ValueError):
        classify(-1)


def test_solve_counts_the_hand_matrix(hand):
    r = solve(hand, store_limit=None)
    assert (r.nodes, r.states, r.dead_ends, r.forced, r.branchings, r.solutions) == (6, 7, 1, 2, 2, 2)
    assert r.found == ((O3, O5, O7), (O4, O5, O6)) and r.first_solution_nodes == 4 and r.max_depth == 3
    assert not r.aborted
    assert r.share(DEAD) == pytest.approx(1 / 7)


def test_fixed_item_order_gives_eight_nodes(hand):
    r = solve(hand, rule="first")
    assert (r.nodes, r.dead_ends, r.forced, r.branchings, r.solutions) == (8, 2, 4, 1, 2)


def test_trace_records_the_seven_states(hand):
    record = trace(hand)
    assert not record.truncated
    assert [(f.depth, f.item, f.length, f.kind) for f in record.frames] == [
        (0, B, 2, BRANCH), (1, C, 0, DEAD), (1, A, 2, BRANCH), (2, E, 1, FORCED), (3, None, None, SOLUTION),
        (2, D, 1, FORCED), (3, None, None, SOLUTION)]
    assert record.frames[0].options == (O1, O5) and record.frames[2].options == (O3, O4)
    assert [f.chosen for f in record.frames][-1] == (O5, O4, O6)


def test_trace_steps_are_the_hand_table(hand):
    """Die Tabelle zum Nachrechnen: sechs gesetzte Optionen und eine Sackgasse."""
    assert trace_steps(trace(hand)) == (
        Step(0, B, 2, BRANCH, O1), Step(1, C, 0, DEAD, None), Step(0, B, 2, BRANCH, O5), Step(1, A, 2, BRANCH, O3),
        Step(2, E, 1, FORCED, O7), Step(1, A, 2, BRANCH, O4), Step(2, D, 1, FORCED, O6))


def test_trace_frame_limit(hand):
    record = trace(hand, max_frames=3)
    assert record.truncated and len(record.frames) == 3


def test_node_budget_stops_and_keeps_states_equal_nodes_plus_one(hand):
    r = solve(hand, node_budget=3)
    assert r.aborted and r.nodes == 3 and r.states == 4
    assert not solve(hand, node_budget=6).aborted                   # genau so viele wie gebraucht: nicht abgebrochen


def test_first_only(hand):
    r = solve(hand, first_only=True, store_limit=None)
    assert r.nodes == 4 and r.solutions == 1 and r.found == ((O3, O5, O7),) and not r.aborted


def test_store_limit(hand):
    assert solve(hand).found == ()
    assert len(solve(hand, store_limit=1).found) == 1


def test_selectable_items_fall_back_when_none_is_open(hand):
    """Nur über A wählen: danach ist A zu, und die Regel wählt unter allen offenen primären Items; keine Lösung geht verloren."""
    r = solve(hand, branch_items=[A], store_limit=None)
    assert sorted(r.found) == [(O3, O5, O7), (O4, O5, O6)]
    m = build_masks(hand)
    assert choose_item(m, root_state(m), "smallest", branch_mask=1 << A) == (A, 4)
    assert choose_item(m, apply_option(m, root_state(m), O1), "smallest", branch_mask=1 << A) == (C, 0)


def test_selectable_items_change_the_tree_but_not_the_solutions(hand):
    r = solve(hand, branch_items=[A, D], store_limit=None)
    assert r.nodes != solve(hand).nodes and sorted(r.found) == [(O3, O5, O7), (O4, O5, O6)]


def test_custom_rule_can_be_passed_in(hand):
    def largest(masks, state, allowed):
        items = bits(allowed)
        best = max(items, key=lambda i: ((masks.lists[i] & state.active).bit_count(), -i))
        return best, (masks.lists[best] & state.active).bit_count()

    r = solve(hand, rule=largest, store_limit=None)
    assert sorted(r.found) == [(O3, O5, O7), (O4, O5, O6)]
    assert r.nodes != solve(hand).nodes


def test_choose_item_refuses_a_solved_state(hand):
    m = build_masks(hand)
    state = root_state(m)
    for o in (O3, O5, O7):
        state = apply_option(m, state, o)
    with pytest.raises(ValueError):
        choose_item(m, state, choose_smallest)


def test_is_exact_cover_counts_occurrences(hand):
    assert is_exact_cover(hand, (O3, O5, O7))
    assert not is_exact_cover(hand, (O3, O5))                      # E und F fehlen
    assert not is_exact_cover(hand, (O1, O5, O7))                  # B doppelt
    assert not is_exact_cover(hand, (O3, O5, O7, O7))


def test_secondary_items_at_most_once():
    p = make_problem(("a", "b"), ("x",), (("a", "x"), ("b", "x"), ("b",)))
    assert solve(p, store_limit=None).found == ((0, 2),)
    assert is_exact_cover(p, (0, 2)) and not is_exact_cover(p, (0, 1))


@pytest.mark.parametrize("items, n_primary, options", [
    (("a", "a"), 2, ()),                      # doppelter Name
    (("a",), 2, ()),                          # zu viele primäre
    (("a", "x"), 1, ((1,),)),                 # Option ohne primäres Item
    (("a",), 1, ((0, 0),)),                   # Item doppelt in einer Option
    (("a",), 1, ((1,),)),                     # unbekanntes Item
])
def test_problem_rejects_bad_input(items, n_primary, options):
    with pytest.raises(ValueError):
        Problem(items, n_primary, options)


CORE_MODULES = ("axu_core", "axu_instanzen", "axu_leiter", "axu_symmetrie", "axu_rng", "axu_links")


@pytest.mark.parametrize("module", CORE_MODULES)
def test_core_modules_import_only_the_standard_library_and_each_other(module):
    """Diese Module sollen sich unverändert in andere Projekte kopieren lassen."""
    tree = ast.parse((ROOT / f"{module}.py").read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names.append(node.module.split(".")[0])
    outside = [n for n in names if n not in sys.stdlib_module_names and n not in CORE_MODULES and n != "__future__"]
    assert not outside, outside
