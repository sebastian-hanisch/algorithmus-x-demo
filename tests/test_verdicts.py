"""Verdikte an von Hand gesetzten Werten: jeder Zweig, jede Zahl im Text; eine Aufgabe ohne Wirkung meldet keine."""

import axu_evaluation as ev


def test_formats():
    assert ev.fmt_int(2989126727) == "2 989 126 727"
    assert ev.fmt_dec(1.2882) == "1,29" and ev.fmt_pct(0.70637) == "70,6 %"
    assert ev.fmt_big(10 ** 20) == "100 000 000 000 000 000 000" and ev.fmt_big(2 ** 1182) == "eine Zahl mit 356 Stellen"
    assert ev.plural(1, "Lösung", "Lösungen") == "1 Lösung" and ev.plural(0, "Lösung", "Lösungen") == "0 Lösungen"


def test_verdict_hand_subsets():
    kind, text = ev.verdict_hand(6, 7, 1, 2, 2, 2, 128, True, "subsets")
    assert kind == "success"
    assert text.startswith("**6 Knoten, 7 Zustände:** 1 Sackgasse, 2 erzwungen, 2 Verzweigungen, 2 Lösungen.")
    assert "Die zwei Lösungen sind dieselben, die das Prüfen aller 128 Teilmengen findet." in text


def test_verdict_hand_pieces_single_solution_and_none():
    kind, text = ev.verdict_hand(3, 4, 0, 2, 1, 1, 768, True, "pieces")
    assert "Die Lösung ist dieselbe, die das Durchprobieren aller 768 Auswahlen mit je einer Legung pro Teil findet." in text
    kind, text = ev.verdict_hand(2, 3, 2, 0, 1, 0, 8, True, "subsets")
    assert kind == "info" and "findet keine Lösung" in text and "2 Sackgassen" in text


def test_verdict_hand_mismatch_is_an_error():
    assert ev.verdict_hand(6, 7, 1, 2, 2, 2, 128, False, "subsets")[0] == "error"


def test_verdict_ladder_gain():
    kind, text = ev.verdict_ladder(2989126727, 33094, 25695)
    assert kind == "success"
    assert "Von **2 989 126 727** konfliktfreien Auswahlen" in text and "**25 695** an" in text
    assert "lässt nur 33 094 übrig" in text and "das 1,29-Fache" in text


def test_verdict_ladder_without_effect_says_so():
    kind, text = ev.verdict_ladder(823, 41, 41)
    assert kind == "info" and "bringt sie nichts" in text and "Fache" not in text


def test_verdict_ladder_worse_and_no_pruning_by_fixed_order():
    kind, text = ev.verdict_ladder(100, 50, 60)
    assert kind == "info" and "**mehr**" in text and "(60 statt 50)" in text
    assert "sieht hier alle 5 an" in ev.verdict_ladder(5, 5, 5)[1]


def _cases(**kw):
    base = dict(items=72, options=1182, nodes=21802, solutions=2, dead_ends=15401, forced=2106, branchings=4294,
                states=21803, first_only=False)
    return {**base, **kw}


def test_verdict_cases_with_dead_ends():
    kind, text = ev.verdict_cases(_cases(), False, True)
    assert kind == "success"
    assert "1 182 Optionen, **21 802 Knoten**, 2 Lösungen (V-Teil auf eine Lage festgelegt)." in text
    assert "**15 401 von 21 803 Zuständen sind Sackgassen** (70,6 %)." in text


def test_verdict_cases_domino_without_dead_end_mentions_the_survey():
    survey = {"boards": 85, "with_dead_end": 0, "max_cells": 48}
    kind, text = ev.verdict_cases(_cases(dead_ends=0, options=60, nodes=25694, solutions=6728), True, False, survey)
    assert "Keine einzige Sackgasse." in text and ("Auf 85 gemessenen vollen Domino-Rechtecken bis 48 Felder gab es mit der "
                                                   "spaltenweisen Nummerierung dieser Demo keine") in text
    assert "Das hängt an der Nummerierung" in text
    assert "V-Teil" not in text
    text = ev.verdict_cases(_cases(dead_ends=0), True, False, {**survey, "with_dead_end": 3})[1]
    assert "hatten 3 mit der spaltenweisen Nummerierung dieser Demo mindestens eine" in text
    assert "Rechtecken" not in ev.verdict_cases(_cases(dead_ends=0), False, False, survey)[1]


def test_verdict_cases_first_solution():
    kind, text = ev.verdict_cases(_cases(first_only=True, nodes=2214, dead_ends=1604, solutions=1), False, True)
    assert kind == "success" and "nach **2 214 Knoten** fest, unterwegs 1 604 Sackgassen." in text
    assert "ohne eine einzige Sackgasse" in ev.verdict_cases(_cases(first_only=True, nodes=8, dead_ends=0, solutions=1), True, False)[1]
    kind, text = ev.verdict_cases(_cases(first_only=True, solutions=0, nodes=3), False, False)
    assert kind == "warning" and "Keine Lösung" in text and "3 Knoten" in text


def test_verdict_cases_without_solution_is_a_warning():
    assert ev.verdict_cases(_cases(solutions=0), False, False)[0] == "warning"


def _dist(nodes, first, basis=100, basis_first=10, same=None):
    return {"nodes": nodes, "first": first, "basis_nodes": basis, "basis_first": basis_first,
            "same_solution_count": len(nodes) if same is None else same}


def test_verdict_mix_options_keeps_nodes_but_moves_first_solution():
    kind, text = ev.verdict_mix("options", _dist([100, 100, 100], [5, 40, 10]))
    assert kind == "success" and "in 3 von 3 Läufen 100 Knoten" in text and "5 bis 40 Knoten (ohne Umstellen 10)" in text


def test_verdict_mix_options_without_any_effect():
    kind, text = ev.verdict_mix("options", _dist([100, 100], [10, 10]))
    assert kind == "info" and "immer 10 Knoten" in text and "ändert hier nichts" in text


def test_verdict_mix_options_changing_nodes_would_be_an_error():
    assert ev.verdict_mix("options", _dist([100, 101], [10, 10]))[0] == "error"


def test_verdict_mix_items():
    kind, text = ev.verdict_mix("items", _dist([90, 100, 120], [10, 10, 10]))
    assert kind == "success" and "90 bis 120 Knoten, in 2 von 3 Läufen anders als vorher (100)" in text
    assert "gilt nur zusammen mit der Item-Folge" in text
    kind, text = ev.verdict_mix("items", _dist([100, 100], [9, 11]))
    assert kind == "info" and "ändert sich hier nicht" in text and "9 bis 11" in text


def test_verdict_mix_changed_solution_count_is_an_error():
    assert ev.verdict_mix("items", _dist([100, 100], [1, 1], same=1))[0] == "error"


def test_verdict_count_trap():
    kind, text = ev.verdict_count_trap(4, [4])
    assert kind == "warning" and "meldet **4 Lösungen**; es ist **eine Pflasterung in vier Lagen**" in text
    assert "„bis auf Symmetrie“" in text
    kind, text = ev.verdict_count_trap(8, [4, 4])
    assert "bis auf Drehen und Spiegeln sind es **2 Pflasterungen**" in text
    assert ev.verdict_count_trap(2, [1, 1])[0] == "info" and "verschieden" in ev.verdict_count_trap(2, [1, 1])[1]
    assert ev.verdict_count_trap(0, [])[0] == "info"
    assert ev.verdict_count_trap(4, [3])[0] == "error"


def _comparison(a_links=100, b_links=100, a_sparse=90, b_sparse=120, protocol=16, restored=True, updates=(22, 22, 22),
                nodes=(6, 6, 6)):
    def version(k, accesses, protocol_values):
        return {"nodes": nodes[k], "solutions": 2, "updates": updates[k], "accesses": accesses,
                "protocol_values": protocol_values, "order_restored": restored if k == 0 else None}

    return {"links": version(0, {"A": a_links, "B": b_links}, 0), "mengen": version(1, None, 0),
            "sparse": version(2, {"A": a_sparse, "B": b_sparse}, protocol)}


def test_verdict_dlx_model_decides():
    kind, text = ev.verdict_dlx(_comparison())
    assert kind == "info" and "6 Knoten und 22 Aushängungen" in text
    assert "und stellen die alte Reihenfolge her" in text and "16 Sicherungswerte" in text
    assert "Modell A 0,90-mal, in Modell B 1,20-mal" in text and "entscheidet hier das Zählmodell" in text


def test_verdict_dlx_both_models_one_side():
    assert "fassen hier die Sparse Sets weniger" in ev.verdict_dlx(_comparison(a_sparse=60, b_sparse=80))[1]
    assert "fassen hier die Links weniger" in ev.verdict_dlx(_comparison(a_sparse=102, b_sparse=123))[1]
    assert "gleich viele" in ev.verdict_dlx(_comparison(a_sparse=100, b_sparse=100))[1]


def test_verdict_dlx_without_protocol_and_without_restored_order():
    text = ev.verdict_dlx(_comparison(protocol=0, restored=False))[1]
    assert "keinen Sicherungswert" in text and "alte Reihenfolge" not in text


def test_verdict_dlx_different_counts_is_an_error():
    assert ev.verdict_dlx(_comparison(updates=(22, 23, 22)))[0] == "error"
    assert ev.verdict_dlx(_comparison(nodes=(6, 6, 7)))[0] == "error"
