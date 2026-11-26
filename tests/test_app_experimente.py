"""Alle Auswahlwerte aller Experimente, Aufgabenwechsel, 4×15 auf Klick, PDF und Verdikte in der laufenden App."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import axu_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = 300


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    _ok(at)
    return at


def _ok(at):
    assert not at.exception, [str(e.value) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def _texts(at):
    return [e.value for kind in ("success", "info", "warning") for e in getattr(at, kind)]


@pytest.mark.parametrize("key, tasks", [("e1", C.E1_TASKS), ("e2", C.E2_TASKS), ("e4", C.E4_TASKS), ("e5", C.E5_TASKS),
                                        ("e6", C.E6_TASKS)])
def test_jede_aufgabe_jedes_experiments(key, tasks):
    at = _app()
    for task in tasks:
        at.selectbox(key=key).set_value(task).run()
        _ok(at)


@pytest.mark.parametrize("mode", list(C.E3_MODES))
def test_experiment_3_in_beiden_arten(mode):
    at = _app()
    at.radio(key="e3_mode").set_value(mode).run()
    for task in C.E3_TASKS:
        at.selectbox(key="e3").set_value(task).run()
        _ok(at)


def test_4x15_laeuft_erst_auf_klick():
    at = _app()
    at.selectbox(key="e3").set_value("p415").run()
    assert not any("380 445" in t for t in _texts(at))
    at.button(key="e3_run_button").click().run()
    _ok(at)
    assert any("**380 445 Knoten**, 368 Lösungen" in t for t in _texts(at))


def test_5x12_und_6x10_zeigen_die_vorgerechneten_zaehler():
    at = _app()
    for task, nodes in (("p512", "871 975"), ("p610", "1 625 066")):
        at.selectbox(key="e3").set_value(task).run()
        _ok(at)
        assert any(f"**{nodes} Knoten**" in t for t in _texts(at))


def test_aufgabenwechsel_in_experiment_1_beginnt_von_vorn_und_begrenzt_den_regler():
    at = _app()
    at.selectbox(key="e1").set_value("p24").run()
    at.slider(key="e1_step").set_value(18).run()
    _ok(at)
    at.selectbox(key="e1").set_value("hand").run()
    _ok(at)
    assert at.slider(key="e1_step").value == 1 and at.slider(key="e1_step").max == 7


def test_jeder_zustand_der_handmatrix():
    at = _app()
    for step in range(1, 8):
        at.slider(key="e1_step").set_value(step).run()
        _ok(at)
        assert any(f"**Zustand {step} von 7**" in m.value for m in at.markdown)


def test_jeder_haltepunkt_in_experiment_6():
    at = _app()
    for step in range(13):
        at.slider(key="e6_step").set_value(step).run()
        _ok(at)


def test_pdf_wird_erst_auf_klick_erzeugt():
    at = _app()
    assert not at.get("download_button")
    at.button(key="pdf_button").click().run()
    _ok(at)
    assert at.get("download_button")


@pytest.mark.parametrize("value", [0, C.SEED_MAX])
def test_zufalls_seed_an_den_raendern(value):
    at = _app()
    at.selectbox(key="e4").set_value("q8").run()
    at.radio(key="e4_mode").set_value("items").run()
    at.number_input(key="e4_seed").set_value(value).run()
    _ok(at)


def test_neuer_zufalls_seed():
    at = _app()
    before = at.number_input(key="e4_seed").value
    at.button(key="seed_button").click().run()
    _ok(at)
    assert at.number_input(key="e4_seed").value != before


@pytest.mark.parametrize("name, expected", [
    ("Handmatrix", "6 Knoten, 7 Zustände"),
    ("2×4 mit drei Teilen", "17 Knoten, 18 Zustände"),
    ("3×5 mit L, T, Y", "15 Knoten, 16 Zustände"),
    ("Domino 6×6", "Keine einzige Sackgasse"),
    ("8 Damen", "**1 199** an"),
    ("Pentomino 3×20", "**8 Lösungen**"),
])
def test_preset_verdikte(name, expected):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    _ok(at)
    assert any(expected in t for t in _texts(at)), _texts(at)


def test_handmatrix_meldet_beim_umstellen_keine_wirkung_auf_die_knoten():
    at = _app()
    at.radio(key="e4_mode").set_value("items").run()
    assert any("ändert sich hier nicht" in t for t in _texts(at))


def test_permalink_laedt_werte_und_verwirft_unbekannte():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["leiter"] = "q8"
    at.query_params["brett"] = "unsinn"
    at.query_params["schritt"] = "999"
    at.run()
    _ok(at)
    assert at.selectbox(key="e2").value == "q8" and at.selectbox(key="e3").value == "p24"
    assert at.slider(key="e1_step").value == 7
