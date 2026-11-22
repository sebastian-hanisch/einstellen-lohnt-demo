"""Racing-Schritt: Handbeispiel in Brüchen und ganzen Zahlen, Friedman gegen scipy (Orakel), Conover nur gegen Handformel und Eigenschaften.

Für die Conover-Schwelle ist keine unabhängige Referenz bekannt (in scipy gibt es keine); sie ist darum NICHT orakelgeprüft."""

import math
from fractions import Fraction

import numpy as np
import pytest
from scipy import stats

import esl_racing as R
from esl_rng import SplitMix64


def test_raenge_ohne_und_mit_gleichstand():
    assert R.raenge([4.1, 4.6, 3.9, 6.2]) == [2, 3, 1, 4]
    assert R.raenge([5, 5, 1]) == [2.5, 2.5, 1]                 # mittlere Ränge
    assert R.raenge([7, 7, 7, 7]) == [2.5] * 4
    assert R.raenge([3]) == [1]


def test_handbeispiel_fuenf_instanzen():
    m = R.hand_matrix(5)
    s = R.racing_schritt(m)
    assert s["rangsummen"] == [8, 14, 8, 20] and sum(s["rangsummen"]) == 5 * 4 * 5 // 2
    assert R.friedman_bruch(m) == Fraction(12, 5 * 4 * 5) * (64 + 196 + 64 + 400) - 75 == Fraction(297, 25)
    assert s["statistik"] == pytest.approx(11.88, rel=1e-12)
    assert s["p"] == pytest.approx(0.0078, abs=5e-5) and s["nachtest"]
    assert (s["A"], s["zaehler"], s["nenner"]) == (5 * (1 + 4 + 9 + 16), 2 * (5 * 150 - 724), 4 * 3) == (150, 52, 12)
    assert s["schwelle"] == pytest.approx(stats.t.ppf(0.975, 12) * math.sqrt(52 / 12), rel=1e-12)
    assert s["schwelle"] == pytest.approx(4.535, abs=2e-3)
    assert [R.HAND_NAMEN[j] for j in s["bleiben"]] == ["A", "C"]            # B (14 − 8 = 6) und D (12) scheiden aus


def test_handbeispiel_drei_instanzen_kein_nachtest():
    m = R.hand_matrix(3)
    s = R.racing_schritt(m)
    assert s["rangsummen"] == [5, 8, 5, 12]
    assert R.friedman_bruch(m) == Fraction(33, 5)
    assert s["p"] == pytest.approx(0.0858, abs=5e-5) and not s["nachtest"]
    assert s["bleiben"] == [0, 1, 2, 3]


def test_handbeispiel_vier_instanzen():
    """Vier Instanzen: Ränge je Zeile (2,3,1,4), (1,2,3,4), (2,3,1,4), (2,3,1,4): Rangsummen 7, 11, 6, 16; Statistik 12/80 · 462 − 60 = 93/10."""
    m = R.hand_matrix(4)
    s = R.racing_schritt(m)
    assert s["rangsummen"] == [7, 11, 6, 16]
    assert R.friedman_bruch(m) == Fraction(12, 80) * (49 + 121 + 36 + 256) - 60 == Fraction(93, 10)
    assert s["nachtest"] and (s["zaehler"], s["nenner"]) == (2 * (4 * 120 - 462), 9)
    assert [R.HAND_NAMEN[j] for j in s["bleiben"]] == ["A", "C"]            # B: 11 − 6 = 5 und D: 10 liegen über der Schwelle 4,52


def test_friedman_gegen_scipy_mit_und_ohne_gleichstaende():
    rng = SplitMix64(17)
    for fall in range(60):
        b, k = 2 + rng.below(9), 3 + rng.below(8)
        stufen = (0, 3, 5)[fall % 3]                    # 0: stetig, sonst wenige Stufen mit vielen Gleichständen
        m = [[rng.below(stufen) if stufen else rng.random() for _ in range(k)] for _ in range(b)]
        if all(len(set(z)) == 1 for z in m):
            continue
        erwartet = stats.friedmanchisquare(*[[z[j] for z in m] for j in range(k)])
        statistik, p = R.friedman(m)
        assert statistik == pytest.approx(erwartet.statistic, rel=1e-9, abs=1e-12)
        assert p == pytest.approx(erwartet.pvalue, rel=1e-9, abs=1e-12)


def test_friedman_bruch_gleich_gleitkommafassung():
    rng = SplitMix64(5)
    for _ in range(20):
        b, k = 2 + rng.below(6), 3 + rng.below(5)
        m = [[Fraction(rng.below(10**6), 1000) + Fraction(j, 10**7) for j in range(k)] for _ in range(b)]
        m = [z for z in m if len(set(z)) == k]
        if len(m) < 2:
            continue
        assert float(R.friedman_bruch(m)) == pytest.approx(R.friedman([[float(x) for x in z] for z in m])[0], rel=1e-9, abs=1e-9)


def test_nicht_definierte_faelle_lassen_alle_im_rennen():
    assert R.racing_schritt([[1.0, 2.0, 3.0, 4.0]])["bleiben"] == [0, 1, 2, 3]                  # m = 1: Friedman nicht definiert
    assert R.friedman([[1.0, 2.0, 3.0]]) [1] == 1.0
    assert R.racing_schritt([[1.0, 2.0], [1.0, 2.0], [1.0, 2.0]])["bleiben"] == [0, 1]         # zwei Kandidaten: kein Test
    alle_gleich = [[2.0] * 5 for _ in range(6)]
    s = R.racing_schritt(alle_gleich)
    assert s["bleiben"] == [0, 1, 2, 3, 4] and s["p"] == 1.0 and not s["nachtest"]             # alle Läufe gleich: keiner scheidet aus
    zwei = R.racing_schritt([[1.0, 2.0, 3.0], [1.0, 2.0, 3.0]])                                 # m = 2: definiert, aber p = 0,135 über 0,05
    assert zwei["statistik"] == pytest.approx(4.0) and not zwei["nachtest"]


def test_der_kandidat_mit_der_kleinsten_rangsumme_scheidet_nie_aus_und_klare_verlierer_scheiden_aus():
    rng = SplitMix64(23)
    ausgeschieden = 0
    for _ in range(50):
        b, k = 3 + rng.below(10), 4 + rng.below(12)
        versatz = [0.5 * rng.below(4) for _ in range(k)]
        m = np.array([[versatz[j] + rng.random() for j in range(k)] for _ in range(b)])
        s = R.racing_schritt(m)
        assert int(np.argmin(s["rangsummen"])) in s["bleiben"]
        assert s["bleiben"] == sorted(s["bleiben"])
        if s["nachtest"]:
            kleinste = min(s["rangsummen"])
            assert all((s["rangsummen"][j] - kleinste <= s["schwelle"]) == (j in s["bleiben"]) for j in range(k))
        ausgeschieden += k - len(s["bleiben"])
    assert ausgeschieden > 50


def test_conover_schwelle_waechst_mit_dem_niveau_und_ist_unendlich_ohne_freiheitsgrade():
    r = R.rangmatrix(R.hand_matrix(5))
    assert R.conover(r, 0.01)["schwelle"] > R.conover(r, 0.05)["schwelle"] > R.conover(r, 0.20)["schwelle"]
    assert R.conover(R.rangmatrix([[1.0, 2.0, 3.0]]))["schwelle"] == float("inf")


def test_anfangskandidaten_von_hand():
    assert [R.anfangskandidaten(m, 1000) for m in (5, 20, 50)] == [166, 100, 40]
    assert [R.anfangskandidaten(m, 1000) for m in (3, 6, 12)] == [166, 166, 166]
