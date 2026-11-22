"""Permalink (Begrenzen bzw. Einrasten auf erlaubte Werte), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import esl_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: object = None            # Zahlenregler: untere Grenze; Auswahlregler: erste Option
    hi: object = None            # Zahlenregler: obere Grenze; Auswahlregler: letzte Option
    optionen: tuple | None = None


def _auswahl(url, caster, default, optionen):
    return SettingSpec(url, caster, default, optionen[0], optionen[-1], tuple(optionen))


SETTING_SPECS = {
    "test_radio": _auswahl("test", str, C.DEFAULTS["test"], C.TESTMENGEN),
    "raster_radio": _auswahl("raster", str, C.DEFAULTS["raster"], C.RASTER),
    "t0f_select": _auswahl("t0f", float, C.DEFAULTS["t0f"], C.T0F_STUFEN),
    "c_select": _auswahl("c", float, C.DEFAULTS["c"], C.C_STUFEN),
    "inst_slider": SettingSpec("inst", int, C.DEFAULTS["instanz"], C.INSTANZ_MIN, C.INSTANZ_MAX),
    "seed_input": SettingSpec("seed", int, C.DEFAULTS["seed"], 0, C.SEED_MAX),
    "bed_select": _auswahl("bed", str, C.DEFAULTS["bedingung"], C.BEDINGUNGEN),
    "teilung_select": _auswahl("teilung", str, C.DEFAULTS["teilung"], C.TEILUNGEN),
    "racing_radio": _auswahl("racing", int, C.DEFAULTS["racing"], C.RACING_INSTANZEN),
}
PRESET_KEYS = {
    "test": "test_radio", "raster": "raster_radio", "t0f": "t0f_select", "c": "c_select", "instanz": "inst_slider", "seed": "seed_input",
    "bedingung": "bed_select", "teilung": "teilung_select", "racing": "racing_radio",
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def einrasten(spec: SettingSpec, roh):
    """Wert aus der Adresszeile → erlaubter Wert: Zahlenregler werden begrenzt, Auswahlregler nehmen nur ihre Optionen (sonst None)."""
    try:
        value = spec.caster(roh)
    except (ValueError, TypeError):
        return None
    if spec.optionen is not None:
        return value if value in spec.optionen else None
    return min(spec.hi, max(spec.lo, value))


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = einrasten(spec, qp[spec.url_param])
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
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
