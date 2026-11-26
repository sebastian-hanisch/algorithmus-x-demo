"""Aufzeichnungen für die Anzeige: die Momente der drei Fassungen (Experiment 6, Handmatrix) und der Baum der Schritt-Ansicht."""

from __future__ import annotations

from dataclasses import dataclass

import axu_instanzen as I
import axu_links
import axu_mengen
import axu_sparse
from axu_core import Trace


@dataclass(frozen=True)
class Moment:
    """Ein Haltepunkt: Start, nach dem Zudecken einer gesetzten Option oder nach ihrer Rücknahme."""

    event: str            # "start", "covered" oder "unset"
    option: int | None
    restored: bool        # nach der Rücknahme: steht wieder der Stand vor der Option?
    snapshot: dict


def snapshot(version: str, matrix) -> dict:
    if version == "links":
        problem = matrix.problem
        nodes = []
        attached = set()
        for i in range(problem.n_items):
            x = matrix.down[i + 1]
            while x != i + 1:
                attached.add(x)
                x = matrix.down[x]

        def label(x):
            if x == axu_links.ROOT:
                return "Wurzel"
            if x <= problem.n_items:
                return f"Kopf {problem.items[x - 1]}"
            return f"{problem.items[matrix.item[x] - 1]}@O{matrix.option[x] + 1}"

        for x in range(problem.n_items + 1, len(matrix.up)):
            nodes.append((label(x), label(matrix.up[x]), label(matrix.down[x]), x in attached))
        return {"lists": matrix.lists(), "open": matrix.open_items(), "nodes": nodes}
    if version == "mengen":
        return {"lists": matrix.lists(), "aside": [(i, tuple(sorted(s))) for i, s in matrix.aside]}
    problem = matrix.problem
    cells = {i: tuple(matrix.node_option[x] for x in matrix.cells[i]) for i in range(problem.n_items)}
    return {"cells": cells, "size": {i: matrix.size[i] for i in range(problem.n_items)},
            "active": tuple(matrix.act[:matrix.na]), "inactive": tuple(matrix.act[matrix.na:])}


def record_moments(version: str, puzzle: I.Puzzle | None = None) -> tuple[Moment, ...]:
    """Start, dann je gesetzter Option der Stand nach dem Zudecken und nach der Rücknahme. Bei den Sparse Sets stellt die
    Rücknahme erst die nächste Option wieder her (durch Zurückschreiben der Längen); nach der letzten Option eines Zustands
    bleibt der Stand stehen, bis die Elternebene zurückschreibt (`restored` = False)."""
    puzzle = puzzle or I.handmatrix()
    matrix_class, search = {"links": (axu_links.LinksMatrix, axu_links.search),
                            "mengen": (axu_mengen.SetMatrix, axu_mengen.search),
                            "sparse": (axu_sparse.SparseMatrix, axu_sparse.search)}[version]
    matrix = matrix_class(puzzle.problem)
    moments = [Moment("start", None, True, snapshot(version, matrix))]
    pending: list[int] = []      # Optionen, deren Rücknahme bei den Sparse Sets noch auf das Zurückschreiben wartet

    def observe(event: str, number: int) -> None:
        if event == "covered":
            if pending:
                pending.clear()
            moments.append(Moment("covered", number, False, snapshot(version, matrix)))
        elif event == "unset":
            if version == "sparse":
                moments.append(Moment("unset", number, False, snapshot(version, matrix)))
                pending.append(len(moments) - 1)
            else:
                moments.append(Moment("unset", number, True, snapshot(version, matrix)))
        elif event == "restore" and pending:
            index = pending.pop()
            old = moments[index]
            moments[index] = Moment(old.event, old.option, True, snapshot(version, matrix))
            pending.clear()

    search(matrix, observer=observe)
    return tuple(moments)


# ------------------------------------------------------------------------------------------------------------------ Baum

def tree_layout(record: Trace) -> dict[int, tuple[float, int]]:
    """Koordinaten je Zustand: Blätter der Reihe nach nebeneinander, Eltern in der Mitte ihrer Kinder, Tiefe nach unten."""
    children: dict[int, list[int]] = {f.number: [] for f in record.frames}
    for f in record.frames:
        if f.parent is not None:
            children[f.parent].append(f.number)
    position: dict[int, tuple[float, int]] = {}
    next_leaf = 0

    def place(number: int) -> float:
        nonlocal next_leaf
        kids = children[number]
        if kids:
            xs = [place(k) for k in kids]
            x = (xs[0] + xs[-1]) / 2
        else:
            x = float(next_leaf)
            next_leaf += 1
        position[number] = (x, record.frames[number - 1].depth)
        return x

    if record.frames:
        place(1)
    return position
