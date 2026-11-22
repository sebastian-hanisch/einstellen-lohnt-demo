"""Spielmodell zum Siegerfluch: Handwerte in Brüchen, Formel gegen vollständige Aufzählung (Orakel) und gegen eine Monte-Carlo-Rechnung (Band)."""

from fractions import Fraction as Fr
from itertools import product

import pytest

import esl_spielmodell as S
from esl_rng import SplitMix64


def aufzaehlung(kandidaten: int, r: int) -> tuple:
    """Anderer Rechenweg: alle Kombinationen (Typ, Laufvektor) aller Kandidaten; Gleichstand gleichverteilt unter den Kleinsten."""
    einzel = []
    for wahr, p in ((3, Fr(1, 4)), (5, Fr(3, 4))):
        for eps in product((-1, 1), repeat=r):
            einzel.append((p * Fr(1, 2 ** r), wahr, r * wahr + sum(eps)))
    e_wahr = e_auswahl = Fr(0)
    for kombi in product(einzel, repeat=kandidaten):
        gewicht = Fr(1)
        for p, _, _ in kombi:
            gewicht *= p
        kleinste = min(s for _, _, s in kombi)
        gleich = [w for _, w, s in kombi if s == kleinste]
        e_wahr += gewicht * Fr(sum(gleich), len(gleich))
        e_auswahl += gewicht * Fr(kleinste, r)
    return e_wahr, e_auswahl


def test_verteilung_eines_laufs_von_hand():
    d = S.verteilung(1)
    assert sum(d.values()) == 1
    je_s = {s: sum(p for (_, s2), p in d.items() if s2 == s) for s in (2, 4, 6)}
    assert je_s == {2: Fr(1, 8), 4: Fr(1, 8) + Fr(3, 8), 6: Fr(3, 8)}


def test_zwei_kandidaten_ein_lauf_von_hand():
    """P(min = 2) = 1 − (7/8)² = 15/64, P(min = 4) = (7/8)² − (3/8)² = 40/64, P(min = 6) = 9/64."""
    wahr, auswahl = S.erwartung(2, 1)
    assert auswahl == Fr(2 * 15 + 4 * 40 + 6 * 9, 64) == Fr(61, 16)
    assert wahr == Fr(135, 32)
    assert S.OHNE_AUSWAHL == Fr(9, 2)


@pytest.mark.parametrize("kandidaten,r", [(1, 1), (2, 1), (3, 1), (2, 2), (3, 2), (4, 1), (2, 3)])
def test_formel_gleich_aufzaehlung(kandidaten, r):
    assert S.erwartung(kandidaten, r) == aufzaehlung(kandidaten, r)


def test_tabelle_fuer_budget_12():
    zeilen = S.tabelle()
    assert [(z["K"], z["r"]) for z in zeilen] == [(12, 1), (6, 2), (4, 3), (3, 4), (2, 6), (1, 12)]
    assert all(z["K"] * z["r"] == S.BUDGET for z in zeilen)
    erwartet = [(3.302, 2.403, 0.899), (3.447, 2.998, 0.449), (3.652, 3.363, 0.288), (3.847, 3.626, 0.221), (4.125, 3.984, 0.141), (4.5, 4.5, 0.0)]
    for z, (wahr, auswahl, fluch) in zip(zeilen, erwartet):
        assert float(z["wahr"]) == pytest.approx(wahr, abs=6e-4)
        assert float(z["auswahl"]) == pytest.approx(auswahl, abs=6e-4)
        assert float(z["fluch"]) == pytest.approx(fluch, abs=6e-4)
    assert zeilen[-1]["wahr"] == Fr(9, 2) and zeilen[-1]["fluch"] == 0
    assert [z["wahr"] for z in zeilen] == sorted(z["wahr"] for z in zeilen)                 # mehr Läufe je Kandidat: wahrer Wert wird schlechter
    assert [z["fluch"] for z in zeilen] == sorted((z["fluch"] for z in zeilen), reverse=True)     # … und der Siegerfluch kleiner


def test_formel_gegen_monte_carlo_im_band():
    """K = 6, r = 2: 20 000 gespielte Auswahlen; Band = 4 Standardfehler."""
    rng = SplitMix64(99)
    zahl = 20000
    summe_wahr = summe_auswahl = quad = 0.0
    for _ in range(zahl):
        kand = []
        for _ in range(6):
            wahr = 3 if rng.random() < 0.25 else 5
            s = sum(wahr + (1 if rng.random() < 0.5 else -1) for _ in range(2))
            kand.append((s, rng.random(), wahr))
        s, _, wahr = min(kand)                       # Gleichstand: zufällig (zweite Komponente)
        summe_wahr += wahr
        quad += wahr * wahr
        summe_auswahl += s / 2
    e_wahr, e_auswahl = S.erwartung(6, 2)
    sd = (quad / zahl - (summe_wahr / zahl) ** 2) ** 0.5
    assert summe_wahr / zahl == pytest.approx(float(e_wahr), abs=4 * sd / zahl ** 0.5)
    assert summe_auswahl / zahl == pytest.approx(float(e_auswahl), abs=0.03)


def test_randfaelle():
    assert S.erwartung(1, 1) == (Fr(9, 2), Fr(9, 2))            # ein Kandidat: keine Auswahl, kein Siegerfluch
    with pytest.raises(ValueError):
        S.erwartung(0, 1)
    with pytest.raises(ValueError):
        S.verteilung(0)
