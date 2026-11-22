"""Simulated Annealing für die Rundtour mit 2-opt-Zügen: eine lesbare Einzelfassung mit echtem Zähler und eine Stapelfassung in numpy.

Zählweise „voll“ der Linie (Definition in `esl_basis.py`): die Länge der zufälligen Starttour zählt 1 Auswertung, jeder der B − 1 vorgeschlagenen
Züge (Längenänderung aus vier Kanten) zählt 1, ob er angenommen wird oder nicht. Ein Lauf hat damit genau B Auswertungen. Ein Annealing durchsucht
keine Nachbarschaft; der Zug wird gleichverteilt aus der vollen 2-opt-Nachbarschaft gezogen (n(n − 3)/2 Züge, keine Nachbarlisten).

Parameter: Starttemperatur T0 = t0f · s (s = Skala der Instanz) und Gesamtabkühlung c in Zehnerpotenzen; Schritt t = 1 … B − 1 hat die Temperatur
T0 · 10^(−c (t − 1)/(B − 1)). Gewertet wird die beste gesehene Länge.

Zufall: je Lauf ein SplitMix64-Strom. Ziehungen in fester Reihenfolge: n − 1 für die Starttour (Fisher-Yates wie `SplitMix64.shuffle`), dann je
Schritt drei (Kante i, Abstand der zweiten Kante, Annahmezahl u; u wird auch gezogen, wenn der Zug ohnehin angenommen wird). Dadurch ist die k-te
Ziehung eines Laufs eine feste Funktion von Zufalls-Seed und k, und die Stapelfassung rechnet dieselben Läufe wie die Einzelfassung.
"""

import math

import numpy as np

import esl_basis as basis
from esl_rng import MASK, SplitMix64

B_STANDARD = 3000
_GAMMA = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)
_S30, _S27, _S31, _S11 = np.uint64(30), np.uint64(27), np.uint64(31), np.uint64(11)
_ZWEI53 = float(1 << 53)


class Zaehler:
    """Zählt Auswertungen (volle Tourlängen und Zugbewertungen getrennt)."""

    def __init__(self):
        self.touren = 0
        self.zuege = 0

    @property
    def gesamt(self) -> int:
        return self.touren + self.zuege


def bewerte_tour(d, tour, zaehler: Zaehler) -> float:
    """Länge einer vollständigen Tour: 1 Auswertung."""
    zaehler.touren += 1
    return basis.tourlaenge(d, tour)


def bewerte_zug(d, tour, a: int, b: int, zaehler: Zaehler) -> float:
    """Längenänderung des 2-opt-Zugs, der die Kanten (a, a+1) und (b, b+1) ersetzt (Positionen, a < b): 1 Auswertung."""
    zaehler.zuege += 1
    n = len(tour)
    ta, ta1, tb, tb1 = tour[a], tour[a + 1], tour[b], tour[(b + 1) % n]
    return d[ta][tb] + d[ta1][tb1] - d[ta][ta1] - d[tb][tb1]


def zug_aus_ziehung(n: int, r1: int, r2: int) -> tuple:
    """Zwei Zufallszahlen → ein Zug (a, b) mit a < b: Kante i = r1 mod n, zweite Kante im Abstand 2 … n − 2 dahinter.

    Jedes ungeordnete Paar nicht benachbarter Kanten entsteht auf genau zwei Wegen, die Ziehung ist also gleichverteilt über die n(n − 3)/2 Züge."""
    i = r1 % n
    j = (i + 2 + r2 % (n - 3)) % n
    return (i, j) if i < j else (j, i)


def temperatur(t0: float, c: float, schritt: int, budget: int) -> float:
    """Temperatur im Schritt 1 … budget − 1."""
    return t0 * 10.0 ** (-c * ((schritt - 1) / (budget - 1)))


def sa_lauf(d, skala: float, t0f: float, c: float, seed: int, budget: int = B_STANDARD, zaehler: Zaehler | None = None, spur: bool = False) -> dict:
    """Ein Annealing-Lauf (Einzelfassung). Rückgabe: beste Länge, beste Tour, Zähler, auf Wunsch die Spur (aktuelle und beste Länge je Schritt)."""
    n = len(d)
    if n < 5:
        raise ValueError("mindestens 5 Orte (sonst gibt es keinen 2-opt-Zug mit Abstand 2 … n − 2)")
    if budget < 1:
        raise ValueError("Budget mindestens 1 Auswertung")
    zaehler = zaehler or Zaehler()
    rng = SplitMix64(seed)
    tour = list(range(n))
    rng.shuffle(tour)
    laenge = bewerte_tour(d, tour, zaehler)
    beste, beste_tour = laenge, tour[:]
    t0 = t0f * skala
    verlauf = [(laenge, beste)] if spur else None
    angenommen = 0
    for schritt in range(1, budget):
        a, b = zug_aus_ziehung(n, rng.next_u64(), rng.next_u64())
        u = rng.random()
        delta = bewerte_zug(d, tour, a, b, zaehler)
        if delta <= 0.0 or u < math.exp(-delta / temperatur(t0, c, schritt, budget)):
            tour[a + 1 : b + 1] = tour[a + 1 : b + 1][::-1]
            laenge += delta
            angenommen += 1
            if laenge < beste:
                beste, beste_tour = laenge, tour[:]
        if spur:
            verlauf.append((laenge, beste))
    return {"beste": beste, "tour": beste_tour, "zaehler": zaehler, "angenommen": angenommen, "spur": verlauf}


def _mische(zustand: np.ndarray) -> np.ndarray:
    z = zustand ^ (zustand >> _S30)
    z = z * _M1
    z ^= z >> _S27
    z *= _M2
    z ^= z >> _S31
    return z


def sa_stapel(dd: np.ndarray, inst: np.ndarray, n: np.ndarray, skala: np.ndarray, t0f: np.ndarray, c: np.ndarray, seeds, budget: int = B_STANDARD) -> np.ndarray:
    """Viele Annealing-Läufe gleichzeitig; gibt die beste Länge je Lauf zurück (gleiche Läufe wie `sa_lauf` bei gleichem Zufalls-Seed).

    dd: (Instanzen, N, N) aufgefüllte Abstandsmatrizen; inst, n, skala, t0f, c, seeds: je Lauf (Länge R). `n` und `skala` gehören zur Instanz des Laufs."""
    inst = np.asarray(inst, dtype=np.int64)
    n = np.asarray(n, dtype=np.int64)
    lauf = len(inst)
    if lauf == 0:
        return np.zeros(0)
    gross = dd.shape[1]
    flach = dd.reshape(-1)
    basis_index = inst * (gross * gross)
    zustand = np.array([int(s) & MASK for s in seeds], dtype=np.uint64)
    n_u = n.astype(np.uint64)
    zeilen = np.arange(lauf)
    spalten = np.arange(gross, dtype=np.int64)[None, :]
    tour = np.broadcast_to(spalten, (lauf, gross)).copy()
    with np.errstate(over="ignore"):
        # Starttour: Fisher-Yates von Position n − 1 abwärts, je Lauf ab seiner eigenen Größe
        for i in range(gross - 1, 0, -1):
            aktiv = np.nonzero(n > i)[0]
            if len(aktiv) == 0:
                continue
            zustand[aktiv] += _GAMMA
            j = (_mische(zustand[aktiv]) % np.uint64(i + 1)).astype(np.int64)
            ti, tj = tour[aktiv, i].copy(), tour[aktiv, j].copy()
            tour[aktiv, i], tour[aktiv, j] = tj, ti
        # Startlänge in Tourreihenfolge ab Position 0 (wie basis.tourlaenge)
        laenge = np.zeros(lauf)
        for p in range(gross):
            aktiv = n > p
            nach = np.where(p + 1 < n, p + 1, 0)
            laenge += np.where(aktiv, flach[basis_index + tour[zeilen, np.minimum(p, n - 1)] * gross + tour[zeilen, nach]], 0.0)
        beste = laenge.copy()
        t0 = np.asarray(t0f, dtype=float) * np.asarray(skala, dtype=float)
        c = np.asarray(c, dtype=float)
        n3 = (n - 3).astype(np.uint64)
        for schritt in range(1, budget):
            zustand += _GAMMA
            i = (_mische(zustand) % n_u).astype(np.int64)
            zustand += _GAMMA
            j = (i + 2 + (_mische(zustand) % n3).astype(np.int64)) % n
            zustand += _GAMMA
            u = (_mische(zustand) >> _S11) / _ZWEI53
            a = np.minimum(i, j)
            b = np.maximum(i, j)
            b1 = b + 1
            b1[b1 == n] = 0
            ta = tour[zeilen, a] * gross + basis_index
            ta1 = tour[zeilen, a + 1]
            tb = tour[zeilen, b]
            tb1 = tour[zeilen, b1]
            delta = flach[ta + tb] + flach[basis_index + ta1 * gross + tb1] - flach[ta + ta1] - flach[basis_index + tb * gross + tb1]
            temp = t0 * 10.0 ** (-c * ((schritt - 1) / (budget - 1)))
            nimm = (delta <= 0.0) | (u < np.exp(-np.maximum(delta, 0.0) / temp))
            wer = np.nonzero(nimm)[0]
            if len(wer):
                laenge[wer] += delta[wer]
                aw, bw = a[wer, None], b[wer, None]
                quelle = np.where((spalten > aw) & (spalten <= bw), aw + 1 + bw - spalten, spalten)
                tour[wer] = np.take_along_axis(tour[wer], quelle, axis=1)
                np.minimum(beste, laenge, out=beste)
    return beste
