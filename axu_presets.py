"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Button. Die Regler stehen bei den
Experimenten; die Presets setzen sie alle."""

import random
from dataclasses import dataclass

import streamlit as st

import axu_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


def _choice(url_param, key, choices):
    return SettingSpec(url_param, str, C.PRESETS["Handmatrix"][key], choices=tuple(choices))


E1_STEP_MAX = 18   # Zustände der größten Aufgabe in Experiment 1 (2×4); die App begrenzt je Aufgabe
E6_STEP_MAX = 12   # Start plus je 2 Haltepunkte für 6 Knoten der Handmatrix

SETTING_SPECS = {
    "e1": _choice("a", "e1", C.E1_TASKS),
    "e1_step": SettingSpec("schritt", int, 1, 1, E1_STEP_MAX),
    "e2": _choice("leiter", "e2", C.E2_TASKS),
    "e3": _choice("brett", "e3", C.E3_TASKS),
    "e3_mode": _choice("modus", "e3_mode", C.E3_MODES),
    "e4": _choice("um", "e4", C.E4_TASKS),
    "e4_mode": _choice("art", "e4_mode", C.E4_MODES),
    "e4_seed": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "e5": _choice("zaehl", "e5", C.E5_TASKS),
    "e6": _choice("dlx", "e6", C.E6_TASKS),
    "e6_step": SettingSpec("zeiger", int, 0, 0, E6_STEP_MAX),
}
PRESET_KEYS = {key: key for key in SETTING_SPECS}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse_value(spec: SettingSpec, raw):
    """Ein Wert aus der Adresszeile: umgewandelt, auf die Grenzen begrenzt; ungültig -> None."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None and value not in spec.choices:
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel in alle Experimente laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def reset_step():
    """Beim Wechsel der Aufgabe in Experiment 1 beginnt der Ablauf von vorn."""
    st.session_state["e1_step"] = 1


def randomize_seed():
    st.session_state["e4_seed"] = random.randint(0, C.SEED_MAX)
