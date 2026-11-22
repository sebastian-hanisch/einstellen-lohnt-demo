"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Einrasten der Adresszeile; Beschriftungen gegen die Werte."""

import esl_configure as K
import esl_constants as C
import esl_evaluation as ev
import esl_presets as P
import esl_study as S


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_allowed_values_of_their_controls():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            if spec.optionen is not None:
                assert preset[key] in spec.optionen, (name, key)
            else:
                assert spec.lo <= preset[key] <= spec.hi, (name, key)


def test_presets_unterscheiden_sich_paarweise():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


def test_default_preset_equals_the_default_settings():
    erstes = next(iter(C.PRESETS))
    assert erstes == "Standard gegen gute Zone"
    p = C.PRESETS[erstes]
    assert ev.Settings(p["test"], p["raster"], p["t0f"], p["c"], p["instanz"], p["seed"], p["bedingung"], p["teilung"], p["racing"]) == ev.Settings()
    assert (ev.Settings().t0f, ev.Settings().c) == K.STANDARD


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    assert {s.url_param for s in P.SETTING_SPECS.values()}.__len__() == len(P.SETTING_SPECS)


def test_auswahlen_der_regler_passen_zum_kern():
    assert C.T0F_STUFEN == K.GROB_T0F and C.C_STUFEN == K.GROB_C
    assert set(C.BEDINGUNGEN) == set(S.BEDINGUNGEN)
    assert tuple(f"{k} × {r}" for k, r in __import__("esl_spielmodell").TEILUNGEN) == C.TEILUNGEN
    assert K.STANDARD in K.GROB_ZELLEN and K.PILOT in K.GROB_ZELLEN


def test_beschriftungen_der_presets_stimmen_mit_den_werten():
    assert C.PRESETS["Gleiches Budget m = 6"]["bedingung"] == "M6" and S.BEDINGUNGEN["M6"][1] == 6
    assert S.BEDINGUNGEN[C.PRESETS["Wenige Konfigurationsinstanzen"]["bedingung"]][1] == 3 == min(b[1] for b in S.BEDINGUNGEN.values())
    assert S.BEDINGUNGEN[C.PRESETS["Viele Konfigurationsinstanzen"]["bedingung"]][1] == 50 == max(b[1] for b in S.BEDINGUNGEN.values())
    assert C.PRESETS["Landschaft Test-M"]["test"] == "M" and C.PRESETS["Landschaft Test-M"]["raster"] == "fein"
    assert C.PRESETS["Einheitliche Instanzen (Test-U)"]["test"] == "U" and S.BEDINGUNGEN[C.PRESETS["Einheitliche Instanzen (Test-U)"]["bedingung"]][0] == "U"
    assert (C.PRESETS["Heißer Start, schnelle Abkühlung"]["t0f"], C.PRESETS["Heißer Start, schnelle Abkühlung"]["c"]) == (max(C.T0F_STUFEN), min(C.C_STUFEN))
    assert ev.Settings(teilung=C.PRESETS["Von Hand (Spielmodell)"]["teilung"]).teilung_paar == (3, 4) and C.PRESETS["Von Hand (Spielmodell)"]["racing"] == 3
    # Zahlen der Hilfetexte: Läufe je Zelle des groben Gitters, Zellen und Kandidaten bei m = 50
    assert K.grob_laeufe_je_zelle(6) == 5 and "5 Läufen je Zelle" in C.PRESET_HELP["Gleiches Budget m = 6"]
    assert K.grob_laeufe_je_zelle(3) == 11 and "11 Läufen" in C.PRESET_HELP["Wenige Konfigurationsinstanzen"]
    assert K.gitter_seite(50) == 4 and K.zufall_kandidaten(50) == 20 and "4 × 4" in C.PRESET_HELP["Viele Konfigurationsinstanzen"] and "20 Kandidaten" in C.PRESET_HELP["Viele Konfigurationsinstanzen"]
    assert "144 Feldern" in C.PRESET_HELP["Landschaft Test-M"] and K.FEIN_SEITE ** 2 == 144
    # heißer Start: Endtemperatur 3 · 10^(−1) = 0,3 Skalen = Starttemperatur des Standards
    assert abs(3.0 * 10 ** -1.0 - K.STANDARD[0]) < 1e-12 and "Endtemperatur liegt bei 0,3 Skalen" in C.PRESET_HELP["Heißer Start, schnelle Abkühlung"]


def test_einrasten_der_adresszeile():
    t0f, inst, bed = P.SETTING_SPECS["t0f_select"], P.SETTING_SPECS["inst_slider"], P.SETTING_SPECS["bed_select"]
    assert P.einrasten(t0f, "0.3") == 0.3 and P.einrasten(t0f, "1") == 1.0
    assert P.einrasten(t0f, "0.5") is None and P.einrasten(t0f, "abc") is None          # kein erlaubter Wert: Standard bleibt
    assert P.einrasten(inst, "99") == 30 and P.einrasten(inst, "-4") == 1 and P.einrasten(inst, "7") == 7      # Zahlenregler werden begrenzt
    assert P.einrasten(bed, "M12") == "M12" and P.einrasten(bed, "M7") is None
