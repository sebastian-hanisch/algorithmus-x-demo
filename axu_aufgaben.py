"""Aufgaben der App nach Schlüssel und die Läufe, die sowohl die App als auch `tools/axu_make_tables.py` benutzen."""

from __future__ import annotations

from itertools import combinations, product

import axu_constants as C
import axu_instanzen as I
import axu_links
import axu_mengen
import axu_sparse
from axu_core import Problem, is_exact_cover, solve
from axu_leiter import count_conflict_free
from axu_rng import SplitMix64
from axu_symmetrie import picture
from axu_zugriffe import MODELS, links_accesses, sparse_accesses


def make_puzzle(key: str) -> I.Puzzle:
    if key == "hand":
        return I.handmatrix()
    if key == "p24":
        return I.polyomino(2, 4, I.SHAPES_2X4)
    if key == "p35":
        return I.polyomino(3, 5, I.SHAPES_3X5)
    if key.startswith("dom"):
        return I.domino(int(key[3]), int(key[4]))
    if key.startswith("q"):
        return I.queens(int(key[1:]))
    if key == "p320frei":
        return I.pentomino(3, 20, fix_v=False)
    pento = {"p320": (3, 20), "p415": (4, 15), "p512": (5, 12), "p610": (6, 10)}
    return I.pentomino(*pento[key])


def solution_picture(puzzle: I.Puzzle, solution) -> tuple:
    """Das Bild einer Pflasterung aus ihren Options-Nummern (nur Polyomino-Aufgaben)."""
    return picture(puzzle.rows, puzzle.cols, [(puzzle.option_piece(o), puzzle.option_cells(o)) for o in solution])


# ---------------------------------------------------------------------------------------------- Experiment 1: Gegenprobe

def enumeration_check(key: str) -> tuple[int, set]:
    """Zweiter Weg ohne Suche: Handmatrix = alle Teilmengen, Pflasterung = je Teil eine Legung (ganzes Kreuzprodukt).
    Gibt (Zahl geprüfter Auswahlen, Menge der Lösungen als frozensets von Optionsnummern)."""
    puzzle = make_puzzle(key)
    problem = puzzle.problem
    found = set()
    if puzzle.kind == "matrix":
        checked = 0
        for k in range(problem.n_options + 1):
            for selection in combinations(range(problem.n_options), k):
                checked += 1
                if is_exact_cover(problem, selection):
                    found.add(frozenset(selection))
        return checked, found
    if puzzle.kind != "polyomino":
        raise ValueError("die Gegenprobe durch Aufzählen gibt es für die Handmatrix und die kleinen Pflasterungen")
    by_piece: dict[str, list[int]] = {name: [] for name in puzzle.pieces}
    for o in range(problem.n_options):
        by_piece[puzzle.option_piece(o)].append(o)
    checked = 0
    for choice in product(*(by_piece[name] for name in puzzle.pieces)):
        checked += 1
        cells = [cell for o in choice for cell in puzzle.option_cells(o)]
        if len(cells) == puzzle.rows * puzzle.cols and len(set(cells)) == len(cells):
            found.add(frozenset(choice))
    return checked, found


# ------------------------------------------------------------------------------------------------ Experiment 2: Leiter

def ladder(key: str) -> dict:
    """Die Leiter in einer Zähleinheit (Auswahlen samt der leeren): konfliktfrei, feste Item-Folge, Standardregel, Lösungen."""
    problem = make_puzzle(key).problem
    fixed = solve(problem, rule="first")
    smallest = solve(problem)
    return {"options": problem.n_options, "conflict_free": count_conflict_free(problem), "fixed_states": fixed.states,
            "smallest_states": smallest.states, "solutions": smallest.solutions}


# ------------------------------------------------------------------------------------------------ Experiment 3: Fälle

def cases(key: str, first_only: bool = False) -> dict:
    puzzle = make_puzzle(key)
    r = solve(puzzle.problem, first_only=first_only, store_limit=C.E3_SHOWN_SOLUTIONS)
    return {"items": puzzle.problem.n_items, "options": puzzle.problem.n_options, "nodes": r.nodes, "solutions": r.solutions,
            "dead_ends": r.dead_ends, "forced": r.forced, "branchings": r.branchings, "states": r.states,
            "first_only": first_only, "found": [list(s) for s in r.found]}


def domino_rectangles() -> list[tuple[int, int]]:
    """Alle vollen Rechtecke der Untersuchung, beide Ausrichtungen."""
    boards = set()
    for a in range(2, 7):
        for b in range(a, C.DOMINO_SURVEY_MAX_CELLS // 2 + 1):
            if a * b % 2 == 0 and a * b <= C.DOMINO_SURVEY_MAX_CELLS:
                boards.update({(a, b), (b, a)})
    return sorted(boards)


def domino_survey() -> dict:
    boards = domino_rectangles()
    with_dead_end = sum(1 for r, c in boards if solve(I.domino(r, c).problem).dead_ends)
    return {"boards": len(boards), "with_dead_end": with_dead_end, "max_cells": C.DOMINO_SURVEY_MAX_CELLS}


def long_side_run() -> dict:
    """3×20 (V in einer Lage), feste Item-Folge, Felder zeilenweise nummeriert (lange Seite zuerst), mit Knotenbudget."""
    puzzle = I.pentomino(3, 20, numbering="rows")
    r = solve(puzzle.problem, rule="first", node_budget=C.LONG_SIDE_BUDGET)
    return {"budget": C.LONG_SIDE_BUDGET, "nodes": r.nodes, "aborted": r.aborted, "solutions": r.solutions}


# ------------------------------------------------------------------------------------------- Experiment 4: Umstellen

def mixed_problem(problem: Problem, mode: str, seed: int) -> Problem:
    rng = SplitMix64(seed)
    if mode == "options":
        return I.shuffled_options(problem, rng)
    if mode == "items":
        return I.shuffled_items(problem, rng)
    raise ValueError(f"unbekannte Art {mode}")


def mix_run(problem: Problem, mode: str, seed: int) -> dict:
    """Ein Lauf: Knoten der vollständigen Suche und Knoten bis zur ersten Lösung nach der Umstellung."""
    mixed = mixed_problem(problem, mode, seed)
    full = solve(mixed)
    first = solve(mixed, first_only=True)
    return {"nodes": full.nodes, "solutions": full.solutions, "first": first.first_solution_nodes}


def mix_distribution(key: str, mode: str, seeds=C.MIX_SEEDS) -> dict:
    problem = make_puzzle(key).problem
    basis_full, basis_first = solve(problem), solve(problem, first_only=True)
    runs = [mix_run(problem, mode, seed) for seed in seeds]
    return {"seeds": [seeds[0], seeds[-1]], "basis_nodes": basis_full.nodes, "basis_first": basis_first.first_solution_nodes,
            "basis_solutions": basis_full.solutions, "nodes": [r["nodes"] for r in runs], "first": [r["first"] for r in runs],
            "same_solution_count": sum(1 for r in runs if r["solutions"] == basis_full.solutions)}


# ------------------------------------------------------------------------------------------ Experiment 6: Zurücknehmen

def _lists_as_sets(lists: dict) -> dict:
    return {i: frozenset(options) for i, options in lists.items()}


def dlx_run(key: str, version: str) -> dict:
    """Vollständige Suche und Suche nach der ersten Lösung in einer der drei Fassungen, mit allen Zählern."""
    problem = make_puzzle(key).problem
    modules = {"links": (axu_links.LinksMatrix, axu_links.search), "mengen": (axu_mengen.SetMatrix, axu_mengen.search),
               "sparse": (axu_sparse.SparseMatrix, axu_sparse.search)}
    matrix_class, search = modules[version]
    matrix = matrix_class(problem)
    before = matrix.lists()
    sizes = list(matrix.size) if version == "sparse" else None
    r = search(matrix)
    if version == "sparse":
        # Zum Vergleich der Reihenfolge die Wurzel wiederherstellen: alle Items aktiv, alle Längen wie am Anfang.
        matrix.size[:] = sizes
        matrix.na, matrix.open_primary = problem.n_items, problem.n_primary
    after = matrix.lists()
    first = search(matrix_class(problem), first_only=True)
    out = {"nodes": r.nodes, "solutions": r.solutions, "updates": matrix.updates, "first_nodes": first.first_solution_nodes,
           "sets_restored": _lists_as_sets(after) == _lists_as_sets(before), "order_restored": None if version == "mengen" else after == before,
           "protocol_values": 0, "protocol_peak": 0, "references_kept": 0, "accesses": None}
    if version == "links":
        out["accesses"] = {m: links_accesses(matrix, m) for m in MODELS}
    elif version == "mengen":
        out["references_kept"] = matrix.headers      # je zugedecktes Item ein Verweis auf die aufbewahrte Menge
    else:
        out["protocol_values"], out["protocol_peak"] = matrix.protocol_values, matrix.protocol_peak
        out["accesses"] = {m: sparse_accesses(matrix, m) for m in MODELS}
    return out


def dlx_comparison(key: str) -> dict:
    return {version: dlx_run(key, version) for version in C.VERSIONS}


def sparse_position_tie(key: str) -> int:
    """Knoten der vollständigen Suche mit Sparse Sets, wenn bei gleicher Länge das erste Item im Feld gewinnt."""
    matrix = axu_sparse.SparseMatrix(make_puzzle(key).problem)
    return axu_sparse.search(matrix, tie="position").nodes
