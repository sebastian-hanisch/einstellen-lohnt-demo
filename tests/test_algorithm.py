"""Kern: Annealing (Einzel- und Stapelfassung), Zähler, Instanzen; jede Einheit an der Mini-Instanz von Hand geprüft."""

import math

import numpy as np
import pytest

import esl_annealing as A
import esl_basis as basis
import esl_instances as I
from esl_rng import SplitMix64


# --- Instanzen ---------------------------------------------------------------------------------------------------------------------------

def test_mini_instanz_von_hand(mini):
    assert basis.tourlaenge(mini.d, [0, 1, 2, 3, 4, 5]) == 4 + 4 + 3 + 4 + 4 + 3
    assert I.naechster_nachbar_tour(mini.d) == [0, 5, 4, 1, 2, 3]
    assert mini.skala == pytest.approx((3 + 4 + 3 + 4 + 3 + math.sqrt(73)) / 6, rel=1e-12)


def test_instanzgroessen_liegen_zwischen_20_und_40_und_schoepfen_den_bereich_aus():
    groessen = [I.groesse(f, k) for f in I.FAMILIEN for k in range(1000, 1090)]
    assert min(groessen) == 20 and max(groessen) == 40


def test_testmengen_und_pool_sind_getrennt():
    u, m = I.test_menge("U"), I.test_menge("M")
    assert len(u) == 30 and len(m) == 30
    assert [x.familie for x in m] == ["gleich"] * 10 + ["cluster"] * 10 + ["gitter"] * 10
    pool = {x.schluessel for f in I.FAMILIEN for x in I.pool(f)}
    assert len(pool) == 270
    assert not pool & {x.schluessel for x in u + m}
    assert not {x.schluessel for x in u} & {x.schluessel for x in m}
    assert len({x.code for x in u + m} | {x.code for f in I.FAMILIEN for x in I.pool(f)}) == 330


def test_konfigurationsinstanzen_ohne_wiederholung_und_reihum_durch_die_familien():
    insts = I.ziehe_konfigurationsinstanzen("M", 50, SplitMix64(3))
    assert len({x.schluessel for x in insts}) == 50
    assert [x.familie for x in insts[:5]] == ["gleich", "cluster", "gitter", "gleich", "cluster"]      # m = 5 gibt 2, 2, 1
    einheitlich = I.ziehe_konfigurationsinstanzen("U", 50, SplitMix64(3))
    assert {x.familie for x in einheitlich} == {"gleich"} and len({x.schluessel for x in einheitlich}) == 50


def test_unbekannte_art_wird_abgelehnt():
    with pytest.raises(ValueError):
        I.test_menge("X")
    with pytest.raises(ValueError):
        I.ziehe_konfigurationsinstanzen("X", 3, SplitMix64(1))


# --- Züge und Zähler ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("n", [5, 6, 9, 20])
def test_zug_aus_ziehung_ist_gleichverteilt_ueber_alle_n_mal_n_minus_3_halbe_zuege(n):
    """Aufzählung aller (r1, r2): jedes Paar nicht benachbarter Kanten entsteht genau zweimal."""
    zahl = {}
    for r1 in range(n):
        for r2 in range(n - 3):
            a, b = A.zug_aus_ziehung(n, r1, r2)
            assert 0 <= a < b <= n - 1 and b - a >= 2 and (a, b) != (0, n - 1)
            zahl[(a, b)] = zahl.get((a, b), 0) + 1
    assert len(zahl) == n * (n - 3) // 2
    assert set(zahl.values()) == {2}


def test_zugbewertung_von_hand(mini):
    """Tour 0,1,2,3,4,5 (Länge 22), Zug (a, b) = (0, 3): Kanten 0–1 (4) und 3–4 (4) weg, 0–3 (√73) und 1–4 (3) dazu."""
    z = A.Zaehler()
    delta = A.bewerte_zug(mini.d, [0, 1, 2, 3, 4, 5], 0, 3, z)
    assert delta == pytest.approx(math.sqrt(73) + 3 - 4 - 4, rel=1e-12)
    assert basis.tourlaenge(mini.d, [0, 3, 2, 1, 4, 5]) == pytest.approx(22 + delta, rel=1e-12)
    assert (z.touren, z.zuege, z.gesamt) == (0, 1, 1)


def test_zugbewertung_gleich_voller_neuberechnung_auf_zufallsinstanzen():
    for seed in range(30):
        inst = I.instanz("cluster", 2000 + seed)
        rng = SplitMix64(seed)
        tour = list(range(inst.n))
        rng.shuffle(tour)
        a, b = A.zug_aus_ziehung(inst.n, rng.next_u64(), rng.next_u64())
        neu = tour[: a + 1] + tour[a + 1 : b + 1][::-1] + tour[b + 1 :]
        assert A.bewerte_zug(inst.d, tour, a, b, A.Zaehler()) == pytest.approx(basis.tourlaenge(inst.d, neu) - basis.tourlaenge(inst.d, tour), abs=1e-7)


def test_zaehltest_von_hand_budget_4(mini):
    """Handzählung: Budget 4 = 1 Starttour + 3 vorgeschlagene Züge, ob angenommen oder nicht."""
    r = A.sa_lauf(mini.d, mini.skala, 0.3, 3.0, seed=1, budget=4)
    assert (r["zaehler"].touren, r["zaehler"].zuege, r["zaehler"].gesamt) == (1, 3, 4)


def test_ein_echter_zaehler_ergibt_genau_das_budget(monkeypatch):
    """Unabhängig vom eingebauten Zähler: jede Bewertung läuft durch bewerte_tour oder bewerte_zug; hier werden die Aufrufe selbst gezählt."""
    aufrufe = {"tour": 0, "zug": 0}
    echt_tour, echt_zug = A.bewerte_tour, A.bewerte_zug

    def spion_tour(*a):
        aufrufe["tour"] += 1
        return echt_tour(*a)

    def spion_zug(*a):
        aufrufe["zug"] += 1
        return echt_zug(*a)

    monkeypatch.setattr(A, "bewerte_tour", spion_tour)
    monkeypatch.setattr(A, "bewerte_zug", spion_zug)
    inst = I.instanz("gleich", 3)
    for t0f, c in ((0.01, 6.0), (0.3, 3.0), (3.0, 1.0)):
        aufrufe.update(tour=0, zug=0)
        r = A.sa_lauf(inst.d, inst.skala, t0f, c, seed=11)
        assert aufrufe == {"tour": 1, "zug": 2999}
        assert r["zaehler"].gesamt == 3000 == A.B_STANDARD


def test_budget_1_ist_nur_die_starttour(mini):
    r = A.sa_lauf(mini.d, mini.skala, 0.3, 3.0, seed=5, budget=1)
    assert r["zaehler"].gesamt == 1 and r["angenommen"] == 0
    assert r["beste"] == basis.tourlaenge(mini.d, r["tour"])


def test_zu_kleine_instanz_und_budget_0_werden_abgelehnt():
    winzig = I.aus_punkten([(0, 0), (1, 0), (1, 1), (0, 1)])
    with pytest.raises(ValueError):
        A.sa_lauf(winzig.d, winzig.skala, 0.3, 3.0, seed=1)
    fuenf = I.aus_punkten([(0, 0), (2, 0), (3, 2), (1, 3), (0, 2)])
    assert sorted(A.sa_lauf(fuenf.d, fuenf.skala, 0.3, 3.0, seed=1, budget=50)["tour"]) == [0, 1, 2, 3, 4]      # n = 5: kleinster Fall mit 2-opt-Zügen
    with pytest.raises(ValueError):
        A.sa_lauf(fuenf.d, fuenf.skala, 0.3, 3.0, seed=1, budget=0)


# --- Lauf ----------------------------------------------------------------------------------------------------------------------------------

def test_temperatur_an_den_raendern():
    assert A.temperatur(2.0, 3.0, 1, 3000) == 2.0                                       # erster Schritt: Starttemperatur
    assert A.temperatur(2.0, 3.0, 3000, 3000) == pytest.approx(2.0e-3, rel=1e-12)       # nach B − 1 Schritten: c Zehnerpotenzen tiefer
    assert A.temperatur(2.0, 3.0, 2999, 3000) > 2.0e-3                                  # der letzte gerechnete Schritt liegt knapp darüber


def test_gemeldete_laenge_gehoert_zur_gemeldeten_tour_und_die_tour_ist_eine_permutation():
    for k in range(12):
        inst = I.instanz(I.FAMILIEN[k % 3], 2100 + k)
        r = A.sa_lauf(inst.d, inst.skala, (0.01, 0.3, 3.0)[k % 3], (1.0, 3.0, 6.0)[k % 3], seed=100 + k)
        assert sorted(r["tour"]) == list(range(inst.n))
        assert r["beste"] == pytest.approx(basis.tourlaenge(inst.d, r["tour"]), rel=1e-9)


def test_spur_hat_einen_eintrag_je_auswertung_und_die_beste_laenge_faellt_nie(mini):
    r = A.sa_lauf(mini.d, mini.skala, 1.0, 2.0, seed=4, budget=200, spur=True)
    assert len(r["spur"]) == 200
    beste = [b for _, b in r["spur"]]
    assert all(x >= y for x, y in zip(beste, beste[1:]))
    assert all(akt >= b - 1e-9 for akt, b in r["spur"])
    assert beste[-1] == r["beste"]


def test_kalter_start_mit_langer_abkuehlung_ist_ein_reiner_abstieg():
    """t0f = 0,01 bei c = 6: die Temperatur ist so klein, dass praktisch keine Verschlechterung angenommen wird (die aktuelle Länge steigt fast nie)."""
    inst = I.instanz("gleich", 5)
    r = A.sa_lauf(inst.d, inst.skala, 0.01, 6.0, seed=9, spur=True)
    aktuell = [a for a, _ in r["spur"]]
    anstiege = sum(1 for x, y in zip(aktuell, aktuell[1:]) if y > x + 1e-9)
    assert anstiege <= 5
    assert r["beste"] == pytest.approx(aktuell[-1], rel=1e-9)


def test_stapelfassung_rechnet_dieselben_laeufe_wie_die_einzelfassung():
    insts = [I.instanz(I.FAMILIEN[k % 3], 2200 + k) for k in range(6)]
    dd, n, skala = I.gepackt(insts)
    idx = np.arange(24) % 6
    t0f = np.array([0.01, 0.1, 0.3, 1.0, 3.0, 0.03] * 4)
    c = np.array([1.0, 6.0, 3.0, 2.0] * 6)
    seeds = [basis.lauf_seed(insts[k].code, 3, r) for r, k in enumerate(idx)]
    stapel = A.sa_stapel(dd, idx, n[idx], skala[idx], t0f, c, seeds, budget=1500)
    for r, k in enumerate(idx):
        einzel = A.sa_lauf(insts[k].d, insts[k].skala, float(t0f[r]), float(c[r]), seeds[r], budget=1500)["beste"]
        assert stapel[r] == pytest.approx(einzel, rel=1e-9)


def test_stapelfassung_leer_und_budget_1():
    insts = [I.instanz("gleich", 2300)]
    dd, n, skala = I.gepackt(insts)
    assert len(A.sa_stapel(dd, [], [], [], [], [], [])) == 0
    start = A.sa_stapel(dd, [0], n, skala, [0.3], [3.0], [7], budget=1)[0]
    assert start == pytest.approx(A.sa_lauf(insts[0].d, insts[0].skala, 0.3, 3.0, 7, budget=1)["beste"], rel=1e-12)


def test_skalieren_aller_entfernungen_aendert_die_luecke_nicht():
    """Die Skala s skaliert mit: derselbe Lauf auf der dreifach vergrößerten Instanz findet die dreifache Länge."""
    inst = I.instanz("gitter", 2400)
    gross = I.aus_punkten([(3 * x, 3 * y) for x, y in inst.punkte])
    assert gross.skala == pytest.approx(3 * inst.skala, rel=1e-12)
    for seed in range(5):
        a = A.sa_lauf(inst.d, inst.skala, 0.3, 2.0, seed, budget=1200)["beste"]
        b = A.sa_lauf(gross.d, gross.skala, 0.3, 2.0, seed, budget=1200)["beste"]
        assert b == pytest.approx(3 * a, rel=1e-9)


def test_heisser_start_mit_schneller_abkuehlung_ist_im_mittel_schlechter_als_der_standard():
    """Randfall (3; 1): Band über 60 Läufe auf 6 Instanzen, kein Einzelwert."""
    insts = [I.instanz(I.FAMILIEN[k % 3], 2500 + k) for k in range(6)]
    dd, n, skala = I.gepackt(insts)
    idx = np.arange(60) % 6
    seeds = list(range(500, 560))
    heiss = A.sa_stapel(dd, idx, n[idx], skala[idx], np.full(60, 3.0), np.full(60, 1.0), seeds)
    standard = A.sa_stapel(dd, idx, n[idx], skala[idx], np.full(60, 0.3), np.full(60, 3.0), seeds)
    assert (heiss / standard).mean() > 1.03
