"""Gegner 2 der Dancing Links: Sparse Sets, je Item ein Feld seiner Optionen mit gültiger Länge (nur Standardbibliothek).

Die Idee, Algorithmus X bzw. C so zu führen, beschreibt Knuth unter dem Namen „Dancing Cells“ (Vorabheft 7A); diese Fassung
ist eine eigene, nicht sein Programm.
Löschen = mit dem letzten gültigen Eintrag tauschen und die Länge um 1 senken. Zurücknehmen = gemerkte Längen zurückschreiben.
Gesichert wird je Verzweigung mit mindestens zwei Optionen einmal die Länge jedes aktiven Items; vor der zweiten und jeder
weiteren Option wird zurückgeschrieben. Nach der letzten Option stellt die Elternebene wieder her, erzwungene Züge kosten
deshalb keine Sicherung. Die Mengen kommen vollständig zurück, ihre Reihenfolge nicht.

Optionen werden in Lagenfolge probiert (so, wie sie im Feld stehen), außer `option_order="number"`. Bei gleicher Länge wählt
`tie="number"` die kleinste Item-Nummer (dann entsteht derselbe Suchbaum wie in `axu_core.solve`), `tie="position"` das erste
Item im Feld der aktiven Items."""

from __future__ import annotations

from axu_core import Counter, Problem, Result, Stop


def swap_remove(x, item, loc, size, cells) -> None:
    """Eintrag x aus dem Feld seines Items: mit dem letzten gültigen tauschen, Länge um 1 senken."""
    k = item[x]
    j = loc[x]
    s = size[k] - 1
    field_k = cells[k]
    y = field_k[s]
    field_k[j] = y
    field_k[s] = x
    loc[y] = j
    loc[x] = s
    size[k] = s


def deactivate(c, pos, act, na) -> int:
    """Item c aus dem aktiven Teil des Item-Felds tauschen; gibt die neue Zahl aktiver Items zurück."""
    j = pos[c]
    na -= 1
    q = act[na]
    act[j] = q
    act[na] = c
    pos[q] = j
    pos[c] = na
    return na


def save_pair(j, act, size, trail_item, trail_size) -> None:
    """Das Paar (Item, Länge) des j-ten aktiven Items ins Sicherungsprotokoll schreiben."""
    i = act[j]
    s = size[i]
    trail_item[j] = i
    trail_size[j] = s


def restore_pair(j, trail_item, trail_size, size) -> None:
    i = trail_item[j]
    s = trail_size[j]
    size[i] = s


class SparseMatrix:
    def __init__(self, problem: Problem):
        self.problem = problem
        self.node_item: list[int] = []
        self.node_option: list[int] = []
        self.option_nodes: list[list[int]] = []
        for o, items in enumerate(problem.options):
            nodes = []
            for i in items:
                nodes.append(len(self.node_item))
                self.node_item.append(i)
                self.node_option.append(o)
            self.option_nodes.append(nodes)
        self.cells: list[list[int]] = [[] for _ in range(problem.n_items)]
        self.loc = [0] * len(self.node_item)
        for x, i in enumerate(self.node_item):
            self.loc[x] = len(self.cells[i])
            self.cells[i].append(x)
        self.size = [len(c) for c in self.cells]
        self.act = list(range(problem.n_items))
        self.pos = list(range(problem.n_items))
        self.na = problem.n_items
        self.open_primary = problem.n_primary
        self.removed = 0
        self.rows = 0
        self.headers = 0
        self.choose_active = 0       # beim Wählen angesehene aktive Items
        self.choose_primary = 0      # davon primäre, deren Länge gelesen wird
        self.saved_pairs = 0
        self.restored_pairs = 0
        self.protocol_values = 0     # für die Rücknahme geschriebene Werte (zwei je Paar)
        self.protocol_peak = 0

    @property
    def updates(self) -> int:
        return self.removed + self.headers

    def is_active(self, i: int) -> bool:
        return self.pos[i] < self.na

    def cover(self, c: int) -> None:
        self.na = deactivate(c, self.pos, self.act, self.na)
        if c < self.problem.n_primary:
            self.open_primary -= 1
        self.headers += 1
        field_c = self.cells[c]
        for t in range(self.size[c]):
            x = field_c[t]
            self.rows += 1
            for y in self.option_nodes[self.node_option[x]]:
                if y != x:
                    swap_remove(y, self.node_item, self.loc, self.size, self.cells)
                    self.removed += 1

    def save(self):
        """Sichert die Länge jedes aktiven Items; gibt das Sicherungspaket zurück."""
        trail_item = [0] * self.na
        trail_size = [0] * self.na
        for j in range(self.na):
            save_pair(j, self.act, self.size, trail_item, trail_size)
        self.saved_pairs += self.na
        self.protocol_values += 2 * self.na
        return self.na, self.open_primary, trail_item, trail_size

    def restore(self, saved) -> None:
        na, open_primary, trail_item, trail_size = saved
        self.na, self.open_primary = na, open_primary
        for j in range(na):
            restore_pair(j, trail_item, trail_size, self.size)
        self.restored_pairs += na

    def list_of(self, i: int) -> tuple[int, ...]:
        """Die gültigen Optionen im Feld von Item i, in Lagenfolge."""
        return tuple(self.node_option[x] for x in self.cells[i][:self.size[i]])

    def lists(self) -> dict[int, tuple[int, ...]]:
        return {i: self.list_of(i) for i in range(self.problem.n_items)}

    def active_items(self) -> tuple[int, ...]:
        return tuple(self.act[:self.na])

    def choose(self, tie: str = "number") -> int:
        best, best_size = -1, None
        for j in range(self.na):
            i = self.act[j]
            self.choose_active += 1
            if i < self.problem.n_primary:
                self.choose_primary += 1
                s = self.size[i]
                if best_size is None or s < best_size or (tie == "number" and s == best_size and i < best):
                    best, best_size = i, s
        return best


def search(matrix: SparseMatrix, first_only: bool = False, node_budget: int | None = None, observer=None,
           tie: str = "number", option_order: str = "position") -> Result:
    if tie not in ("number", "position") or option_order not in ("number", "position"):
        raise ValueError("tie und option_order sind 'number' oder 'position'")
    counter = Counter(node_budget, first_only, 0 if not first_only else 1)
    chosen: list[int] = []
    note = observer or (lambda *_: None)
    in_protocol = 0

    def visit() -> None:
        nonlocal in_protocol
        if matrix.open_primary == 0:
            counter.solution(chosen)
            return
        c = matrix.choose(tie)
        counter.state(matrix.size[c])
        if not matrix.size[c]:
            return
        matrix.cover(c)
        note("cover", c)
        entries = matrix.cells[c][:matrix.size[c]]
        if option_order == "number":
            entries = sorted(entries, key=lambda x: matrix.node_option[x])
        saved = None
        if len(entries) > 1:
            saved = matrix.save()
            in_protocol += 2 * saved[0]
            matrix.protocol_peak = max(matrix.protocol_peak, in_protocol)
        for n, x in enumerate(entries):
            if n:
                matrix.restore(saved)
                note("restore", c)
            o = matrix.node_option[x]
            counter.node(len(chosen) + 1)
            chosen.append(o)
            note("set", o)
            for y in matrix.option_nodes[o]:
                if y != x:
                    matrix.cover(matrix.node_item[y])
                    note("cover", matrix.node_item[y])
            note("covered", o)
            visit()
            chosen.pop()
            note("unset", o)
        if saved is not None:
            in_protocol -= 2 * saved[0]

    try:
        visit()
    except Stop:
        pass
    return counter.result()
