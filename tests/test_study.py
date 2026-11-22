"""Die eingefrorene Messreihe: Aufbau, Budget, Neu-Rechnen einer Stichprobe im Band, Zusammenfassen an handgesetzten Zeilen."""

import numpy as np
import pytest

import esl_configure as K
import esl_study as S

DATEN = S.lade()


def test_alle_bedingungen_und_strategien_sind_vollstaendig():
    assert set(DATEN["bedingungen"]) == set(S.BEDINGUNGEN)
    for name, (art, m, code, strategien, zahl, tests) in S.BEDINGUNGEN.items():
        assert set(DATEN["bedingungen"][name]) == set(strategien)
        for s in strategien:
            d = DATEN["bedingungen"][name][s]
            assert len(d["t0f"]) == len(d["c"]) == len(d["laeufe"]) == len(d["auswahl"]) == zahl, (name, s)
            for t in tests:
                assert len(d[f"test_{t}"]) == zahl and len(d[f"inst_{t}"]) == 30
    assert len({b[2] for b in S.BEDINGUNGEN.values()}) == len(S.BEDINGUNGEN)
    assert len(DATEN["grundlinien"]["standard"]["test_M"]) == len(DATEN["grundlinien"]["pilot"]["test_U"]) == 100


def test_keine_strategie_verbraucht_mehr_als_das_budget_und_die_festen_anlagen_genau_ihre_formel():
    for name, (art, m, code, strategien, zahl, tests) in S.BEDINGUNGEN.items():
        for s in strategien:
            laeufe = DATEN["bedingungen"][name][s]["laeufe"]
            assert max(laeufe) <= K.R_LAEUFE, (name, s)
            if s == "gitter":
                assert set(laeufe) == {K.gitter_seite(m) ** 2 * m}
            if s in ("zufall", "zufall_box"):
                assert set(laeufe) == {K.zufall_kandidaten(m) * m}
            if s == "grob":
                assert set(laeufe) == {30 * m * K.grob_laeufe_je_zelle(m)}


def test_gewaehlte_einstellungen_liegen_im_suchraum_und_das_grobe_gitter_waehlt_zellen():
    for name, eintrag in DATEN["bedingungen"].items():
        for s, d in eintrag.items():
            assert all(0.01 - 1e-9 <= t <= 10 ** 0.5 + 1e-4 for t in d["t0f"]), (name, s)
            assert all(0.5 - 1e-9 <= c <= 6.0 + 1e-9 for c in d["c"]), (name, s)
            if s == "grob":
                assert all((t, c) in K.GROB_ZELLEN for t, c in zip(d["t0f"], d["c"]))


def test_keine_luecke_ist_negativ():
    """Die beste bekannte Tour wurde in der ganzen Messreihe von keinem Annealing-Lauf unterboten (sonst wäre die Bezugslänge zu schwach)."""
    assert DATEN["meta"]["kleinste_luecke_landschaft"] >= -1e-6
    for eintrag in DATEN["bedingungen"].values():
        for d in eintrag.values():
            for k, v in d.items():
                if k.startswith("inst_") or k.startswith("test_"):
                    assert min(v) >= 0.0


def test_meta_nennt_quelle_stand_und_zaehlweise():
    meta = DATEN["meta"]
    assert meta["auswertungen_je_lauf"] == 3000 and meta["budget_laeufe"] == 1000 and meta["testlaeufe_je_instanz"] == 10
    assert "esl_make_studie.py" in meta["quelle"] and meta["stand"] and "voll" in meta["zaehlweise"]


def test_stichprobe_neu_gerechnet_liegt_im_band():
    """Wiederholung 0 der Zufallssuche und des groben Gitters bei m = 3 neu gerechnet (rund 2 600 Läufe). Band 0,05 Punkte statt Gleichheit:
    `exp` und Potenz kommen aus der C-Bibliothek und können auf einer anderen Plattform eine einzelne Annahmeentscheidung kippen."""
    neu = S.rechne_bedingung("M3", [0], ("zufall", "grob"))
    for s in ("zufall", "grob"):
        alt, z = DATEN["bedingungen"]["M3"][s], neu[s][0]
        assert z["laeufe"] == alt["laeufe"][0]
        assert z["auswahl"] == pytest.approx(alt["auswahl"][0], abs=0.05)
        assert z["test_M"] == pytest.approx(alt["test_M"][0], abs=0.05)


def test_zwei_zellen_der_landschaft_neu_gerechnet_im_band():
    nummern = [list(K.GROB_ZELLEN).index(K.STANDARD), list(K.GROB_ZELLEN).index(K.PILOT)]
    neu = S.rechne_landschaft("grob", "M", 0, nur=nummern)
    assert neu["mittel"][0] == pytest.approx(S.zelle_wert("M", K.STANDARD), abs=0.05)
    assert neu["mittel"][1] == pytest.approx(S.zelle_wert("M", K.PILOT), abs=0.05)
    assert neu["fehler"][0] == pytest.approx(float(S.landschaft("grob", "M")["fehler"][list(K.GROB_ZELLEN).index(K.STANDARD)]), abs=0.02)


def test_fasse_strategie_von_hand():
    zeilen = [
        {"rep": 1, "t0f": 0.3, "c": 2.0, "laeufe": 990, "kandidaten": 30, "auswahl": 3.5, "test_M": 4.0, "inst_M": np.array([3.0, 5.0])},
        {"rep": 0, "t0f": 1.0, "c": 1.0, "laeufe": 980, "kandidaten": 30, "auswahl": 2.5, "test_M": 5.0, "inst_M": np.array([4.0, 6.0])},
    ]
    d = S.fasse_strategie(zeilen, ("M",))
    assert d["t0f"] == [1.0, 0.3] and d["laeufe"] == [980, 990] and d["test_M"] == [5.0, 4.0]      # nach Wiederholung sortiert
    assert d["inst_M"] == [3.5, 5.5]                                                               # je Testinstanz das Mittel über die Wiederholungen


def test_kennzahlen_und_paar_an_handgesetzten_daten():
    daten = {
        "grundlinien": {"standard": {"test_M": [5.0] * 100, "inst_M": [5.0] * 30, "test_U": [5.0] * 100, "inst_U": [5.0] * 30}},
        "bedingungen": {"M3": {
            "grob": {"t0f": [0.3] * 100, "c": [1.0] * 100, "laeufe": [990] * 100, "kandidaten": [30] * 100, "auswahl": [3.0] * 100,
                     "test_M": [4.0, 4.4] * 50, "inst_M": [4.2] * 30},
            "zufall": {"t0f": [0.3] * 100, "c": [1.0] * 100, "laeufe": [999] * 100, "kandidaten": [333] * 100, "auswahl": [1.0] * 100,
                       "test_M": [4.6, 4.8] * 50, "inst_M": [4.7] * 30},
        }},
    }
    k = S.kennzahlen("M3", "grob", "M", daten)
    assert k["mittel"] == pytest.approx(4.2) and k["fluch"] == pytest.approx(1.2) and k["laeufe_mittel"] == 990 and k["kandidaten"] == 30 and k["zahl"] == 100
    assert k["p90"] == pytest.approx(4.4)
    p = S.paar("M3", "grob", "zufall", "M", daten)
    assert p["mittel"] == pytest.approx((4.0 - 4.6 + 4.4 - 4.8) / 2) and p["schlaegt"] and p["besser_in"] == 100
    assert not S.paar("M3", "zufall", "grob", "M", daten)["schlaegt"] and S.paar("M3", "zufall", "grob", "M", daten)["umgekehrt"]
    gegen_standard = S.paar("M3", "grob", "standard", "M", daten)
    assert gegen_standard["mittel"] == pytest.approx(-0.8) and gegen_standard["schlaegt"]
    assert S.kennzahlen("M3", "standard", "M", daten)["auswahl"] is None
    z = S.zaehle_schlaegt("grob", "zufall", ("M3",), daten)
    assert (z["schlaegt"], z["umgekehrt"], z["zahl"]) == (1, 0, 1)


def test_landschaft_kennzahlen_von_hand():
    mittel = [5.0] * 30
    mittel[15], mittel[16], mittel[3] = 4.0, 4.25, 4.9          # Zelle 15 = (0,3; 1), 16 = (0,3; 2)
    daten = {"landschaft": {"grob": {"M": {"mittel": mittel, "fehler": [0.1] * 30}}}}
    land = S.landschaft("grob", "M", daten)
    assert land["beste_zelle"] == (0.3, 1.0) and land["beste_luecke"] == 4.0 and land["median"] == 5.0
    assert land["innerhalb_03"] == 2 and land["innerhalb_10"] == 30 and land["zahl"] == 30
    assert S.zelle_wert("M", (0.3, 2.0), daten) == 4.25
