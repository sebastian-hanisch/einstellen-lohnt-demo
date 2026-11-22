"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): genau zwei Elemente, ein Element, Gleichstände, inklusive Grenzen."""

import numpy as np
import pytest

import esl_annealing as A
import esl_configure as K
import esl_instances as I
import esl_racing as R
import esl_spielmodell as SP


def _fuehre(gen, wert):
    try:
        a = next(gen)
        while True:
            a = gen.send(np.array([wert(t, c) for t, c in zip(a.t0f, a.c)]))
    except StopIteration as stop:
        return stop.value


def test_genau_zwei_instanzen_und_genau_zwei_kandidaten():
    """m = 2: Friedman ist definiert, der Nachtest hat (2 − 1)(k − 1) Freiheitsgrade; zwei Kandidaten: kein Test, beide bleiben."""
    s = R.racing_schritt([[1.0, 2.0, 3.0, 9.0], [1.5, 2.5, 3.5, 9.5]])
    assert s["rangsummen"] == [2, 4, 6, 8] and s["statistik"] == pytest.approx(12 / (2 * 4 * 5) * 120 - 30) and s["p"] < 0.12
    assert R.racing_schritt([[1.0, 2.0], [1.0, 2.0]])["bleiben"] == [0, 1]
    insts = [I.instanz("gleich", 3100), I.instanz("gleich", 3101)]
    wahl = _fuehre(K.strategie_tabelle([(0.3, 3.0), (1.0, 2.0)], insts, 1, 1, 0), lambda t, c: 4.0 if t == 1.0 else 5.0)
    assert wahl.kandidat == 1 and wahl.laeufe == 4


def test_ein_kandidat_eine_instanz_ein_wert():
    wahl = _fuehre(K.strategie_tabelle([(0.3, 3.0)], [I.instanz("gleich", 3100)], 1, 1, 0), lambda t, c: 6.5)
    assert (wahl.kandidat, wahl.laeufe, wahl.auswahlluecke) == (0, 1, 6.5)
    assert R.racing_schritt([[4.2]])["bleiben"] == [0]
    assert K.bootstrap_intervall([3.0]) == (3.0, 3.0)
    assert SP.erwartung(1, 12)[0] == SP.OHNE_AUSWAHL


def test_gleichstaende_folgen_der_dokumentierten_regel():
    """Auswahl: kleinere Nummer; Ränge: mittlere Ränge; Nächste-Nachbar-Tour: kleinster Index."""
    insts = [I.instanz("gleich", 3100)]
    assert _fuehre(K.strategie_tabelle([(0.1, 1.0), (0.3, 2.0), (1.0, 3.0)], insts, 1, 1, 0), lambda t, c: 5.0).kandidat == 0
    assert _fuehre(K.strategie_racing([(0.1, 1.0), (0.3, 2.0), (1.0, 3.0)], insts, 1, 0), lambda t, c: 5.0).kandidat == 0
    assert R.raenge([2.0, 2.0, 2.0]) == [2.0, 2.0, 2.0]
    quadrat = I.aus_punkten([(0, 0), (1, 0), (0, 1), (5, 5), (9, 9)])            # von Ort 0 aus sind Ort 1 und Ort 2 gleich weit
    assert I.naechster_nachbar_tour(quadrat.d)[:2] == [0, 1]


def test_grenzen_gelten_inklusive():
    assert K.grob_laeufe_je_zelle(33) == 1 and K.grob_laeufe_je_zelle(34) == 0            # 30 · 33 = 990 passt, 30 · 34 = 1 020 nicht
    assert K.gitter_seite(1000) == 1 and K.gitter_seite(1001) == 0
    assert len(K.konfigurationsinstanzen("U", 0, 1)) == 1 and len(K.konfigurationsinstanzen("U", 0, 50)) == 50
    assert A.zug_aus_ziehung(5, 0, 0) == (0, 2) and A.zug_aus_ziehung(5, 4, 1) == (2, 4)      # n = 5: Abstände 2 und 3 sind die einzigen
    assert K.vergleich([-0.10] * 4)["schlaegt"] and not K.vergleich([-0.0999] * 4)["schlaegt"]


def test_racing_budget_kleiner_als_eine_instanz():
    """Mehr Kandidaten als Budget: schon die erste Instanz passt nicht, das wird gemeldet statt still überzogen."""
    with pytest.raises(ValueError):
        _fuehre(K.strategie_racing([(0.3, 3.0)] * 5, [I.instanz("gleich", 3100)], 1, 0, budget=4), lambda t, c: 5.0)
