"""Die Zahlen aus der README (und aus den App-Texten), nachgerechnet. Alle Werte sind ganzzahlige Zählungen oder daraus
gebildete Verhältnisse; Zeiten stehen in keinem Test.

Nur über `tools/axu_make_tables.py --check` (hier zu lang): die konfliktfreien Auswahlen bei 10 Damen, der Abbruch bei
zeilenweiser Nummerierung nach 20 Mio. Knoten, die Zähler für 5×12 und 6×10 und die vollständigen 100-Läufe-Verteilungen."""

import importlib.util
import json
import re
import statistics
from itertools import combinations, permutations
from pathlib import Path

import pytest

import axu_aufgaben as T
import axu_constants as C
import axu_links
import axu_sparse
from axu_core import Problem, solve
from axu_instanzen import PENTOMINOES, pentomino, polyomino, renumber_items
from axu_leiter import count_conflict_free
from conftest import brute_force

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
TABLES = json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))

# Aufgabe -> (Optionen, konfliktfrei, feste Item-Folge, Standardregel, Lösungen); None = Zeile nur in der App
LEITER = {
    "hand": (7, 20, 9, 7, 2), "p24": (28, 129, 22, 18, 4), "p35": (44, 93, 18, 16, 4),
    "dom23": (7, 22, 9, 9, 3), "dom34": (17, 823, 41, 41, 11), "dom44": (24, 10012, 146, 133, 36),
    "dom46": (38, 1453535, 1179, 1061, 281), "dom56": (49, 65805403, 5251, 4537, 1183),
    "dom66": (60, 2989126727, 33094, 25695, 6728), "dom67": (71, 135658637925, 162091, 121306, 31529),
    "q4": (16, 87, 17, 17, 2), "q5": (25, 462, 54, 52, 10), "q6": (36, 2635, 153, 111, 4), "q7": (49, 16870, 552, 372, 40),
    "q8": (64, 118969, 2057, 1199, 92), "q9": (81, 915442, 8394, 4663, 352), "q10": (100, 7535369, 35539, 16448, 724),
    "p320": (1182, 14756386006736, 39047, 21803, 2),
}


def _values(key):
    return dict(zip(("options", "conflict_free", "fixed_states", "smallest_states", "solutions"), LEITER[key]))


def test_ladder_covers_every_task_of_experiment_2():
    assert set(LEITER) == set(C.E2_TASKS) and len(C.E2_TASKS) == 18


@pytest.mark.parametrize("key", [k for k in LEITER if k != "q10"])
def test_ladder_rows_recomputed(key):
    assert T.ladder(key) == _values(key)


def test_ladder_row_of_ten_queens_search_recomputed_and_conflict_free_frozen():
    assert TABLES["leiter"]["q10"] == _values("q10")
    p = T.make_puzzle("q10").problem
    assert (solve(p, rule="first").states, solve(p).states, solve(p).solutions) == (35539, 16448, 724)


def test_frozen_ladder_rows_match_the_table():
    assert TABLES["leiter"] == {k: _values(k) for k in C.E2_FROZEN}


def test_readme_ladder_table():
    for line in ("| Handmatrix | 7 | 20 | 9 | 7 | 2 |", "| 2×4 mit drei Teilen | 28 | 129 | 22 | 18 | 4 |",
                 "| 3×5 mit L, T, Y | 44 | 93 | 18 | 16 | 4 |", "| Domino 6×6 | 60 | 2 989 126 727 | 33 094 | 25 695 | 6 728 |",
                 "| 9 Damen | 81 | 915 442 | 8 394 | 4 663 | 352 |", "| 10 Damen | 100 | 7 535 369 | 35 539 | 16 448 | 724 |",
                 "| Pentomino 3×20, V in einer Lage | 1 182 | 14 756 386 006 736 | 39 047 | 21 803 | 2 |"):
        assert line in README
    for key, name in (("dom23", "Domino 2×3"), ("dom34", "Domino 3×4"), ("dom44", "Domino 4×4"), ("dom46", "Domino 4×6"),
                      ("q6", "6 Damen"), ("q8", "8 Damen")):
        cells = " | ".join(f"{v:,}".replace(",", " ") for v in LEITER[key])
        assert f"| {name} | {cells} |" in README, name


def test_smallest_list_gain_between_1_00_and_2_16_with_the_named_exceptions():
    ratios = {k: v[2] / v[3] for k, v in LEITER.items()}
    assert [k for k, r in ratios.items() if r == 1.0] == ["dom23", "dom34", "q4"]
    assert min(ratios.values()) == 1.0 and max(ratios, key=ratios.get) == "q10" and f"{max(ratios.values()):.2f}" == "2.16"


def test_the_step_to_the_fixed_order_is_larger_on_all_18_tasks():
    for key, (_, free, fixed, smallest, _) in LEITER.items():
        assert free / fixed > fixed / smallest, key


def test_share_of_conflict_free_selections():
    share = {k: 100 * v[3] / v[1] for k, v in LEITER.items()}
    assert f"{share['dom23']:.1f}" == "40.9" and f"{share['dom66']:.5f}" == "0.00086"
    assert f"{share['q4']:.1f}" == "19.5" and f"{share['q10']:.2f}" == "0.22"
    assert f"{share['p320']:.1e}" == "1.5e-07"


# ------------------------------------------------------------------------------------------------------------- Fälle

FAELLE = {  # Zustände, Sackgasse %, erzwungen %, Verzweigung %, Lösungen
    "dom66": (25695, "0.0", "47.6", "26.2", 6728), "q8": (1199, "21.2", "50.9", "20.3", 92),
    "q10": (16448, "24.4", "49.8", "21.4", 724), "p320": (21803, "70.6", "9.7", "19.7", 2),
    "p415": (380446, "68.4", "10.6", "20.9", 368), "p512": (871976, "66.6", "11.6", "21.7", 1010),
    "p610": (1625067, "65.6", "12.0", "22.3", 2339),
}


def _shares(c):
    return tuple(f"{100 * c[k] / c['states']:.1f}" for k in ("dead_ends", "forced", "branchings"))


@pytest.mark.parametrize("key", ["dom66", "q8", "q10", "p320", "p415"])
def test_cases_recomputed(key):
    c = T.cases(key)
    states, dead, forced, branch, solutions = FAELLE[key]
    assert (c["states"], c["solutions"]) == (states, solutions) and _shares(c) == (dead, forced, branch)
    if key == "p415":
        assert {k: v for k, v in c.items() if k != "found"} == TABLES["pento"]["p415"]


@pytest.mark.parametrize("key", ["p512", "p610"])
def test_cases_frozen(key):
    c = TABLES["pento"][key]
    states, dead, forced, branch, solutions = FAELLE[key]
    assert (c["states"], c["solutions"], c["nodes"]) == (states, solutions, states - 1) and _shares(c) == (dead, forced, branch)


def test_readme_case_table():
    names = {"dom66": "Domino 6×6", "q8": "8 Damen", "q10": "10 Damen", "p320": "Pentomino 3×20", "p415": "Pentomino 4×15",
             "p512": "Pentomino 5×12", "p610": "Pentomino 6×10"}
    for key, (states, dead, forced, branch, solutions) in FAELLE.items():
        dead_text = "0 %" if dead == "0.0" else dead.replace(".", ",") + " %"
        row = (f"| {names[key]} | {states:,} | {dead_text} | {forced.replace('.', ',')} % | {branch.replace('.', ',')} % "
               f"| {solutions:,} |")
        row = re.sub(r"(?<=\d),(?=\d{3}\b)", " ", row)
        assert row in README, row


def test_pentomino_option_counts_nodes_and_solutions():
    assert (TABLES["pento"]["p415"]["options"], TABLES["pento"]["p415"]["nodes"]) == (1618, 380445)
    assert TABLES["pento"]["p512"]["options"] == 1846 and TABLES["pento"]["p610"]["options"] == 1960
    c = T.cases("p320")
    assert (c["options"], c["nodes"], c["dead_ends"], c["solutions"]) == (1182, 21802, 15401, 2)


@pytest.mark.parametrize("key, nodes", [("p320", 2214), ("p415", 4892), ("p512", 6473), ("p610", 6904)])
def test_first_solution_on_the_four_rectangles(key, nodes):
    assert T.cases(key, first_only=True)["nodes"] == nodes


def test_domino_survey_has_85_boards_and_no_dead_end():
    assert T.domino_survey() == TABLES["domino"] == {"boards": 85, "with_dead_end": 0, "max_cells": 48}
    boards = T.domino_rectangles()
    assert all((r, c) in boards for r, c in ((2, 2), (2, 24), (24, 2), (6, 8), (8, 6)))
    assert all(r * c % 2 == 0 and r * c <= 48 and 2 <= min(r, c) <= 6 for r, c in boards)


def test_domino_dead_ends_depend_on_the_item_numbering():
    """Die 100 Umnummerierungen aus Experiment 4: auf dem 6×6 gibt es dann in 86 Läufen Sackgassen, bis zu 429."""
    problem = T.make_puzzle("dom66").problem
    assert solve(problem).dead_ends == 0
    dead = [solve(T.mixed_problem(problem, "items", seed)).dead_ends for seed in C.MIX_SEEDS]
    assert (len(dead), sum(1 for d in dead if d), max(dead)) == (100, 86, 429)
    assert "hat das 6×6 in 86 von 100 Läufen Sackgassen, bis zu 429" in README


def test_long_side_run_is_aborted_without_solution():
    assert TABLES["lange_seite"] == {"budget": 20_000_000, "nodes": 20_000_000, "aborted": True, "solutions": 0}
    # kleine Stichprobe desselben Laufs: auch nach 100 000 Knoten noch keine Lösung
    r = solve(pentomino(3, 20, numbering="rows").problem, rule="first", node_budget=100_000)
    assert r.aborted and r.solutions == 0


def test_small_boards_choice():
    assert (T.make_puzzle("p24").problem.n_options, solve(T.make_puzzle("p24").problem).nodes) == (28, 17)
    solvable = []
    triples = list(combinations(sorted(PENTOMINOES), 3))
    assert len(triples) == 220
    for names in triples:
        puzzle = polyomino(3, 5, {n: PENTOMINOES[n] for n in names})
        r = solve(puzzle.problem)
        if r.solutions:
            solvable.append((r.nodes, puzzle.problem.n_options, names))
    assert len(solvable) == 7
    assert [s[2] for s in solvable if s[0] == min(solvable)[0]] == [("L", "T", "Y")] and min(solvable)[0] == 15
    fewest = min(s[1] for s in solvable)
    assert fewest == 44 and {s[2] for s in solvable if s[1] == fewest} == {("L", "T", "Y"), ("L", "N", "V")}


def test_hand_matrix_numbers(hand):
    free, covers = brute_force(hand)
    assert free == 20 and count_conflict_free(hand) == 20 and 2 ** hand.n_options == 128
    assert covers == {frozenset({2, 4, 6}), frozenset({3, 4, 5})}
    r, f = solve(hand), solve(hand, rule="first")
    assert (r.nodes, r.states, r.dead_ends, r.forced, r.branchings, r.solutions) == (6, 7, 1, 2, 2, 2)
    assert (f.nodes, f.dead_ends, f.forced, f.branchings) == (8, 2, 4, 1)


def test_hand_matrix_all_5040_option_orders_and_720_item_orders(hand):
    first = set()
    for order in permutations(range(7)):
        q = Problem(hand.items, 6, tuple(hand.options[i] for i in order))
        assert solve(q).nodes == 6
        first.add(solve(q, first_only=True).nodes)
    assert first == {3, 4}
    assert {solve(renumber_items(hand, list(order))).nodes for order in permutations(range(6))} == {6}


# --------------------------------------------------------------------------------------------------------- Umstellen

def _mix(key, mode):
    return TABLES["mischen"][key][mode]


def test_mix_table_of_the_readme():
    assert C.MIX_SEEDS == tuple(range(2100, 2200))
    for key, basis in (("dom66", 25694), ("q8", 1198), ("p320", 21802)):
        options, items = _mix(key, "options"), _mix(key, "items")
        assert len(options["nodes"]) == len(items["nodes"]) == 100
        assert set(options["nodes"]) == {basis} and options["same_solution_count"] == items["same_solution_count"] == 100
        assert sum(n != basis for n in items["nodes"]) == 100
    assert set(_mix("dom66", "options")["first"]) == {18}
    q8 = _mix("q8", "options")
    assert (min(q8["first"]), max(q8["first"]), statistics.median(q8["first"]), q8["basis_first"]) == (8, 60, 12, 64)
    p = _mix("p320", "options")
    assert (min(p["first"]), max(p["first"]), statistics.median(p["first"]), p["basis_first"]) == (1469, 17457, 9295, 2214)
    assert sorted(p["first"])[50] == 9564                           # der in der README genannte obere mittlere Wert
    ranges = {key: (min(_mix(key, "items")["nodes"]), max(_mix(key, "items")["nodes"])) for key in ("dom66", "q8", "p320")}
    assert ranges == {"dom66": (25536, 27540), "q8": (913, 1156), "p320": (20134, 24337)}
    assert all(n < 1198 for n in _mix("q8", "items")["nodes"])


def test_no_run_changes_the_node_count_on_the_small_boards():
    for key in ("hand", "p24", "p35"):
        for mode in C.E4_MODES:
            assert set(_mix(key, mode)["nodes"]) == {_mix(key, mode)["basis_nodes"]}, (key, mode)


@pytest.mark.parametrize("key", C.E4_TASKS)
@pytest.mark.parametrize("mode", list(C.E4_MODES))
def test_mix_samples_recomputed(key, mode):
    """Vollständig nur bei den kleinen Aufgaben, sonst Stichproben aus den 100 Läufen (alles in `--check`)."""
    stored = _mix(key, mode)
    problem = T.make_puzzle(key).problem
    positions = range(100) if key in ("hand", "p24", "p35") else (0, 37, 99)
    for k in positions:
        run = T.mix_run(problem, mode, C.MIX_SEEDS[k])
        assert (run["nodes"], run["first"]) == (stored["nodes"][k], stored["first"][k]), k
    assert solve(problem).nodes == stored["basis_nodes"]
    assert solve(problem, first_only=True).nodes == stored["basis_first"]


# ------------------------------------------------------------------------------------------------- Zählfalle

def test_count_trap_numbers():
    from axu_symmetrie import symmetry_classes
    for key, solutions, classes in (("p24", 4, 1), ("p35", 4, 1), ("p320frei", 8, 2)):
        puzzle = T.make_puzzle(key)
        r = solve(puzzle.problem, store_limit=None)
        assert r.solutions == solutions
        assert len(symmetry_classes([T.solution_picture(puzzle, s) for s in r.found])) == classes
    assert solve(T.make_puzzle("p320").problem).solutions == 2


# ------------------------------------------------------------------------------------------------- Zurücknehmen

DLX = {  # Knoten, Aushängungen, Sicherungswerte, höchstens, Verhältnis A, B, Lage-Gleichstand, erste Lösung Links, Sparse
    "hand": (6, 22, 16, 16, "0.883", "1.099", 6, 4, 4),
    "q8": (1198, 21121, 15758, 370, "0.971", "1.179", 1102, 64, 36),
    "q10": (16447, 308947, 271320, 688, "1.015", "1.231", 14865, 29, 91),
    "dom66": (25694, 95296, 89250, 646, "0.942", "1.181", 26577, 18, 18),
    "p320": (21802, 7682880, 306376, 880, "0.665", "0.821", 21789, 2214, 1848),
}


def _check_dlx(key, comparison):
    nodes, updates, protocol, peak, ratio_a, ratio_b, _, first_links, first_sparse = DLX[key]
    for version in C.VERSIONS:
        assert (comparison[version]["nodes"], comparison[version]["updates"]) == (nodes, updates), version
    sparse, links = comparison["sparse"], comparison["links"]
    assert (sparse["protocol_values"], sparse["protocol_peak"]) == (protocol, peak)
    assert links["protocol_values"] == 0 and comparison["mengen"]["protocol_values"] == 0
    assert f"{sparse['accesses']['A'] / links['accesses']['A']:.3f}" == ratio_a
    assert f"{sparse['accesses']['B'] / links['accesses']['B']:.3f}" == ratio_b
    assert links["order_restored"] is True and sparse["order_restored"] is False and sparse["sets_restored"] is True
    assert (links["first_nodes"], comparison["mengen"]["first_nodes"], sparse["first_nodes"]) == (first_links, first_links,
                                                                                                first_sparse)


@pytest.mark.parametrize("key", ["hand", "q8", "q10", "dom66"])
def test_dlx_table_recomputed(key):
    _check_dlx(key, T.dlx_comparison(key))
    assert T.sparse_position_tie(key) == DLX[key][6] == TABLES["dlx"]["lage_gleichstand"][key]


def test_dlx_table_of_the_3x20_recomputed_and_equal_to_the_frozen_one():
    comparison = T.dlx_comparison("p320")
    assert comparison == TABLES["dlx"]["p320"]
    _check_dlx("p320", comparison)
    assert T.sparse_position_tie("p320") == DLX["p320"][6] == TABLES["dlx"]["lage_gleichstand"]["p320"]


def test_which_version_touches_fewer_cells():
    flips = [k for k, v in DLX.items() if float(v[4]) < 1 < float(v[5])]
    assert flips == ["hand", "q8", "dom66"]
    assert float(DLX["q10"][4]) > 1 and float(DLX["q10"][5]) > 1
    assert float(DLX["p320"][4]) < 1 and float(DLX["p320"][5]) < 1


def test_readme_dlx_table():
    names = {"hand": "Handmatrix", "q8": "8 Damen", "q10": "10 Damen", "dom66": "Domino 6×6", "p320": "Pentomino 3×20"}
    for key, (nodes, updates, protocol, peak, ratio_a, ratio_b, *_) in DLX.items():
        numbers = [f"{v:,}".replace(",", " ") for v in (nodes, updates, protocol, peak)]
        row = (f"| {names[key]} | {numbers[0]} | {numbers[1]} | {numbers[2]} / {numbers[3]} "
               f"| {ratio_a.replace('.', ',')} / {ratio_b.replace('.', ',')} |")
        assert row in README, row


def test_item_order_within_options_explains_the_earlier_3x20_values():
    """Mit den Items je Pentomino-Option nach (Zeile, Spalte) statt nach Nummer: 21 928 Knoten und erste Lösung nach 4 734;
    Knoten, Aushängungen und Sicherungswerte bei Gleichstand nach Nummer bleiben gleich."""
    puzzle = T.make_puzzle("p320")
    p = puzzle.problem
    options = tuple(tuple(sorted(o[:-1], key=lambda i: puzzle.cells[i])) + (o[-1],) for o in p.options)
    q = Problem(p.items, p.n_primary, options)
    assert axu_sparse.search(axu_sparse.SparseMatrix(q), tie="position").nodes == 21928
    assert axu_sparse.search(axu_sparse.SparseMatrix(q), first_only=True).first_solution_nodes == 4734
    matrix = axu_sparse.SparseMatrix(q)
    assert axu_sparse.search(matrix).nodes == 21802 and matrix.updates == 7682880 and matrix.protocol_values == 306376


def _organ_pipe(n):
    middle, order = n // 2, []
    for d in range(n):
        for k in (middle + d, middle - 1 - d):
            if 0 <= k < n and k not in order:
                order.append(k)
    return [x for i in order for x in (i, n + i)]


@pytest.mark.parametrize("n, without_corners, with_corners", [(4, 181, 195), (6, 1471, 1548), (8, 16488, 16968),
                                                              (12, 3554759, 3601634)])
def test_knuth_update_numbers_are_not_reached(n, without_corners, with_corners):
    """Knuth (2000) nennt 183, 1 497, 16 680 und 3 594 752 Updates; die Knotenzahlen stimmen, die Updates nicht."""
    base = T.make_puzzle(f"q{n}").problem
    uses = {}
    for option in base.options:
        for i in option[2:]:
            uses[i] = uses.get(i, 0) + 1
    keep = [i for i in range(2 * n, base.n_items) if uses.get(i, 0) > 1]
    new = {old: 2 * n + k for k, old in enumerate(keep)}
    trimmed = Problem(base.items[:2 * n] + tuple(base.items[i] for i in keep), 2 * n,
                      tuple(o[:2] + tuple(new[i] for i in o[2:] if i in new) for o in base.options))
    assert base.n_items - trimmed.n_items == 4
    results = []
    for p in (trimmed, base):
        q = renumber_items(p, _organ_pipe(n) + list(range(2 * n, p.n_items)))
        matrix = axu_links.LinksMatrix(q)
        results.append((axu_links.search(matrix).nodes + 1, matrix.updates))
    assert [r[1] for r in results] == [without_corners, with_corners]
    assert [r[0] for r in results] == [{4: 13, 6: 93, 8: 1049, 12: 211716}[n]] * 2


# ---------------------------------------------------------------------------------------------- README und Werkzeug

def test_readme_core_sentence_numbers():
    for text in ("25 695 von 2 989 126 727", "sind es 33 094", "das 1,00- bis 2,16-Fache", "nach 20 000 000 Knoten",
                 "auf den 18 Aufgaben", "**4 Lösungen für eine Pflasterung**", "**8 Lösungen, 2 bis auf Drehen und Spiegeln**",
                 "Auf 85 Brettern", "9 295", "21 789 und 1 848", "21 928 Knoten", "902 631 Knoten gegen 28 320 810"):
        assert text in README, text


def _tool():
    spec = importlib.util.spec_from_file_location("axu_make_tables", ROOT / "tools" / "axu_make_tables.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_table_tool_check_reports_agreement_and_deviation(capsys, monkeypatch, tmp_path):
    tool = _tool()
    assert tool.main(["--check", "--teil", "domino"]) == 0
    assert "0 Abweichungen" in capsys.readouterr().out
    wrong = tmp_path / "falsch.json"
    wrong.write_text(json.dumps({**TABLES, "domino": {"boards": 1}}), encoding="utf-8")
    monkeypatch.setattr(tool.C, "TABLES_PATH", wrong)
    assert tool.main(["--check", "--teil", "domino"]) == 1
    assert "WEICHT AB" in capsys.readouterr().out


def test_frozen_tables_have_all_parts():
    assert list(TABLES) == ["leiter", "pento", "lange_seite", "domino", "mischen", "dlx"]
    assert set(TABLES["mischen"]) == set(C.E4_TASKS) and set(TABLES["pento"]) == {"p415", "p512", "p610"}
