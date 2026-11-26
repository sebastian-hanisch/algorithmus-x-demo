"""Orakel: die Suche, die Leiter und die drei Fassungen gegen unabhängige Rechenwege (Aufzählung aller Teilmengen, eine
zweite Suche auf Mengen, Kreuzprodukt der Legungen, Profil-Rechnung für Domino) und gegen veröffentlichte Zahlen."""

import pytest

import axu_links
import axu_mengen
import axu_sparse
from axu_aufgaben import enumeration_check, make_puzzle, solution_picture
from axu_core import solve, trace
from axu_instanzen import domino, pentomino, queens, renumber_items
from axu_leiter import count_conflict_free
from axu_symmetrie import symmetry_classes
from conftest import brute_force, random_problem, set_search

SEEDS = range(300)


def _small(seed):
    return random_problem(seed)


def test_oracle_solutions_and_conflict_free_against_all_subsets():
    with_solution = 0
    for seed in SEEDS:
        p = _small(seed)
        free, covers = brute_force(p)
        assert count_conflict_free(p) == free, seed
        for rule in ("smallest", "first"):
            r = solve(p, rule=rule, store_limit=None)
            assert {frozenset(s) for s in r.found} == covers and r.solutions == len(covers), (seed, rule)
        with_solution += bool(covers)
    assert with_solution > 80                                        # die Zufallsaufgaben sind nicht fast alle unlösbar


def test_oracle_counts_against_a_second_search_on_sets():
    for seed in SEEDS:
        p = _small(seed)
        for rule in ("smallest", "first"):
            stats, solutions = set_search(p, rule)
            r = solve(p, rule=rule)
            assert (r.nodes, r.dead_ends, r.forced, r.branchings, r.solutions) == (
                stats["nodes"], stats["dead"], stats["forced"], stats["branch"], len(solutions)), (seed, rule)


def test_oracle_selectable_items_never_lose_solutions():
    for seed in range(150):
        p = _small(seed)
        expected = brute_force(p)[1]
        for items in ([0], list(range(0, p.n_primary, 2)), []):
            r = solve(p, branch_items=items, store_limit=None)
            assert {frozenset(s) for s in r.found} == expected, (seed, items)


def test_oracle_every_visited_selection_is_conflict_free_and_visited_once():
    problems = [_small(seed) for seed in range(100)] + [make_puzzle(k).problem for k in ("hand", "p24", "p35", "dom44", "q6")]
    for p in problems:
        record = trace(p, max_frames=100_000)
        seen = [frozenset(f.chosen) for f in record.frames]
        assert len(seen) == len(set(seen)) == solve(p).nodes + 1
        for selection in seen:
            used = [i for o in selection for i in p.options[o]]
            assert len(used) == len(set(used))


@pytest.mark.parametrize("version", ["links", "mengen", "sparse"])
def test_oracle_three_versions_against_core_and_set_search(version):
    """Gleiche Knoten, Fälle und Lösungen wie der Kern, und die Aushängungen wie allein aus Mengen berechnet."""
    module, cls = {"links": (axu_links, "LinksMatrix"), "mengen": (axu_mengen, "SetMatrix"),
                   "sparse": (axu_sparse, "SparseMatrix")}[version]
    problems = [_small(seed) for seed in SEEDS] + [make_puzzle(k).problem for k in ("hand", "p24", "p35", "dom44", "q6", "q8")]
    for p in problems:
        stats, solutions = set_search(p)
        matrix = getattr(module, cls)(p)
        r = module.search(matrix)
        core = solve(p)
        assert (r.nodes, r.dead_ends, r.forced, r.branchings, r.solutions) == (
            core.nodes, core.dead_ends, core.forced, core.branchings, core.solutions)
        assert matrix.updates == stats["updates"] and r.solutions == len(solutions)
        first = module.search(getattr(module, cls)(p), first_only=True)
        if solutions:
            assert frozenset(first.found[0]) in set(solutions)
        else:
            assert not first.found


def test_oracle_sparse_with_position_tie_finds_all_solutions():
    for seed in range(150):
        p = _small(seed)
        expected = brute_force(p)[1]
        matrix = axu_sparse.SparseMatrix(p)
        assert axu_sparse.search(matrix, tie="position").solutions == len(expected)


@pytest.mark.parametrize("key, checked", [("p24", 768), ("p35", 3072), ("hand", 128)])
def test_oracle_tilings_and_hand_matrix_by_enumeration(key, checked):
    count, expected = enumeration_check(key)
    assert count == checked
    assert {frozenset(s) for s in solve(make_puzzle(key).problem, store_limit=None).found} == expected


def _domino_by_profile(rows: int, cols: int) -> int:
    """Dominopflasterungen spaltenweise über das Profil der in die nächste Spalte ragenden Steine."""
    def fill(column_mask, row, next_mask):
        if row == rows:
            yield next_mask
            return
        if column_mask >> row & 1:
            yield from fill(column_mask, row + 1, next_mask)
            return
        yield from fill(column_mask, row + 1, next_mask | 1 << row)             # waagrecht
        if row + 1 < rows and not column_mask >> (row + 1) & 1:
            yield from fill(column_mask, row + 2, next_mask)                    # senkrecht

    ways = {0: 1}
    for _ in range(cols):
        new = {}
        for mask, number in ways.items():
            for next_mask in fill(mask, 0, 0):
                new[next_mask] = new.get(next_mask, 0) + number
        ways = new
    return ways.get(0, 0)


@pytest.mark.parametrize("rows, cols", [(2, 3), (3, 4), (4, 4), (4, 6), (5, 6), (6, 6), (6, 7)])
def test_oracle_domino_counts_against_profile_counting(rows, cols):
    assert solve(domino(rows, cols).problem).solutions == _domino_by_profile(rows, cols)


def test_literature_domino_squares():
    """OEIS A004003: 2×2 = 2, 4×4 = 36, 6×6 = 6728."""
    assert [solve(domino(n, n).problem).solutions for n in (2, 4, 6)] == [2, 36, 6728]


def test_literature_queens():
    """OEIS A000170 (n = 1 bis 11)."""
    assert [solve(queens(n).problem).solutions for n in range(1, 12)] == [1, 0, 0, 2, 10, 4, 40, 92, 352, 724, 2680]


def test_literature_pentomino_3x20():
    """Zwei Pflasterungen bis auf Drehen und Spiegeln, acht insgesamt (Knuth, TAOCP-Vorabheft zu Dancing Links)."""
    puzzle = pentomino(3, 20, fix_v=False)
    r = solve(puzzle.problem, store_limit=None)
    assert r.solutions == 8
    assert len(symmetry_classes([solution_picture(puzzle, s) for s in r.found])) == 2
    assert solve(pentomino(3, 20).problem).solutions == 2


def _organ_pipe(n):
    """Reihen und Spalten abwechselnd, von der Mitte nach außen (Knuths „Orgelpfeifen“-Folge)."""
    middle, order = n // 2, []
    for d in range(n):
        for k in (middle + d, middle - 1 - d):
            if 0 <= k < n and k not in order:
                order.append(k)
    return [x for i in order for x in (i, n + i)]


@pytest.mark.parametrize("n, nodes_with_root, solutions", [(4, 13, 2), (6, 93, 4), (8, 1049, 92), (12, 211716, 14200)])
def test_literature_knuth_organ_pipe_node_counts(n, nodes_with_root, solutions):
    """Knuth, „Dancing Links“ (2000): Knotenzahlen samt Wurzel für n Damen mit dieser Item-Folge."""
    p = queens(n).problem
    q = renumber_items(p, _organ_pipe(n) + list(range(2 * n, p.n_items)))
    r = solve(q)
    assert (r.states, r.solutions) == (nodes_with_root, solutions)


@pytest.mark.parametrize("n, states", [(6, 153), (8, 2057), (10, 35539)])
def test_fixed_order_equals_row_by_row_backtracking(n, states):
    """Feste Item-Folge bei den Damen ist reihenweises Backtracking; dieselben Zahlen nennt die README der Demo
    knuth-schaetzer-demo (anderer Code)."""
    assert solve(queens(n).problem, rule="first").states == states
