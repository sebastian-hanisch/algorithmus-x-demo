"""Eigenschaften, die ohne bekanntes Ergebnis gelten müssen: Umstellen, zusätzliche Optionen, Zählidentität, Zufalls-Seed."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from axu_aufgaben import make_puzzle, mix_run, mixed_problem
from axu_core import Problem, solve
from axu_instanzen import shuffled_items, shuffled_options
from axu_rng import SplitMix64
from conftest import random_problem

ROOT = Path(__file__).resolve().parent.parent
SMALL = [random_problem(seed) for seed in range(60)] + [make_puzzle(k).problem for k in ("hand", "p24", "p35", "dom44", "q6")]


def _content(problem, solution):
    """Eine Lösung als Menge von Item-Namens-Mengen: unabhängig von Nummern."""
    return frozenset(frozenset(problem.items[i] for i in problem.options[o]) for o in solution)


def _solutions(problem):
    return sorted(sorted(sorted(part) for part in _content(problem, s)) for s in solve(problem, store_limit=None).found)


def test_shuffling_options_keeps_node_count_and_solutions():
    for k, p in enumerate(SMALL):
        q = shuffled_options(p, SplitMix64(1000 + k))
        a, b = solve(p), solve(q)
        assert (a.nodes, a.dead_ends, a.forced, a.branchings, a.solutions) == (
            b.nodes, b.dead_ends, b.forced, b.branchings, b.solutions), k
        assert _solutions(p) == _solutions(q), k


def test_renumbering_items_keeps_the_solutions_but_not_always_the_node_count():
    changed = 0
    for k, p in enumerate(SMALL + [make_puzzle("q8").problem]):
        q = shuffled_items(p, SplitMix64(2000 + k))
        assert _solutions(p) == _solutions(q), k
        changed += solve(p).nodes != solve(q).nodes
    assert changed > 0


def test_an_extra_option_never_removes_a_solution():
    for k, p in enumerate(SMALL):
        rng = SplitMix64(3000 + k)
        extra = tuple(sorted({rng.below(p.n_primary)} | {rng.below(p.n_items)}))
        q = Problem(p.items, p.n_primary, p.options + (extra,))
        before = {frozenset(s) for s in solve(p, store_limit=None).found}
        after = {frozenset(s) for s in solve(q, store_limit=None).found}
        assert before <= after, k


def test_states_equal_nodes_plus_one_and_the_sum_of_the_cases():
    for p in SMALL:
        for rule in ("smallest", "first"):
            r = solve(p, rule=rule)
            assert r.states == r.nodes + 1 == r.dead_ends + r.forced + r.branchings + r.solutions


def test_first_only_never_needs_more_nodes_than_the_full_search():
    for p in SMALL:
        full, first = solve(p), solve(p, first_only=True)
        assert first.nodes <= full.nodes and first.solutions == min(full.solutions, 1)
        if full.solutions:
            assert first.nodes == full.first_solution_nodes


def test_same_seed_gives_the_same_mix():
    p = make_puzzle("q8").problem
    for mode in ("options", "items"):
        assert mixed_problem(p, mode, 7) == mixed_problem(p, mode, 7)
        assert mixed_problem(p, mode, 7) != mixed_problem(p, mode, 8)
    with pytest.raises(ValueError):
        mixed_problem(p, "beides", 7)


@pytest.mark.parametrize("mode", ["options", "items"])
def test_mix_run_is_independent_of_the_hash_seed(mode):
    """Dasselbe Ergebnis in zwei Prozessen mit verschiedenem PYTHONHASHSEED."""
    code = (f"import json, axu_aufgaben as T; print(json.dumps([T.mix_run(T.make_puzzle('q8').problem, '{mode}', s) "
            "for s in (1, 2, 3)]))")
    outputs = []
    for hash_seed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": hash_seed, "PYTHONIOENCODING": "utf-8"}
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True,
                                stdin=subprocess.DEVNULL, timeout=120)
        outputs.append(json.loads(result.stdout))
    assert outputs[0] == outputs[1] == [mix_run(make_puzzle("q8").problem, mode, s) for s in (1, 2, 3)]
