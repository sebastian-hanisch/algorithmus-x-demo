"""Presets: vollständig, gültige Werte, Standard-Preset = Standardeinstellungen; Permalink begrenzt oder verwirft."""

import pytest

import axu_aufgaben as T
import axu_constants as C
import axu_presets as P
from axu_ansicht import record_moments
from axu_core import trace

TASKS_OF = {"e1": C.E1_TASKS, "e2": C.E2_TASKS, "e3": C.E3_TASKS, "e4": C.E4_TASKS, "e5": C.E5_TASKS, "e6": C.E6_TASKS}


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid():
    for name, preset in C.PRESETS.items():
        for key, value in preset.items():
            assert P.parse_value(P.SETTING_SPECS[key], value) == value, (name, key)


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS.values()))
    assert {key: spec.default for key, spec in P.SETTING_SPECS.items()} == first


def test_presets_differ_from_each_other():
    values = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(values) == len(set(values))


def test_every_task_has_a_label_and_can_be_built():
    keys = {k for tasks in TASKS_OF.values() for k in tasks}
    for key in keys:
        assert key in C.TASK_LABELS
        assert T.make_puzzle(key).problem.n_options > 0


def test_step_limits_cover_the_largest_trace_and_the_moments():
    assert max(len(trace(T.make_puzzle(k).problem).frames) for k in C.E1_TASKS) == P.E1_STEP_MAX
    assert max(len(record_moments(v)) for v in C.VERSIONS) - 1 == P.E6_STEP_MAX


@pytest.mark.parametrize("key, raw, expected", [
    ("e1_step", "99", 18), ("e1_step", "-3", 1), ("e4_seed", "123", 123), ("e4_seed", "-1", 0), ("e4_seed", "abc", None),
    ("e2", "dom66", "dom66"), ("e2", "dom99", None), ("e3_mode", "first", "first"), ("e3_mode", "beides", None),
])
def test_permalink_values_are_bounded_or_rejected(key, raw, expected):
    assert P.parse_value(P.SETTING_SPECS[key], raw) == expected


def test_url_parameter_names_are_unique():
    names = [spec.url_param for spec in P.SETTING_SPECS.values()]
    assert len(names) == len(set(names))
