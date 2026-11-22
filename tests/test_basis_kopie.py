"""Kopie-Test: `esl_basis.py` ist die unveränderte gemeinsame Basis der Linie, `esl_rng.py` der SplitMix64 der Vorlage.

Geprüft wird gegen `tests/data/basis_eingefroren.json` (Prüfwerte der Referenzfassung im Planungsordner: Koordinaten, Längen, NK-Werte, Seeds)
und gegen die veröffentlichten Prüfwerte von SplitMix64 für den Zufalls-Seed 0."""

import json
from pathlib import Path

import esl_basis as b
from esl_rng import SplitMix64

EINGEFROREN = json.loads((Path(__file__).resolve().parent / "data" / "basis_eingefroren.json").read_text(encoding="utf-8"))


def test_rundtour_instanzen_stimmen_mit_der_referenzfassung():
    assert len(EINGEFROREN["rundtour"]) == 12
    for e in EINGEFROREN["rundtour"]:
        assert b.instanz_seed(e["familie"], e["n"], e["idx"]) == e["seed"]
        punkte = b.rundtour_punkte(SplitMix64(e["seed"]), e["familie"], e["n"])
        assert [list(p) for p in punkte[:4]] == e["erste_punkte"]
        assert sum(p[0] for p in punkte) == e["summe_x"] and sum(p[1] for p in punkte) == e["summe_y"]
        assert repr(b.tourlaenge(b.abstaende(punkte), list(range(e["n"])))) == e["laenge_identitaet"]


def test_nk_modell_stimmt_mit_der_referenzfassung():
    assert len(EINGEFROREN["nk"]) == 6
    for e in EINGEFROREN["nk"]:
        n = e["n"]
        tab = b.nk_tabellen(SplitMix64(e["seed"]), n, e["k"], e["stufen"])
        zustaende = [[0] * n, [1] * n, [(i * 7 + 3) % 2 for i in range(n)], [1 if i % 3 == 0 else 0 for i in range(n)]]
        assert [repr(b.nk_wert(tab, x)) for x in zustaende] == e["werte"]


def test_lauf_seeds_stimmen():
    assert b.lauf_seed(0, 0, 0) == EINGEFROREN["seeds"]["lauf_seed_0_0_0"]
    assert b.lauf_seed(5, 2, 7) == EINGEFROREN["seeds"]["lauf_seed_5_2_7"]


def test_familie_heisst_netz():
    assert b.FAMILIEN == ("gleich", "cluster", "gitter", "netz")


def test_splitmix64_gegen_die_veroeffentlichten_pruefwerte():
    """Erste Ausgaben von SplitMix64 mit Zustand 0 (Prüfwerte der Referenzimplementierung von Vigna)."""
    rng = SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
