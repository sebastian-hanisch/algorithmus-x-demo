"""Gemeinsame Fixtures und eine zweite, unabhängige Fassung der Suche auf Python-Mengen (nur für die Tests).

Die Mini-Instanz ist die Handmatrix (DEMO-PLAYBOOK §1b): Items A bis F, Optionen O1 = {A,B}, O2 = {A,C}, O3 = {A,D},
O4 = {A,E}, O5 = {B,C}, O6 = {D,F}, O7 = {E,F}. Im Code ab 0 nummeriert: O1 = Option 0, A = Item 0."""

import sys
from itertools import combinations
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from axu_core import Problem  # noqa: E402
from axu_instanzen import handmatrix  # noqa: E402
from axu_rng import SplitMix64  # noqa: E402


@pytest.fixture
def hand() -> Problem:
    return handmatrix().problem


# ------------------------------------------------------------------------------------------- unabhängige Referenzen

def brute_force(problem: Problem):
    """Alle Teilmengen der Optionen: (Zahl konfliktfreier, Menge der exakten Überdeckungen als frozensets). Ohne Bitmasken."""
    free, covers = 0, set()
    for k in range(problem.n_options + 1):
        for selection in combinations(range(problem.n_options), k):
            used = [i for o in selection for i in problem.options[o]]
            if len(used) != len(set(used)):
                continue
            free += 1
            if set(range(problem.n_primary)) <= set(used):
                covers.add(frozenset(selection))
    return free, covers


def set_search(problem: Problem, rule: str = "smallest"):
    """Algorithmus X auf Mengen, ohne den Kern: Knoten, Fälle, Lösungen und Aushängungen (je zugedecktes Item j in der
    Restmenge S: 1 für das Item plus len(o) - 1 für jede Option o aus S mit j)."""
    stats = dict(nodes=0, dead=0, forced=0, branch=0, updates=0)
    solutions = []
    chosen = []

    def cover(j, remaining):
        stats["updates"] += 1 + sum(len(problem.options[o]) - 1 for o in remaining if j in problem.options[o])
        return [o for o in remaining if j not in problem.options[o]]

    def visit(open_items, remaining):
        if not open_items:
            solutions.append(frozenset(chosen))
            return
        lists = {i: [o for o in remaining if i in problem.options[o]] for i in open_items}
        item = min(open_items, key=lambda i: (len(lists[i]), i) if rule == "smallest" else (0, i))
        options = lists[item]
        stats["dead" if not options else "forced" if len(options) == 1 else "branch"] += 1
        if not options:
            return
        without_item = cover(item, remaining)
        for o in options:
            stats["nodes"] += 1
            rest = without_item
            for j in problem.options[o]:
                if j != item:
                    rest = cover(j, rest)
            chosen.append(o)
            visit([i for i in open_items if i not in problem.options[o]], rest)
            chosen.pop()

    visit(list(range(problem.n_primary)), list(range(problem.n_options)))
    return stats, solutions


def random_problem(seed: int, max_items: int = 8, max_options: int = 11) -> Problem:
    """Kleine Zufallsaufgabe mit primären und sekundären Items; jede Option hat mindestens ein primäres."""
    rng = SplitMix64(seed)
    n_items = 3 + rng.below(max_items - 2)
    n_primary = 1 + rng.below(n_items)
    options = []
    for _ in range(1 + rng.below(max_options)):
        option = {i for i in range(n_items) if rng.below(3) == 0} or {rng.below(n_items)}
        if not any(i < n_primary for i in option):
            option.add(rng.below(n_primary))
        options.append(tuple(sorted(option)))
    return Problem(tuple(f"i{i}" for i in range(n_items)), n_primary, tuple(options))
