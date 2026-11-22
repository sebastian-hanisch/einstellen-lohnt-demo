"""Racing in einer Runde nach dem F-Race-Prinzip (Birattari u. a. 2002): Friedman-Test, bei Ablehnung Conover-Nachtest gegen den Besten.

Eigene vereinfachte Umsetzung, NICHT irace. Die Conover-Schwelle ist eine Handformel; eine unabhängige Referenz dafür ist nicht bekannt
(Tests prüfen sie nur gegen die Handrechnung und über Eigenschaften).

Matrix: Zeilen = Instanzen (Blöcke), Spalten = Kandidaten, Einträge = Lücken (kleiner ist besser)."""

import math
from fractions import Fraction

import numpy as np
from scipy import stats

ALPHA = 0.05
ERSTER_TEST = 3          # erster Test nach 3 Instanzen
MINDEST_REST = 3         # Racing endet bei höchstens 3 Überlebenden


def raenge(zeile) -> list:
    """Ränge 1 … k einer Zeile, bei Gleichstand der mittlere Rang (als float, bei Bruch-Eingabe exakt halbzahlig)."""
    k = len(zeile)
    ordnung = sorted(range(k), key=lambda j: zeile[j])
    rang = [0.0] * k
    pos = 0
    while pos < k:
        ende = pos
        while ende + 1 < k and zeile[ordnung[ende + 1]] == zeile[ordnung[pos]]:
            ende += 1
        mittel = (pos + ende) / 2 + 1
        for q in range(pos, ende + 1):
            rang[ordnung[q]] = mittel
        pos = ende + 1
    return rang


def rangmatrix(matrix) -> np.ndarray:
    return np.array([raenge(list(z)) for z in matrix], dtype=float)


def friedman(matrix) -> tuple:
    """(Statistik, p-Wert) des Friedman-Tests mit Gleichstandskorrektur; (nan, 1.0), wenn er nicht definiert ist
    (weniger als 2 Instanzen, weniger als 3 Kandidaten oder alle Zeilen ganz im Gleichstand)."""
    m = np.asarray(matrix, dtype=float)
    b, k = m.shape
    if b < 2 or k < 3:
        return float("nan"), 1.0
    r = rangmatrix(m)
    summe = r.sum(axis=0)
    gleich = 0.0
    for zeile in m:
        _, anzahl = np.unique(zeile, return_counts=True)
        gleich += float(((anzahl ** 3) - anzahl).sum())
    korrektur = 1.0 - gleich / (k * (k * k - 1) * b)
    if korrektur <= 0.0:
        return float("nan"), 1.0
    statistik = (12.0 / (b * k * (k + 1)) * float((summe ** 2).sum()) - 3.0 * b * (k + 1)) / korrektur
    return statistik, float(stats.chi2.sf(statistik, k - 1))


def friedman_bruch(matrix) -> Fraction:
    """Friedman-Statistik exakt als Bruch (nur ohne Gleichstände): 12/(b k (k+1)) · Σ R_j² − 3 b (k+1)."""
    b, k = len(matrix), len(matrix[0])
    summen = [Fraction(0)] * k
    for zeile in matrix:
        if len(set(zeile)) != k:
            raise ValueError("Bruchfassung nur ohne Gleichstände")
        for j, rg in enumerate(raenge(list(zeile))):
            summen[j] += Fraction(int(rg))
    return Fraction(12, b * k * (k + 1)) * sum(s * s for s in summen) - 3 * b * (k + 1)


def conover(r: np.ndarray, alpha: float = ALPHA) -> dict:
    """Größen des Conover-Nachtests aus der Rangmatrix: A = Σ Ränge², Zähler 2 (b A − Σ R_j²), Nenner (b − 1)(k − 1),
    Schwelle t(1 − α/2; Nenner) · √(Zähler/Nenner). Ein Kandidat scheidet aus, wenn seine Rangsumme die kleinste um mehr als die Schwelle übertrifft."""
    b, k = r.shape
    summe = r.sum(axis=0)
    a = float((r ** 2).sum())
    zaehler = 2.0 * (b * a - float((summe ** 2).sum()))
    nenner = (b - 1) * (k - 1)
    schwelle = float("inf") if nenner <= 0 or zaehler <= 0 else float(stats.t.ppf(1 - alpha / 2, nenner)) * math.sqrt(zaehler / nenner)
    return {"A": a, "zaehler": zaehler, "nenner": nenner, "schwelle": schwelle}


def racing_schritt(matrix, alpha: float = ALPHA) -> dict:
    """Ein Prüfschritt: wer bleibt? Rückgabe mit Rangsummen, Statistik, p, Schwelle und der Liste der Spalten, die bleiben.

    Ohne Ablehnung des Friedman-Tests (p ≥ α) oder wenn der Test nicht definiert ist, bleiben alle. Der Kandidat mit der kleinsten Rangsumme bleibt immer."""
    m = np.asarray(matrix, dtype=float)
    b, k = m.shape
    r = rangmatrix(m)
    summe = r.sum(axis=0)
    statistik, p = friedman(m)
    aus = {"rangsummen": summe.tolist(), "statistik": statistik, "p": p, "nachtest": False, "schwelle": None, "bleiben": list(range(k))}
    if not (p < alpha):
        return aus
    c = conover(r, alpha)
    aus.update(nachtest=True, schwelle=c["schwelle"], A=c["A"], zaehler=c["zaehler"], nenner=c["nenner"])
    kleinste = float(summe.min())
    aus["bleiben"] = [j for j in range(k) if summe[j] - kleinste <= c["schwelle"]]
    return aus


def anfangskandidaten(m: int, budget_laeufe: int) -> int:
    """min(2 ⌊R/m⌋, ⌊R/(2 · 3)⌋): höchstens so viele, dass die ersten drei Instanzen die Hälfte des Budgets kosten."""
    return min(2 * (budget_laeufe // m), budget_laeufe // (2 * ERSTER_TEST))


# Das Handbeispiel der Seite (erfundene Lücken in Prozent, keine Messung): 4 Kandidaten A bis D, 5 Instanzen.
HAND_NAMEN = ("A", "B", "C", "D")
HAND_LUECKEN = (
    ("4.1", "4.6", "3.9", "6.2"),
    ("3.8", "4.0", "4.4", "5.9"),
    ("4.3", "4.9", "4.0", "7.0"),
    ("3.7", "4.2", "3.6", "6.4"),
    ("4.0", "4.5", "4.1", "5.8"),
)


def hand_matrix(instanzen: int) -> list:
    return [[Fraction(x) for x in zeile] for zeile in HAND_LUECKEN[:instanzen]]
