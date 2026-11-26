"""Vergleichsgrößen für die Leiter: alle Teilmengen und alle konfliktfreien Auswahlen, gezählt ohne Algorithmus X.

Eine Auswahl ist eine Menge von Optionen; konfliktfrei heißt, keine zwei teilen ein Item (die leere Auswahl zählt mit).
Rechenweg: die Items in fester Folge; das kleinste noch nicht gesperrte Item bleibt entweder frei, oder eine Option belegt es,
deren kleinstes Item es ist. Gemerkt wird je Menge gesperrter Items. Das ist ein eigener Weg neben der Suche."""

from __future__ import annotations

from axu_core import Problem


def count_all_subsets(problem: Problem) -> int:
    """Alle Teilmengen der Optionen, 2 hoch m: eine Obergrenze, die auch kollidierende Auswahlen zählt."""
    return 2 ** problem.n_options


def count_conflict_free(problem: Problem, memo_limit: int | None = None) -> int:
    """Zahl der konfliktfreien Auswahlen. `memo_limit`: bricht mit MemoryError ab, wenn mehr Zustände gemerkt würden."""
    by_smallest = [[] for _ in range(problem.n_items)]
    for option in problem.options:
        mask = 0
        for i in option:
            mask |= 1 << i
        by_smallest[min(option)].append(mask)
    full = (1 << problem.n_items) - 1
    memo: dict[int, int] = {}

    def count(blocked: int) -> int:
        if blocked == full:
            return 1
        known = memo.get(blocked)
        if known is not None:
            return known
        i = (~blocked & (blocked + 1)).bit_length() - 1     # kleinstes nicht gesperrtes Item
        total = count(blocked | (1 << i))                   # das Item bleibt frei
        for mask in by_smallest[i]:
            if not mask & blocked:
                total += count(blocked | mask)              # eine Option belegt es als ihr kleinstes Item
        memo[blocked] = total
        if memo_limit is not None and len(memo) > memo_limit:
            raise MemoryError("zu viele gemerkte Zustände")
        return total

    return count(0)
