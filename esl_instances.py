"""Instanzen der Demo: Rundtouren aus der gemeinsamen Basis (`esl_basis.py`, Kopie), Skala, Testmengen und Pool der Konfigurationsinstanzen.

Alle Instanzen sind erfunden (Zufallspunkte mit ganzzahligen Koordinaten, keine reale Datenquelle). Eine Instanz ist durch (Familie, laufende Nummer) festgelegt;
die Größe n (20 bis 40 Orte) folgt aus einem eigenen SplitMix64-Strom je (Familie, Nummer).

Nummernkreise (nie überlappend):
* Test-U: 30 gleichverteilte Instanzen, Nummern 0 bis 29.
* Test-M: je 10 Instanzen gleichverteilt, geclustert, Gitter, Nummern 100 bis 109.
* Pool der Konfigurationsinstanzen: je Familie 90 Instanzen, Nummern 1000 bis 1089.
"""

from dataclasses import dataclass

import numpy as np

import esl_basis as basis
from esl_rng import SplitMix64

N_MIN, N_MAX = 20, 40
FAMILIEN = ("gleich", "cluster", "gitter")          # die Familie „netz“ der Basis nutzt diese Demo nicht
TEST_ZAHL = 30
TEST_U_START, TEST_M_START = 0, 100
POOL_START, POOL_JE_FAMILIE = 1000, 90


@dataclass(frozen=True)
class Instanz:
    familie: str
    idx: int
    punkte: tuple
    d: tuple                    # Abstandsmatrix als Tupel von Tupeln (float)
    skala: float                # mittlere Kantenlänge der Nächste-Nachbar-Tour ab Ort 0

    @property
    def n(self) -> int:
        return len(self.punkte)

    @property
    def schluessel(self) -> str:
        return f"{self.familie}_{self.idx}"

    @property
    def code(self) -> int:
        """Ganzzahlige Kennung für `basis.lauf_seed` (je Instanz verschieden)."""
        return 10_000 * (basis.FAMILIEN.index(self.familie) + 1) + self.idx


def groesse(familie: str, idx: int) -> int:
    """Zahl der Orte: gleichverteilt in 20..40 aus einem eigenen Strom je (Familie, Nummer)."""
    rng = SplitMix64(77_000_000 + 1_000_000 * basis.FAMILIEN.index(familie) + idx)
    return N_MIN + rng.below(N_MAX - N_MIN + 1)


def naechster_nachbar_tour(d, start: int = 0) -> list:
    """Nächste-Nachbar-Tour ab `start`; Gleichstand: kleinster Index."""
    n = len(d)
    frei = [True] * n
    tour = [start]
    frei[start] = False
    for _ in range(n - 1):
        zeile = d[tour[-1]]
        bester, weite = -1, float("inf")
        for j in range(n):
            if frei[j] and zeile[j] < weite:
                bester, weite = j, zeile[j]
        tour.append(bester)
        frei[bester] = False
    return tour


def skala_von(d) -> float:
    """Skala s der Starttemperatur: mittlere Kantenlänge der Nächste-Nachbar-Tour ab Ort 0."""
    return basis.tourlaenge(d, naechster_nachbar_tour(d)) / len(d)


def aus_punkten(punkte, familie: str = "gleich", idx: int = -1) -> Instanz:
    d = basis.abstaende(list(punkte))
    return Instanz(familie, idx, tuple(tuple(p) for p in punkte), tuple(tuple(z) for z in d), skala_von(d))


_CACHE: dict = {}


def instanz(familie: str, idx: int) -> Instanz:
    """Die Instanz (Familie, Nummer); im Prozess zwischengespeichert."""
    key = (familie, idx)
    if key not in _CACHE:
        n = groesse(familie, idx)
        punkte = basis.rundtour_punkte(SplitMix64(basis.instanz_seed(familie, n, idx)), familie, n)
        _CACHE[key] = aus_punkten(punkte, familie, idx)
    return _CACHE[key]


def test_menge(art: str) -> list:
    """Test-U: 30 gleichverteilte; Test-M: je 10 aus den drei Familien (Reihenfolge gleich, cluster, gitter)."""
    if art == "U":
        return [instanz("gleich", TEST_U_START + i) for i in range(TEST_ZAHL)]
    if art == "M":
        return [instanz(f, TEST_M_START + i) for f in FAMILIEN for i in range(TEST_ZAHL // 3)]
    raise ValueError(f"unbekannte Testmenge: {art}")


def pool(familie: str) -> list:
    return [instanz(familie, POOL_START + i) for i in range(POOL_JE_FAMILIE)]


def ziehe_konfigurationsinstanzen(art: str, m: int, rng) -> list:
    """m Konfigurationsinstanzen ohne Zurücklegen aus dem Pool.

    U: m gleichverteilte. M: reihum gleich, cluster, gitter (m = 5 gibt 2, 2, 1). Die Reihenfolge der Rückgabe ist die Reihenfolge,
    in der Racing die Instanzen abarbeitet: bei M reihum durch die Familien."""
    if art == "U":
        nummern = list(range(POOL_JE_FAMILIE))
        rng.shuffle(nummern)
        return [instanz("gleich", POOL_START + i) for i in nummern[:m]]
    if art == "M":
        gemischt = {}
        for f in FAMILIEN:
            nummern = list(range(POOL_JE_FAMILIE))
            rng.shuffle(nummern)
            gemischt[f] = nummern
        return [instanz(FAMILIEN[i % 3], POOL_START + gemischt[FAMILIEN[i % 3]][i // 3]) for i in range(m)]
    raise ValueError(f"unbekannte Art: {art}")


def gepackt(instanzen: list):
    """Abstandsmatrizen als aufgefülltes Feld (Zahl, N_MAX, N_MAX) samt n und Skala, für die Stapelrechnung in `esl_annealing.sa_stapel`."""
    gross = max(i.n for i in instanzen)
    dd = np.zeros((len(instanzen), gross, gross))
    for k, inst in enumerate(instanzen):
        dd[k, : inst.n, : inst.n] = np.asarray(inst.d)
    return dd, np.array([i.n for i in instanzen], dtype=np.int64), np.array([i.skala for i in instanzen])
