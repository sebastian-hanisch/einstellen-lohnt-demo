"""Beste bekannte Tour je Instanz: iterierte Lokalsuche mit 2-opt (steilster Abstieg) und Double-Bridge-Störung.

Das ist die Bezugslänge der Lücke. Sie ist NICHT als optimal bewiesen (Gegenprobe mit Held-Karp nur an kleinen Instanzen, siehe Tests).
Die Auswertungen dieser Rechnung gehören nicht zum Budget der Einstellverfahren; gezählt wird hier nichts."""

import numpy as np

import esl_basis as basis
from esl_rng import SplitMix64

STARTS = 3
STOERUNGEN = 300


def zwei_opt_abstieg(d: np.ndarray, tour: np.ndarray) -> np.ndarray:
    """Steilster 2-opt-Abstieg über die volle Nachbarschaft bis zum lokalen Optimum (Gleichstand: erster Zug in Zeilenreihenfolge)."""
    n = len(tour)
    oben = np.triu(np.ones((n, n), dtype=bool), 2)
    oben[0, n - 1] = False                      # Kanten (0,1) und (n−1,0) sind benachbart
    tour = tour.copy()
    while True:
        nach = np.roll(tour, -1)
        delta = d[np.ix_(tour, tour)] + d[np.ix_(nach, nach)] - d[tour, nach][:, None] - d[tour, nach][None, :]
        delta[~oben] = 0.0
        k = int(np.argmin(delta))
        a, b = divmod(k, n)
        if delta[a, b] > -1e-9:
            return tour
        tour[a + 1 : b + 1] = tour[a + 1 : b + 1][::-1].copy()


def double_bridge(tour: np.ndarray, rng: SplitMix64) -> np.ndarray:
    n = len(tour)
    schnitte = set()
    while len(schnitte) < 3:
        schnitte.add(1 + rng.below(n - 1))
    p, q, r = sorted(schnitte)
    return np.concatenate([tour[:p], tour[q:r], tour[p:q], tour[r:]])


def beste_bekannte(d_liste, seed: int, starts: int = STARTS, stoerungen: int = STOERUNGEN) -> tuple:
    """(Länge, Tour) der besten gefundenen Tour; Länge mit `basis.tourlaenge` neu berechnet."""
    d = np.asarray(d_liste)
    n = len(d)
    beste_tour, beste = None, float("inf")
    for s in range(starts):
        rng = SplitMix64(seed + 7919 * s)
        start = list(range(n))
        rng.shuffle(start)
        tour = zwei_opt_abstieg(d, np.array(start))
        laenge = basis.tourlaenge(d_liste, tour.tolist())
        for _ in range(stoerungen):
            kandidat = zwei_opt_abstieg(d, double_bridge(tour, rng))
            lk = basis.tourlaenge(d_liste, kandidat.tolist())
            if lk <= laenge + 1e-9:
                tour, laenge = kandidat, lk
        if laenge < beste:
            beste, beste_tour = laenge, tour.tolist()
    return beste, beste_tour
