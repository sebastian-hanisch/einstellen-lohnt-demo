"""Einstellverfahren: Budgetrechnung von Hand, Strategien mit erfundenen Lücken (ohne Annealing), Eigenschaften, Statistik."""

import math

import numpy as np
import pytest

import esl_configure as K
import esl_instances as I
import esl_racing as racing
from esl_rng import SplitMix64


def _instanzen(m):
    return [I.instanz("gleich", 3000 + k) for k in range(m)]


def _fuehre(gen, lueckenfunktion):
    """Treibt einen Generator mit einer erfundenen Lückenfunktion (t0f, c, Instanz, Seed) → Lücke; gibt (Ergebnis, Zahl der Läufe) zurück."""
    laeufe = 0
    try:
        a = next(gen)
        while True:
            laeufe += len(a)
            a = gen.send(np.array([lueckenfunktion(t, c, i, s) for t, c, i, s in zip(a.t0f, a.c, a.instanzen, a.seeds)]))
    except StopIteration as stop:
        return stop.value, laeufe


def _rauschen(seed):
    return SplitMix64(seed).normal()


# --- Budgetrechnung (H1 des Handbeispiels, ganze Zahlen) ---------------------------------------------------------------------------------

def test_budget_in_auswertungen():
    assert K.R_LAEUFE * 3000 == 3_000_000


def test_gitter_von_hand():
    assert [(K.gitter_seite(m), K.gitter_seite(m) ** 2, K.gitter_seite(m) ** 2 * m) for m in (5, 20, 50)] == [(14, 196, 980), (7, 49, 980), (4, 16, 800)]


def test_zufallssuche_von_hand():
    assert [(K.zufall_kandidaten(m), K.zufall_kandidaten(m) * m) for m in (5, 20, 50)] == [(200, 1000), (50, 1000), (20, 1000)]
    assert [(K.zufall_kandidaten(m), K.zufall_kandidaten(m) * m) for m in (3, 6, 12)] == [(333, 999), (166, 996), (83, 996)]
    assert [(K.zufall_kandidaten(5, r), K.zufall_kandidaten(5, r) * 5 * r) for r in (5, 25)] == [(40, 1000), (8, 1000)]


def test_grobes_gitter_von_hand():
    assert len(K.GROB_ZELLEN) == 6 * 5 == 30
    assert [(K.grob_laeufe_je_zelle(m), 30 * m * K.grob_laeufe_je_zelle(m)) for m in (3, 6, 12)] == [(11, 990), (5, 900), (2, 720)]
    assert K.grob_laeufe_je_zelle(33) == 1 and K.grob_laeufe_je_zelle(34) == 0        # 30 · 34 = 1 020 passt nicht mehr


def test_pilot_der_vormessung_hatte_das_1_8_fache_budget():
    assert 30 * 12 * 5 == 1800 and 1800 / K.R_LAEUFE == 9 / 5


def test_gitterpunkte_decken_den_suchraum_bis_zum_rand():
    p = K.gitter_punkte(4)
    assert len(p) == 16
    assert p[0] == pytest.approx((0.01, 0.5)) and p[-1] == pytest.approx((10 ** 0.5, 6.0))
    assert K.gitter_punkte(1) == [pytest.approx((10 ** -0.75, 3.25))]
    assert K.gitter_punkte(0) == []


def test_zufallspunkte_liegen_im_suchraum_bzw_in_der_box():
    ganz = K.zufalls_punkte(500, SplitMix64(1))
    assert all(0.01 <= t <= 10 ** 0.5 and 0.5 <= c <= 6.0 for t, c in ganz)
    assert min(c for _, c in ganz) < 1.0 and max(t for t, _ in ganz) > 3.0
    box = K.zufalls_punkte(500, SplitMix64(1), box=True)
    assert all(0.01 <= t <= 3.0 + 1e-12 and 1.0 <= c <= 6.0 for t, c in box)


# --- Strategien mit erfundenen Lücken ------------------------------------------------------------------------------------------------------

def test_tabelle_waehlt_die_kleinste_mittlere_luecke_von_hand():
    """Drei Kandidaten, zwei Instanzen, ein Lauf: Lücken (5, 3), (2, 4), (4, 4): Mittel 4, 3, 4: gewählt wird Kandidat 1 mit Auswahllücke 3."""
    werte = iter([5.0, 3.0, 2.0, 4.0, 4.0, 4.0])
    wahl, laeufe = _fuehre(K.strategie_tabelle([(0.1, 1.0), (0.3, 2.0), (1.0, 3.0)], _instanzen(2), 1, 1, 0), lambda *a: next(werte))
    assert (wahl.kandidat, wahl.t0f, wahl.c, wahl.auswahlluecke, wahl.laeufe, wahl.kandidaten) == (1, 0.3, 2.0, 3.0, 6, 3) and laeufe == 6


def test_tabelle_gleichstand_nimmt_die_kleinere_nummer():
    wahl, _ = _fuehre(K.strategie_tabelle([(0.1, 1.0), (0.3, 2.0)], _instanzen(3), 2, 1, 0), lambda *a: 4.0)
    assert wahl.kandidat == 0 and wahl.laeufe == 2 * 3 * 2


def test_tabelle_ohne_lauf_meldet_einen_fehler():
    with pytest.raises(ValueError):
        next(K.strategie_tabelle(list(K.GROB_ZELLEN), _instanzen(2), K.grob_laeufe_je_zelle(34), 1, 0))
    with pytest.raises(ValueError):
        next(K.strategie_tabelle([], _instanzen(2), 1, 1, 0))


def test_gewaehlte_einstellung_hat_die_kleinste_auswahlluecke_aller_kandidaten():
    for rep in range(20):
        kandidaten = K.zufalls_punkte(25, SplitMix64(rep))
        gesehen = {}

        def luecke(t, c, inst, seed):
            v = 4.0 + abs(math.log10(t)) + _rauschen(seed)
            gesehen.setdefault((t, c), []).append(v)
            return v

        wahl, laeufe = _fuehre(K.strategie_tabelle(kandidaten, _instanzen(4), 2, 7, rep), luecke)
        mittel = {k: sum(v) / len(v) for k, v in gesehen.items()}
        assert wahl.auswahlluecke == pytest.approx(min(mittel.values()), rel=1e-12)
        assert laeufe == wahl.laeufe == 25 * 4 * 2


def test_seeds_einer_anfrage_sind_alle_verschieden():
    a = next(K.strategie_tabelle(list(K.GROB_ZELLEN), _instanzen(6), 5, 4011, 3))
    assert len(a) == 900 and len(set(a.seeds)) == 900


def test_grobes_gitter_mit_einem_lauf_ist_das_einfache_gitter_auf_denselben_zellen():
    """ρ = 1 und Zellen = Kandidaten: dieselbe Anfrage, dieselbe Wahl."""
    insts = _instanzen(33)
    assert K.grob_laeufe_je_zelle(33) == 1
    a = next(K.strategie_tabelle(list(K.GROB_ZELLEN), insts, K.grob_laeufe_je_zelle(33), 5, 2))
    b = next(K.strategie_tabelle(list(K.GROB_ZELLEN), insts, 1, 5, 2))
    assert (a.t0f, a.c, a.seeds) == (b.t0f, b.c, b.seeds) and len(a) == 990


@pytest.mark.parametrize("m", [1, 2, 3, 5, 12, 20, 50])
def test_racing_verbraucht_hoechstens_das_budget_und_waehlt_einen_ueberlebenden(m):
    for rep in range(6):
        kandidaten = K.zufalls_punkte(racing.anfangskandidaten(m, K.R_LAEUFE), SplitMix64(100 + rep))
        wahl, laeufe = _fuehre(K.strategie_racing(kandidaten, _instanzen(m), 9, rep), lambda t, c, i, s: 4.0 + 2.0 * abs(math.log10(t) + 0.5) + _rauschen(s))
        assert laeufe == wahl.laeufe <= K.R_LAEUFE
        assert 0 <= wahl.kandidat < len(kandidaten) == wahl.kandidaten
        assert (wahl.t0f, wahl.c) == kandidaten[wahl.kandidat]


def test_racing_mit_lauter_gleichen_kandidaten_scheidet_keinen_aus():
    """Alle Lücken gleich: keiner scheidet aus, es laufen 40 Kandidaten, bis die nächste Instanz nicht mehr ins Budget passt (25 Instanzen)."""
    wahl, laeufe = _fuehre(K.strategie_racing([(0.3, 3.0)] * 40, _instanzen(50), 9, 0), lambda *a: 4.2)
    assert laeufe == 40 * 25 == 1000 and wahl.kandidat == 0 and wahl.auswahlluecke == pytest.approx(4.2)


def test_racing_klarer_sieger_setzt_sich_durch_und_spart_laeufe():
    kandidaten = [(0.3, 3.0)] * 39 + [(1.0, 2.0)]
    wahl, laeufe = _fuehre(K.strategie_racing(kandidaten, _instanzen(20), 9, 0), lambda t, c, i, s: (3.0 if t == 1.0 else 5.0) + 0.1 * _rauschen(s))
    assert wahl.kandidat == 39
    assert laeufe < 40 * 20


def test_racing_mit_einem_kandidaten_und_einer_instanz():
    wahl, laeufe = _fuehre(K.strategie_racing([(0.3, 3.0)], _instanzen(1), 9, 0), lambda *a: 5.5)
    assert (wahl.kandidat, laeufe, wahl.auswahlluecke) == (0, 1, 5.5)
    with pytest.raises(ValueError):
        next(K.strategie_racing([], _instanzen(1), 9, 0))


def test_treibe_gibt_dasselbe_wie_einzeln_gefuehrte_generatoren():
    def luecke(t, c, inst, seed):
        return 4.0 + abs(math.log10(t)) + 0.3 * _rauschen(seed)

    def bau():
        return [K.strategie("zufall", _instanzen(5), 4, 0), K.strategie("racing", _instanzen(5), 4, 1), K.strategie("gitter", _instanzen(5), 4, 2)]

    einzeln = [_fuehre(g, luecke)[0] for g in bau()]
    gemeinsam = K.treibe(bau(), lambda a: np.array([luecke(t, c, i, s) for t, c, i, s in zip(a.t0f, a.c, a.instanzen, a.seeds)]))
    assert gemeinsam == einzeln


def test_jede_strategie_haelt_das_budget_ein_und_unbekannte_wird_abgelehnt():
    for name in K.STRATEGIEN:
        for m in (3, 6, 12) if name in ("grob", "zufall_box") else (5,):
            wahl, laeufe = _fuehre(K.strategie(name, _instanzen(m), 4, 0), lambda t, c, i, s: 4.0 + _rauschen(s))
            assert laeufe == wahl.laeufe <= K.R_LAEUFE, name
    with pytest.raises(KeyError):
        K.strategie("unbekannt", _instanzen(3), 4, 0)


def test_konfigurationsinstanzen_sind_verschachtelt_und_je_wiederholung_fuer_alle_strategien_gleich():
    a, b = K.konfigurationsinstanzen("M", 7, 50), K.konfigurationsinstanzen("M", 7, 5)
    assert [x.schluessel for x in a[:5]] == [x.schluessel for x in b]
    assert [x.schluessel for x in K.konfigurationsinstanzen("M", 8, 5)] != [x.schluessel for x in b]
    assert {x.familie for x in K.konfigurationsinstanzen("U", 7, 20)} == {"gleich"}
    for m in (0, 51):
        with pytest.raises(ValueError):
            K.konfigurationsinstanzen("M", 0, m)


def test_jede_strategie_bekommt_gleich_viele_frische_testlaeufe_mit_eigenen_seeds():
    """Kein Testwert kommt aus einer festen Tabelle: je Strategie, Wiederholung und Testmenge eine eigene Anfrage mit 30 × 10 neuen Läufen."""
    anfragen = {}
    for name in ("gitter", "zufall", "racing", "grob"):
        for rep in (0, 1):
            gen = K.wiederholung(name, "M", 3, rep, 11, ("M",), 10)
            a = next(gen)
            while True:
                letzte = a
                try:
                    a = gen.send(np.full(len(a), 4.0))
                except StopIteration as stop:
                    zeile = stop.value
                    break
            anfragen[(name, rep)] = letzte
            assert len(letzte) == 300 and len(zeile["inst_M"]) == 30 and zeile["test_M"] == pytest.approx(4.0)
            assert [x.schluessel for x in letzte.instanzen[::10]] == [x.schluessel for x in I.test_menge("M")]
    alle = [s for a in anfragen.values() for s in a.seeds]
    assert len(set(alle)) == len(alle) == 8 * 300


# --- Auswahl der Zufallssuche gegen eine Ordnungsstatistik (Orakel: Erwartung des kleinsten von K Normalwerten) ------------------------------

def test_auswahlluecke_bei_reinem_rauschen_folgt_der_ordnungsstatistik():
    """30 gleich gute Kandidaten, je ein Lauf mit Normalrauschen: die Auswahllücke liegt im Mittel 2,043 Standardabweichungen unter dem wahren Wert
    (Erwartung des Minimums von 30 Standardnormalwerten, hier per Quadratur nachgerechnet)."""
    from scipy import integrate, stats

    erwartung = integrate.quad(lambda x: x * 30 * stats.norm.pdf(x) * stats.norm.sf(x) ** 29, -10, 10)[0]
    assert erwartung == pytest.approx(-2.043, abs=1e-3)
    werte = []
    for rep in range(400):
        wahl, _ = _fuehre(K.strategie_tabelle([(0.3, 3.0)] * 30, _instanzen(1), 1, 77, rep), lambda t, c, i, s: 4.0 + 0.5 * _rauschen(s))
        werte.append(wahl.auswahlluecke)
    fehler = np.std(werte, ddof=1) / math.sqrt(len(werte))
    assert np.mean(werte) == pytest.approx(4.0 + 0.5 * erwartung, abs=4 * fehler)


# --- Statistik -----------------------------------------------------------------------------------------------------------------------------

def test_bootstrap_intervall_gegen_scipy_im_band():
    from scipy import stats

    rng = SplitMix64(8)
    x = np.array([0.3 * rng.normal() - 0.2 for _ in range(50)])
    lo, hi = K.bootstrap_intervall(x)
    ref = stats.bootstrap((x,), np.mean, n_resamples=20000, method="percentile", random_state=np.random.default_rng(1)).confidence_interval
    breite = ref.high - ref.low
    assert lo == pytest.approx(ref.low, abs=0.1 * breite) and hi == pytest.approx(ref.high, abs=0.1 * breite)
    assert lo < x.mean() < hi
    assert K.bootstrap_intervall(x) == (lo, hi)                      # gleiche Eingabe, gleiche Ziehungen


def test_bootstrap_randfaelle():
    assert K.bootstrap_intervall([1.5]) == (1.5, 1.5)
    assert K.bootstrap_intervall([2.0, 2.0, 2.0]) == (2.0, 2.0)
    lo, hi = K.bootstrap_intervall([0.0, 1.0])                         # n = 2: Mittel der Ziehungen ist 0, 0,5 oder 1
    assert (lo, hi) == (0.0, 1.0)
    with pytest.raises(ValueError):
        K.bootstrap_intervall([])


def test_regel_schlaegt_an_handgesetzten_differenzen():
    klar = K.vergleich([-0.5, -0.4, -0.6, -0.45, -0.55] * 4)
    assert klar["schlaegt"] and not klar["umgekehrt"] and klar["besser_in"] == 20 == klar["zahl"] and klar["mittel"] == pytest.approx(-0.5)
    assert K.vergleich([-0.10] * 10)["schlaegt"]                                    # Schwelle −0,10 gilt inklusive
    assert not K.vergleich([-0.09] * 10)["schlaegt"]                                # knapp darunter: Intervall unter 0, aber Differenz zu klein
    gestreut = K.vergleich([-2.0, 1.5, -2.0, 1.5, -2.0, 1.5, -2.0, 1.2])              # Mittel −0,2875, Intervall enthält 0
    assert gestreut["mittel"] < -0.10 and gestreut["hi"] > 0 and not gestreut["schlaegt"] and not gestreut["umgekehrt"]
    assert K.vergleich([0.5, 0.4, 0.6, 0.45, 0.55] * 4)["umgekehrt"]


def test_regel_verlangt_auch_das_intervall_ueber_die_testinstanzen():
    wiederholungen = [-0.5, -0.4, -0.6, -0.45, -0.55] * 4
    ohne = K.vergleich(wiederholungen, [-0.5, -0.6, -0.4, -0.5] * 5)
    assert ohne["schlaegt"] and ohne["hi_inst"] < 0
    mit = K.vergleich(wiederholungen, [-3.0, 2.0, -3.0, 2.0, -3.0, 2.2] * 4)        # über die Instanzen gestreut: Intervall enthält 0
    assert mit["hi_inst"] > 0 and not mit["schlaegt"]
