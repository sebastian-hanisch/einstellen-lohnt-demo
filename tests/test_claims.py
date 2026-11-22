"""Jede Zahl der README gegen die eingefrorene Messreihe bzw. gegen die exakten Rechnungen (DEMO-PLAYBOOK §4, §11a).

Die beiden Tabellenblöcke der README erzeugt `tools/esl_befunde.py` mit denselben Funktionen wie die App; hier wird geprüft, dass sie zum Datenstand
passen, und dazu jede Kernaussage als Zählung oder Band. Die Bänder sagen, was eine neue Messung mit anderen Zufalls-Seeds erwarten lässt;
die exakten Vergleiche binden den Text an die Datei."""

import importlib.util
import re
from pathlib import Path

import pytest

import esl_configure as K
import esl_evaluation as E
import esl_racing as R
import esl_study as S

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
_spec = importlib.util.spec_from_file_location("esl_befunde", ROOT / "tools" / "esl_befunde.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
U = E.uebersicht()
DREI = ("gitter", "zufall", "racing")


def test_readme_bloecke_stimmen_mit_den_daten():
    assert B.readme_soll(README) == README
    assert B.kern_block() in README and B.block() in README
    assert len(B.kern()) == 14
    for _, _, test in B.kern():                       # jeder genannte Test existiert in dieser Datei
        assert test.strip("`") in globals(), test


def test_strategien_gegen_standard():
    z = U["gegen_standard"]
    assert [z[s]["schlaegt"] for s in DREI] == [4, 5, 6] and [z[s]["umgekehrt"] for s in DREI] == [0, 0, 0]
    for s in DREI:                                    # in keiner der sechs Bedingungen liegt eine Strategie im Mittel über dem Standard
        assert all(p["mittel"] < 0 for p in z[s]["paare"].values())
    assert S.kennzahlen("M5", "standard", "M")["mittel"] == pytest.approx(4.66, abs=0.1) and S.kennzahlen("U5", "standard", "U")["mittel"] == pytest.approx(5.13, abs=0.1)
    # Ausnahme, die im Text steht: bei m = 3 schlägt nur das grobe Gitter den Standard
    assert S.paar("M3", "grob", "standard", "M")["schlaegt"] and not S.paar("M3", "zufall", "standard", "M")["schlaegt"] and not S.paar("M3", "racing", "standard", "M")["schlaegt"]


def test_strategien_gegen_pilot():
    z = {s: S.zaehle_schlaegt(s, "pilot") for s in DREI}
    assert [z[s]["schlaegt"] for s in DREI] == [0, 0, 0] and [z[s]["umgekehrt"] for s in DREI] == [6, 5, 4]
    assert sum(z[s]["umgekehrt"] for s in DREI) == 15 and sum(z[s]["zahl"] for s in DREI) == 18
    assert S.kennzahlen("M5", "pilot", "M")["mittel"] == pytest.approx(4.17, abs=0.1) and S.kennzahlen("U5", "pilot", "U")["mittel"] == pytest.approx(4.24, abs=0.1)
    assert 30 * 12 * 5 == 1800 == 1.8 * K.R_LAEUFE     # das Budget des Vorversuchs


def test_racing_gegen_zufall():
    rz = U["racing_zufall"]
    assert (rz["schlaegt"], rz["umgekehrt"], rz["zahl"]) == (1, 0, 6)
    assert [b for b, p in rz["paare"].items() if p["schlaegt"]] == ["U50"] and rz["paare"]["U50"]["mittel"] == pytest.approx(-0.19, abs=0.01)
    assert all(abs(p["mittel"]) <= 0.20 for p in rz["paare"].values())          # größter Abstand in den sechs Bedingungen
    assert 70 <= U["racing_anteil"][0] <= 80 and 95 <= U["racing_anteil"][1] <= 100 and U["racing_kleinster"] == 556
    g = U["racing_zufall_grob"]
    assert (g["schlaegt"], g["umgekehrt"], g["zahl"]) == (0, 1, 3) and g["paare"]["M12"]["umgekehrt"] and g["paare"]["M12"]["mittel"] == pytest.approx(0.13, abs=0.01)
    assert set(S.strategie_daten("M3", "racing")["laeufe"]) == {498} == {R.anfangskandidaten(3, 1000) * 3}


def test_gitter_bei_vielen_instanzen():
    assert (U["racing_gitter"]["schlaegt"], U["racing_gitter"]["umgekehrt"]) == (2, 0) and (U["zufall_gitter"]["schlaegt"], U["zufall_gitter"]["umgekehrt"]) == (2, 0)
    for z in (U["racing_gitter"], U["zufall_gitter"]):
        assert sorted(b for b, p in z["paare"].items() if p["schlaegt"]) == ["M50", "U50"]
    assert K.gitter_seite(50) ** 2 == 16 and set(S.strategie_daten("M50", "gitter")["kandidaten"]) == {16}


def test_grobes_gitter_gegen_zufall():
    p3, p6, p12 = (U["grob"][b]["zufall"] for b in S.GROBES_GITTER)
    assert p3["schlaegt"] and p6["schlaegt"] and not p12["schlaegt"] and not p12["umgekehrt"]
    assert p3["mittel"] == pytest.approx(-0.37, abs=0.15) and p6["mittel"] == pytest.approx(-0.23, abs=0.15) and abs(p12["mittel"]) < 0.10
    assert p12["lo"] < 0 < p12["hi"]
    assert (p3["besser_in"], p6["besser_in"], p12["besser_in"]) == (72, 68, 53) and p3["zahl"] == 100
    for bed in ("M3", "M6"):                        # Gegenprobe: beide Hälften der Wiederholungen zeigen dasselbe Vorzeichen mit Intervall unter 0
        for h in B.haelften(bed, "grob", "zufall", "M"):
            assert h["hi"] < 0 and h["zahl"] == 50
    h1, h2 = B.haelften("M12", "grob", "zufall", "M")
    assert h1["hi"] > 0 and h2["hi"] > 0


def test_grobes_gitter_gegen_racing():
    paare = [U["grob"][b]["racing"] for b in S.GROBES_GITTER]
    assert all(p["schlaegt"] for p in paare)
    assert [round(p["mittel"], 2) for p in paare] == [-0.44, -0.28, -0.18]
    assert all(p["hi"] < 0 and p["hi_inst"] < 0 for p in paare)


def test_box_allein():
    box = [U["box"][b] for b in S.GROBES_GITTER]
    assert sum(p["schlaegt"] for p in box) == 0
    assert all(p["mittel"] > 0 for p in box) and max(p["mittel"] for p in box) < 0.20          # die Box-Fassung liegt im Mittel überall leicht darüber
    assert [round(p["mittel"], 2) for p in box] == [0.07, 0.03, 0.13]


def test_siegerfluch():
    f5 = [S.kennzahlen(b, s, S.eigene_testmenge(b))["fluch"] for b in ("U5", "M5") for s in DREI]
    f50 = [S.kennzahlen(b, s, S.eigene_testmenge(b))["fluch"] for b in ("U50", "M50") for s in DREI]
    assert 2.8 <= min(f5) and max(f5) <= 3.9 and round(min(f5), 2) == 3.15 and round(max(f5), 2) == 3.57
    assert 0.4 <= min(f50) and max(f50) <= 1.2 and round(min(f50), 2) == 0.62 and round(max(f50), 2) == 0.98
    grob = [S.kennzahlen(b, "grob", "M")["fluch"] for b in S.GROBES_GITTER]
    zufall = [S.kennzahlen(b, "zufall", "M")["fluch"] for b in S.GROBES_GITTER]
    assert [round(f, 2) for f in grob] == [1.03, 0.94, 1.04] and [round(f, 2) for f in zufall] == [3.88, 2.75, 1.81]
    assert all(g < z for g, z in zip(grob, zufall)) and zufall == sorted(zufall, reverse=True)
    # in jeder Bedingung und für jede Strategie ist der Siegerfluch positiv (die Auswahl sieht besser aus, als die Einstellung ist)
    assert all(S.kennzahlen(b, s, S.eigene_testmenge(b))["fluch"] > 0 for b in S.BEDINGUNGEN for s in S.BEDINGUNGEN[b][3])


def test_mehr_laeufe_je_kandidat():
    r = E.rauschen_zeilen()
    assert [q["kandidaten"] for q in r] == [200, 40, 8] and [q["r"] for q in r] == [1, 5, 25]
    assert [round(q["fluch"], 2) for q in r] == [3.27, 1.47, 0.78] and [round(q["mittel"], 2) for q in r] == [4.62, 4.36, 4.48]
    assert r[0]["fluch"] > r[1]["fluch"] > r[2]["fluch"] > 0.3            # schrumpft, verschwindet aber nicht
    p = E.rauschen_paare()
    assert p[5]["schlaegt"] and p[5]["mittel"] == pytest.approx(-0.26, abs=0.01) and not p[25]["schlaegt"] and not p[25]["umgekehrt"]


def test_zahl_der_konfigurationsinstanzen():
    reihen = E.instanzzahl()["reihen"]
    diff = {(art, s): reihen[(art, s)][-1][1] - reihen[(art, s)][0][1] for art in ("U", "M") for s in DREI}
    assert [round(diff[(a, s)], 2) for s in DREI for a in ("U", "M")] == [0.16, 0.01, -0.36, -0.33, -0.64, -0.28]
    assert all(diff[(a, s)] < -0.2 for a in ("U", "M") for s in ("zufall", "racing"))          # Zufallssuche und Racing werden mit mehr Instanzen besser
    assert all(diff[(a, "gitter")] > 0 for a in ("U", "M"))                                    # das Gitter nicht (16 Zellen bei m = 50)


def test_vielfalt():
    v = E.instanzzahl()["vielfalt"]
    assert len(v) == 18 and sum(1 for q in v if q["lo"] <= 0 <= q["hi"]) == 18
    assert round(min(q["mittel"] for q in v), 2) == -0.16 and round(max(q["mittel"] for q in v), 2) == 0.18
    assert max(q["hi"] - q["lo"] for q in v) / 2 < 0.27                    # halbe Intervallbreite: die Auflösung, etwa ±0,2


def test_landschaft():
    for test in ("M", "U"):
        for gegen in (False, True):
            land = S.landschaft("grob", test, gegenprobe=gegen)
            assert land["beste_zelle"] == (0.3, 1.0) and land["schlechteste_zelle"] == (3.0, 1.0) and land["schlechteste"] > 15
            assert land["innerhalb_03"] == 1
            abstand = S.zelle_wert(test, K.STANDARD, gegenprobe=gegen) - land["beste_luecke"]
            assert 0.6 <= abstand <= 1.3
            assert S.zelle_wert(test, K.PILOT, gegenprobe=gegen) < S.zelle_wert(test, K.STANDARD, gegenprobe=gegen)
    gm = S.landschaft("grob", "M")
    assert (round(gm["beste_luecke"], 2), round(S.zelle_wert("M", K.PILOT), 2), round(S.zelle_wert("M", K.STANDARD), 2), round(gm["median"], 2)) == (3.88, 4.20, 4.59, 5.00)
    assert gm["innerhalb_10"] == 11 and S.landschaft("grob", "M", gegenprobe=True)["innerhalb_10"] == 12
    fm, fu = S.landschaft("fein", "M"), S.landschaft("fein", "U")
    assert (fm["innerhalb_03"], fm["innerhalb_10"], fm["zahl"]) == (2, 29, 144) and fu["beste_zelle"][1] == 0.5          # Test-U: bestes Feld am Rand des Suchraums
    assert S.lade()["meta"]["kleinste_luecke_landschaft"] >= -1e-6 and 2 * 30 * (2 * 30 * 40 + 144 * 10) == 230400


def test_aufloesung():
    werte = [S.aufloesung(t, g) for t in ("M", "U") for g in ("standard", "pilot")]
    assert [round(w, 2) for w in werte] == [0.19, 0.16, 0.20, 0.19] and all(0.12 <= w <= 0.26 for w in werte)


def test_methodentabelle():
    assert [K.gitter_seite(m) ** 2 for m in (5, 20, 50)] == [196, 49, 16] and [K.gitter_seite(m) ** 2 * m for m in (5, 20, 50)] == [980, 980, 800]
    assert "m = 5 / 20 / 50: 196 / 49 / 16 Zellen, 980 / 980 / 800 Läufe" in README
    assert [K.zufall_kandidaten(m) for m in (5, 20, 50, 3, 6, 12)] == [200, 50, 20, 333, 166, 83]
    assert "200 / 50 / 20 Kandidaten, je 1 000 Läufe; m = 3 / 6 / 12: 333 / 166 / 83 Kandidaten, 999 / 996 / 996 Läufe" in README
    assert [R.anfangskandidaten(m, 1000) for m in (5, 20, 50)] == [166, 100, 40] and "(166 / 100 / 40 für m = 5 / 20 / 50)" in README
    assert [K.grob_laeufe_je_zelle(m) for m in (3, 6, 12)] == [11, 5, 2] and "ρ = 11 / 5 / 2, 990 / 900 / 720 Läufe" in README
    assert [K.zufall_kandidaten(5, r) for r in (5, 25)] == [40, 8] and "40 (r = 5) und 8 (r = 25)" in README
    assert (R.ERSTER_TEST, R.MINDEST_REST, R.ALPHA) == (3, 3, 0.05)
    assert K.STANDARD == (0.3, 3.0) and K.PILOT == (1.0, 2.0) and K.LOG_T0F == (-2.0, 0.5) and K.C_BEREICH == (0.5, 6.0)
    assert round(10 ** K.LOG_T0F[1], 2) == 3.16 and 10 ** K.LOG_T0F[0] == 0.01 and "(t0f von 0,01 bis 3,16)" in README


def test_prosa_zahlen_stehen_in_der_readme():
    meta = S.lade()["meta"]
    assert f"{meta['laeufe_gesamt']:,}".replace(",", " ") == "3 349 627" and "3 349 627 Annealing-Läufe" in README
    assert 9.9e9 < meta["laeufe_gesamt"] * 3000 < 10.2e9 and "rund 10 Milliarden Auswertungen" in README
    paare_tabelle4 = sum(1 for zeile in B.block().split("**Tabelle 5")[0].split("**Tabelle 4")[1].splitlines() if zeile.startswith("| ") and "A minus B" not in zeile)
    assert paare_tabelle4 == 96 and "Tabelle 4 hat 96 Vergleiche" in README
    g, zf, r = (U["gegen_standard"][s]["schlaegt"] for s in DREI)
    assert f"schlagen die geratene Standardeinstellung in {g}, {zf} und {r} von 6 Bedingungen" in README
    assert f"Racing schlägt die Zufallssuche in {U['racing_zufall']['schlaegt']} von 6 Bedingungen und verbraucht im Mittel {E.z(U['racing_anteil'][0], 0)} bis {E.z(U['racing_anteil'][1], 0)} % des Budgets" in README
    p3, p6, p12 = (U["grob"][b]["zufall"] for b in S.GROBES_GITTER)
    assert f"({E.z(p3['mittel'])} und {E.z(p6['mittel'])} Punkte), bei 12 ist kein Unterschied festgestellt ({E.z(p12['mittel'])})" in README
    assert "schlägt die drei Suchen in 15 von 18 Vergleichen" in README
    # Korrekturtabelle: die Spalte „Messung der Demo“
    for stueck in ("Racing schlägt die Zufallssuche in 1 von 6 Bedingungen (einheitlich, m = 50: −0,19 Punkte)", "(−0,13, 100 Wiederholungen)", "| 4 / 5 / 6 von 6 |",
                   "m = 3: −0,37, m = 6: −0,23 (beide nach der Regel), m = 12: −0,04", "(−0,44, −0,28, −0,18)", "Siegerfluch +3,27 → +1,47 → +0,78", "0,26 Punkte niedriger",
                   "| +0,62 bis +0,98 Punkte |", "| +1,03 / +0,94 / +1,04 |", "(0,3; 1) 3,88 %, Pilot-Wert 4,20 %, Standard 4,59 %, Median 5,00 %, 1 von 30 und 11 von 30",
                   "Test-M 0,72 (Gegenprobe 0,98), Test-U 1,06 (Gegenprobe 1,18)", "76 bis 98 %, kleinster Verbrauch 556 Läufe", "18 von 18, Differenzen −0,16 bis +0,18",
                   "4,536 (t(0,975; 12) · √(52/12) = 4,5356)", "in 0 von 3 Bedingungen, die Box allein", "in den 230 400 Läufen der Landschaftsmessung"):
        assert stueck in README, stueck
    from scipy import stats
    assert round(float(stats.t.ppf(0.975, 12)), 4) == 2.1788 and round(float(stats.t.ppf(0.975, 12)) * (52 / 12) ** 0.5, 4) == 4.5356
    # Verschiebung der Landschaft gegen den Plan (Planwerte 3,27 / 3,52 / 4,18 / 4,51): 0,4 bis 0,7 Punkte
    gm = S.landschaft("grob", "M")
    schub = [gm["beste_luecke"] - 3.27, S.zelle_wert("M", K.PILOT) - 3.52, S.zelle_wert("M", K.STANDARD) - 4.18, gm["median"] - 4.51]
    assert 0.4 <= min(schub) and max(schub) <= 0.7 and "rund 0,4 bis 0,7 Punkte höher" in README


def test_kein_konfigurator_ranking_steht_in_readme_und_app():
    app = (ROOT / "app.py").read_text(encoding="utf-8") + (ROOT / "esl_evaluation.py").read_text(encoding="utf-8")
    assert "kein Konfigurator-Ranking" in README.replace("**", "") and "kein Konfigurator-Ranking" in app and "Kein Konfigurator-Ranking" in app
    assert "nicht irace" in README.replace("**", "") and "nicht irace" in app
    assert "nicht gesichert" in README.replace("**", "") and "nicht gesichert" in app
    for verboten in ("Saatwert", "Schwanz", "läuft lokal", "optimale Tour"):
        assert verboten not in README and verboten not in app


def test_testzahl_der_readme(request):
    """Die Testzahl der README stimmt mit der gesammelten Suite überein (nur wenn die ganze Suite läuft)."""
    genannt = int(re.search(r"^(\d+) Tests, Laufzeit", README, re.M).group(1))
    dateien = {Path(str(i.fspath)).name for i in request.session.items}
    if len(dateien) < len(list((ROOT / "tests").glob("test_*.py"))):
        pytest.skip("Teilmenge der Suite: Zählung nicht vergleichbar")
    assert len(request.session.items) == genannt
