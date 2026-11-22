"""Orakel für Annealing und Bezugslänge: Held-Karp (exakte dynamische Programmierung, anderer Rechenweg) an kleinen Instanzen.

Das Annealing ist eine Heuristik und nicht gegen ein Optimum prüfbar; geprüft wird, was gelten muss: kein Lauf liegt unter dem Optimum,
die Trefferquote liegt in einem Band, und die iterierte Lokalsuche der Bezugslänge trifft das Optimum der kleinen Instanzen."""

import json
from itertools import permutations
from pathlib import Path

import pytest

import esl_annealing as A
import esl_basis as basis
import esl_instances as I
import esl_reference as R
from conftest import held_karp
from esl_rng import SplitMix64


def _kleine_instanz(familie: str, n: int, idx: int):
    return I.aus_punkten(basis.rundtour_punkte(SplitMix64(basis.instanz_seed(familie, n, idx)), familie, n), familie, idx)


def test_orakel_selbst_am_handbeispiel(mini):
    """Held-Karp an der Mini-Instanz: Rand des Rechtecks = 22; dazu gegen die Aufzählung aller Permutationen an 7 Orten."""
    assert held_karp(mini.d) == pytest.approx(22.0, rel=1e-12)
    inst = _kleine_instanz("gleich", 7, 1)
    aufgezaehlt = min(basis.tourlaenge(inst.d, [0] + list(p)) for p in permutations(range(1, 7)))
    assert held_karp(inst.d) == pytest.approx(aufgezaehlt, rel=1e-12)


def test_annealing_liegt_nie_unter_dem_optimum_und_trifft_es_oft():
    treffer = laeufe = 0
    for k in range(9):
        inst = _kleine_instanz(I.FAMILIEN[k % 3], 9 + k % 3, k)
        optimum = held_karp(inst.d)
        for seed in range(6):
            r = A.sa_lauf(inst.d, inst.skala, 1.0, 2.0, seed)
            assert r["beste"] >= optimum * (1 - 1e-9)
            treffer += r["beste"] <= optimum * (1 + 1e-9)
            laeufe += 1
    assert laeufe == 54 and treffer >= 40          # Band: bei 9 bis 11 Orten trifft die Einstellung (1; 2) das Optimum in den meisten Läufen


def test_bezugslaenge_trifft_das_optimum_kleiner_instanzen():
    for k in range(6):
        inst = _kleine_instanz(I.FAMILIEN[k % 3], 10 + k % 3, 20 + k)
        laenge, tour = R.beste_bekannte([list(z) for z in inst.d], 5 + k, starts=2, stoerungen=60)
        assert sorted(tour) == list(range(inst.n))
        assert laenge == pytest.approx(basis.tourlaenge(inst.d, tour), rel=1e-12)
        assert laenge == pytest.approx(held_karp(inst.d), rel=1e-9)


def test_zwei_opt_abstieg_endet_in_einem_lokalen_optimum_der_vollen_nachbarschaft():
    import numpy as np

    inst = I.instanz("cluster", 2600)
    d = np.asarray(inst.d)
    start = list(range(inst.n))
    SplitMix64(4).shuffle(start)
    tour = R.zwei_opt_abstieg(d, np.array(start)).tolist()
    assert sorted(tour) == list(range(inst.n))
    for r1 in range(inst.n):
        for r2 in range(inst.n - 3):
            a, b = A.zug_aus_ziehung(inst.n, r1, r2)
            assert A.bewerte_zug(inst.d, tour, a, b, A.Zaehler()) > -1e-9


def test_eingefrorene_bezugslaengen_sind_vollstaendig_und_neu_berechenbar():
    daten = json.loads((Path(__file__).resolve().parent.parent / "data" / "esl_referenz.json").read_text(encoding="utf-8"))
    alle = I.test_menge("U") + I.test_menge("M") + [x for f in I.FAMILIEN for x in I.pool(f)]
    assert daten["instanzen"] == 330 == len(daten["laengen"]) and {x.schluessel for x in alle} == set(daten["laengen"])
    for inst in (alle[0], alle[45], alle[200]):
        neu = R.beste_bekannte([list(z) for z in inst.d], 5 + inst.code)[0]
        assert float(daten["laengen"][inst.schluessel]) == pytest.approx(neu, rel=1e-9)
