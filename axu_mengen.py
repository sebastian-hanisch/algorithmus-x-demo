"""Gegner 1 der Dancing Links: je Item eine Menge seiner Optionen, die inkrementell geführt wird (nur Standardbibliothek).

Zudecken: die Menge des Items herausnehmen und **aufbewahren** (nicht kopieren), ihre Optionen aus den Mengen der anderen Items
entfernen. Zurücknehmen: die aufbewahrte Menge durchlaufen, wieder eintragen und selbst zurückgeben. Auch diese Fassung schreibt
für die Rücknahme keine Werte (die kleine Menge der offenen primären Items bildet sie je Knoten neu); die Reihenfolge der
Optionen entsteht erst durch Sortieren.

Gleiche Suche wie `axu_core.solve` mit der Standardregel; die Aushängungen zählen wie bei `axu_links`."""

from __future__ import annotations

from axu_core import Counter, Problem, Result, Stop


class SetMatrix:
    def __init__(self, problem: Problem):
        self.problem = problem
        self.sets: dict[int, set[int]] = {i: set() for i in range(problem.n_items)}
        for o, items in enumerate(problem.options):
            for i in items:
                self.sets[i].add(o)
        self.aside: list[tuple[int, set[int]]] = []   # aufbewahrte Mengen (nur für die Anzeige; der Stapel der Suche)
        self.removed = 0
        self.headers = 0
        self.sorted_elements = 0                       # Optionen, die für die Nummernfolge sortiert wurden

    @property
    def updates(self) -> int:
        return self.removed + self.headers

    def cover(self, i: int) -> set[int]:
        """Item i zudecken; gibt die aufbewahrte Menge zurück."""
        taken = self.sets.pop(i)
        self.aside.append((i, taken))
        self.headers += 1
        for o in taken:
            for k in self.problem.options[o]:
                if k != i:
                    self.sets[k].remove(o)
                    self.removed += 1
        return taken

    def uncover(self, i: int, taken: set[int]) -> None:
        for o in taken:
            for k in self.problem.options[o]:
                if k != i:
                    self.sets[k].add(o)
        self.sets[i] = taken
        self.aside.pop()

    def lists(self) -> dict[int, tuple[int, ...]]:
        """Je nicht zugedecktes Item seine Optionen (sortiert: eine Menge hat keine eigene Reihenfolge)."""
        return {i: tuple(sorted(s)) for i, s in sorted(self.sets.items())}

    def choose(self, open_primary) -> int:
        return min(open_primary, key=lambda i: (len(self.sets[i]), i))


def search(matrix: SetMatrix, first_only: bool = False, node_budget: int | None = None, observer=None) -> Result:
    problem = matrix.problem
    counter = Counter(node_budget, first_only, 0 if not first_only else 1)
    chosen: list[int] = []
    note = observer or (lambda *_: None)

    def visit(open_primary: frozenset) -> None:
        if not open_primary:
            counter.solution(chosen)
            return
        c = matrix.choose(open_primary)
        counter.state(len(matrix.sets[c]))
        if not matrix.sets[c]:
            return
        options = sorted(matrix.sets[c])
        matrix.sorted_elements += len(options)
        taken_c = matrix.cover(c)
        note("cover", c)
        for o in options:
            counter.node(len(chosen) + 1)
            chosen.append(o)
            note("set", o)
            stack = []
            for j in problem.options[o]:
                if j != c:
                    stack.append((j, matrix.cover(j)))
                    note("cover", j)
            note("covered", o)
            visit(open_primary - set(problem.options[o]))
            for j, taken in reversed(stack):
                matrix.uncover(j, taken)
                note("uncover", j)
            chosen.pop()
            note("unset", o)
        matrix.uncover(c, taken_c)
        note("uncover", c)

    try:
        visit(frozenset(range(problem.n_primary)))
    except Stop:
        pass
    return counter.result()
