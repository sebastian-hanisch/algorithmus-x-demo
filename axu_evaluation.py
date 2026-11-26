"""Verdikte als reine Funktionen (Art, Text) aus gerechneten Werten, dazu die Zahlformate. Die App ruft `getattr(st, Art)(Text)`.

Jede Zahl im Verdikt kommt aus den Argumenten; eine Aufgabe ohne Wirkung meldet keine Wirkung."""

from __future__ import annotations

import axu_constants as C

NUMBER_WORDS = {1: "eine", 2: "zwei", 3: "drei", 4: "vier", 5: "fünf", 6: "sechs", 7: "sieben", 8: "acht"}


def fmt_int(n: int) -> str:
    """Ganzzahl mit Leerzeichen als Tausendertrenner."""
    return f"{n:,}".replace(",", " ")


def fmt_dec(x: float, places: int = 2) -> str:
    return f"{x:.{places}f}".replace(".", ",")


def fmt_pct(share: float, places: int = 1) -> str:
    return f"{fmt_dec(100 * share, places)} %"


def fmt_big(n: int) -> str:
    """Große Zahlen: bis 21 Stellen ausgeschrieben, darüber als Stellenzahl."""
    digits = len(str(n))
    return fmt_int(n) if digits <= 21 else f"eine Zahl mit {digits} Stellen"


def plural(n: int, one: str, many: str) -> str:
    return f"{fmt_int(n)} {one if n == 1 else many}"


# ------------------------------------------------------------------------------------------------ Experiment 1: von Hand

def verdict_hand(nodes: int, states: int, dead_ends: int, forced: int, branchings: int, solutions: int,
                 checked: int, check_matches: bool, check_kind: str) -> tuple[str, str]:
    """`check_kind`: "subsets" (alle Teilmengen) oder "pieces" (je Teil eine Legung)."""
    text = (f"**{plural(nodes, 'Knoten', 'Knoten')}, {plural(states, 'Zustand', 'Zustände')}:** "
            f"{plural(dead_ends, 'Sackgasse', 'Sackgassen')}, {fmt_int(forced)} erzwungen, "
            f"{plural(branchings, 'Verzweigung', 'Verzweigungen')}, {plural(solutions, 'Lösung', 'Lösungen')}. ")
    what = (f"das Prüfen aller {fmt_int(checked)} Teilmengen" if check_kind == "subsets"
            else f"das Durchprobieren aller {fmt_int(checked)} Auswahlen mit je einer Legung pro Teil")
    if not check_matches:
        return "error", text + f"Die Lösungen weichen von denen ab, die {what} findet."
    if solutions == 0:
        return "info", text + f"Auch {what} findet keine Lösung."
    same = ("Die Lösung ist dieselbe, die" if solutions == 1
            else f"Die {NUMBER_WORDS.get(solutions, fmt_int(solutions))} Lösungen sind dieselben, die")
    return "success", text + f"{same} {what} findet."


# ------------------------------------------------------------------------------------------------ Experiment 2: Leiter

def verdict_ladder(conflict_free: int, fixed_states: int, smallest_states: int) -> tuple[str, str]:
    """Alle drei Zahlen zählen Auswahlen samt der leeren."""
    text = (f"Von **{fmt_big(conflict_free)}** konfliktfreien Auswahlen sieht die Suche mit der Standardregel "
            f"**{fmt_int(smallest_states)}** an, jede höchstens einmal. ")
    if fixed_states < conflict_free:
        text += f"Schon über ein Item in fester Folge zu verzweigen, lässt nur {fmt_int(fixed_states)} übrig; "
    else:
        text += f"Über ein Item in fester Folge zu verzweigen, sieht hier alle {fmt_int(fixed_states)} an; "
    if smallest_states < fixed_states:
        return "success", text + f"die kleinste Liste spart darauf noch das {fmt_dec(fixed_states / smallest_states)}-Fache."
    if smallest_states == fixed_states:
        return "info", text + "die kleinste Liste sieht hier genauso viele an: Auf dieser Aufgabe bringt sie nichts."
    return "info", text + f"die kleinste Liste sieht hier **mehr** an ({fmt_int(smallest_states)} statt {fmt_int(fixed_states)})."


# ------------------------------------------------------------------------------------------------- Experiment 3: Fälle

def verdict_cases(cases: dict, is_domino: bool, v_fixed: bool, survey: dict | None = None) -> tuple[str, str]:
    if cases["first_only"]:
        if not cases["solutions"]:
            return "warning", f"Keine Lösung: die Suche endet nach {plural(cases['nodes'], 'Knoten', 'Knoten')}."
        dead = (f"unterwegs {plural(cases['dead_ends'], 'Sackgasse', 'Sackgassen')}" if cases["dead_ends"]
                else "ohne eine einzige Sackgasse")
        return "success", f"Die erste Lösung steht nach **{plural(cases['nodes'], 'Knoten', 'Knoten')}** fest, {dead}."
    note = " (V-Teil auf eine Lage festgelegt)" if v_fixed else ""
    text = (f"{fmt_int(cases['options'])} Optionen, **{fmt_int(cases['nodes'])} Knoten**, "
            f"{plural(cases['solutions'], 'Lösung', 'Lösungen')}{note}. ")
    if cases["dead_ends"] == 0:
        text += "Keine einzige Sackgasse."
        if is_domino and survey:
            if survey["with_dead_end"] == 0:
                text += (f" Auf {fmt_int(survey['boards'])} gemessenen vollen Domino-Rechtecken bis {survey['max_cells']} Felder "
                         "gab es mit der spaltenweisen Nummerierung dieser Demo keine (gemessen, nicht bewiesen). Das hängt an der "
                         "Nummerierung: Mit umnummerierten Feldern können Sackgassen auftreten.")
            else:
                text += (f" Von {fmt_int(survey['boards'])} gemessenen vollen Domino-Rechtecken bis {survey['max_cells']} Felder "
                         f"hatten {fmt_int(survey['with_dead_end'])} mit der spaltenweisen Nummerierung dieser Demo mindestens eine.")
    else:
        text += (f"**{fmt_int(cases['dead_ends'])} von {fmt_int(cases['states'])} Zuständen sind Sackgassen** "
                 f"({fmt_pct(cases['dead_ends'] / cases['states'])}).")
    return ("success" if cases["solutions"] else "warning"), text


# --------------------------------------------------------------------------------------------- Experiment 4: Umstellen

def _span(values: list[int]) -> str:
    low, high = min(values), max(values)
    return fmt_int(low) if low == high else f"{fmt_int(low)} bis {fmt_int(high)}"


def verdict_mix(mode: str, dist: dict) -> tuple[str, str]:
    """`dist`: die Verteilung über die vorgerechneten Zufalls-Seeds (siehe `axu_aufgaben.mix_distribution`)."""
    runs = len(dist["nodes"])
    basis, basis_first = dist["basis_nodes"], dist["basis_first"]
    same = sum(1 for n in dist["nodes"] if n == basis)
    firsts_unchanged = all(f == basis_first for f in dist["first"])
    if dist["same_solution_count"] != runs:
        return "error", "In mindestens einem Lauf hat sich die Zahl der Lösungen geändert."
    first_text = (f"bis zur ersten Lösung immer {fmt_int(basis_first)} Knoten" if firsts_unchanged
                  else f"bis zur ersten Lösung {_span(dist['first'])} Knoten (ohne Umstellen {fmt_int(basis_first)})")
    if mode == "options":
        if same == runs:
            text = f"**Optionen mischen:** in {same} von {runs} Läufen {fmt_int(basis)} Knoten wie ohne Mischen, {first_text}."
            if firsts_unchanged:
                return "info", text + " Das Mischen ändert hier nichts."
            return "success", text + " Die Knotenzahl der vollständigen Suche ändert sich nicht, die erste Lösung kommt früher oder später."
        return "error", f"Optionen mischen: nur in {same} von {runs} Läufen {fmt_int(basis)} Knoten."
    different = runs - same
    if different == 0:
        text = f"**Items umnummerieren:** in {runs} von {runs} Läufen {fmt_int(basis)} Knoten wie vorher, {first_text}."
        return "info", text + " Die Knotenzahl der vollständigen Suche ändert sich hier nicht."
    return "success", (f"**Items umnummerieren:** {_span(dist['nodes'])} Knoten, in {different} von {runs} Läufen anders als vorher "
                       f"({fmt_int(basis)}); {first_text}. Die Knotenzahl gilt nur zusammen mit der Item-Folge.")


# ----------------------------------------------------------------------------------------------- Experiment 5: Zählfalle

def verdict_count_trap(solutions: int, class_sizes: list[int]) -> tuple[str, str]:
    classes = len(class_sizes)
    if solutions != sum(class_sizes):
        return "error", "Die Klassen decken nicht alle Lösungen ab."
    if solutions == 0:
        return "info", "Keine Lösung, nichts zu zählen."
    if solutions == classes:
        return "info", f"Hier sind alle {fmt_int(solutions)} Lösungen auch bis auf Drehen und Spiegeln verschieden."
    if classes == 1:
        word = NUMBER_WORDS.get(solutions, fmt_int(solutions))
        middle = f"es ist **eine Pflasterung in {word} Lagen**"
    else:
        middle = f"bis auf Drehen und Spiegeln sind es **{fmt_int(classes)} Pflasterungen**"
    return "warning", (f"Algorithmus X meldet **{fmt_int(solutions)} Lösungen**; {middle}. Die Suche merkt das nicht. "
                       "Jede Lösungszahl braucht den Zusatz „alle“ oder „bis auf Symmetrie“.")


# ------------------------------------------------------------------------------------------- Experiment 6: Zurücknehmen

def access_ratios(comparison: dict) -> dict:
    """Sparse Sets geteilt durch Links, je Zählmodell."""
    links, sparse = comparison["links"]["accesses"], comparison["sparse"]["accesses"]
    return {m: sparse[m] / links[m] for m in links}


def verdict_dlx(comparison: dict) -> tuple[str, str]:
    links, mengen, sparse = (comparison[v] for v in C.VERSIONS)
    if not (links["nodes"] == mengen["nodes"] == sparse["nodes"] and links["updates"] == mengen["updates"] == sparse["updates"]
            and links["solutions"] == mengen["solutions"] == sparse["solutions"]):
        return "error", "Die drei Fassungen liefern verschiedene Knoten, Aushängungen oder Lösungen."
    ratios = access_ratios(comparison)
    ratio_a, ratio_b = ratios["A"], ratios["B"]
    links_text = "Die Links schreiben kein Sicherungsprotokoll"
    if links["order_restored"]:
        links_text += " und stellen die alte Reihenfolge her"
    sparse_text = (f"Sparse Sets schreiben {fmt_int(sparse['protocol_values'])} Sicherungswerte" if sparse["protocol_values"]
                   else "Sparse Sets schreiben hier keinen Sicherungswert")
    text = (f"**Alle drei Fassungen: {fmt_int(links['nodes'])} Knoten und {fmt_int(links['updates'])} Aushängungen.** "
            f"{links_text}; {sparse_text} und brauchen in Modell A {fmt_dec(ratio_a)}-mal, in Modell B "
            f"{fmt_dec(ratio_b)}-mal so viele Zellzugriffe wie die Links. ")
    if (ratio_a < 1) != (ratio_b < 1):
        return "info", text + "Welche der beiden weniger Zellen anfasst, entscheidet hier das Zählmodell."
    if ratio_a < 1 and ratio_b < 1:
        return "success", text + "In beiden Modellen fassen hier die Sparse Sets weniger Zellen an."
    if ratio_a > 1 and ratio_b > 1:
        return "success", text + "In beiden Modellen fassen hier die Links weniger Zellen an."
    return "info", text + "In mindestens einem Modell fassen beide gleich viele Zellen an."
