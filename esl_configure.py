"""Einstellverfahren bei gleichem Gesamtbudget: Gitter, Zufallssuche, grobes Gitter mit mehreren Läufen, Racing; dazu Budgetformeln und Statistik.

Budget: R = 1 000 Läufe zu je B = 3 000 Auswertungen. Jede Strategie wählt die Einstellung mit der kleinsten mittleren Lücke auf den
Konfigurationsinstanzen (Gleichstand: der Kandidat mit der kleineren Nummer).

Die Strategien sind Generatoren: sie geben eine `Anfrage` (Läufe, die gerechnet werden sollen) heraus und bekommen die Lücken zurück. So lässt
sich eine Strategie mit erfundenen Lücken testen, und `treibe` rechnet die Anfragen vieler Wiederholungen in einem Stapel."""

import math
from dataclasses import dataclass

import numpy as np

import esl_annealing as sa
import esl_basis as basis
import esl_instances as I
import esl_racing as racing
from esl_rng import SplitMix64

R_LAEUFE = 1000
LOG_T0F = (-2.0, 0.5)            # Suchraum: log10 der Starttemperatur in Einheiten der Skala
C_BEREICH = (0.5, 6.0)           # Suchraum: Gesamtabkühlung in Zehnerpotenzen
STANDARD = (0.3, 3.0)            # geratene Standardeinstellung
PILOT = (1.0, 2.0)               # Wert aus dem Pilot der Vormessung (dort mit dem 1,8-fachen Budget gewählt)
GROB_T0F = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0)
GROB_C = (1.0, 2.0, 3.0, 4.0, 6.0)
GROB_ZELLEN = tuple((t, c) for t in GROB_T0F for c in GROB_C)        # 30 Zellen
FEIN_SEITE = 12


# --- Budgetformeln (ganze Zahlen) -------------------------------------------------------------------------------------------------------

def gitter_seite(m: int, budget: int = R_LAEUFE) -> int:
    """g = ⌊√(R/m)⌋: das größte quadratische Gitter, das mit einem Lauf je Zelle und Instanz ins Budget passt."""
    return math.isqrt(budget // m)


def zufall_kandidaten(m: int, r: int = 1, budget: int = R_LAEUFE) -> int:
    """⌊R/(m r)⌋ Kandidaten bei r Läufen je Kandidat und Instanz."""
    return budget // (m * r)


def grob_laeufe_je_zelle(m: int, budget: int = R_LAEUFE, zellen: int = len(GROB_ZELLEN)) -> int:
    """ρ = ⌊R/(Zellen · m)⌋ Läufe je Zelle und Instanz; 0 heißt: das Gitter passt nicht ins Budget (bei 30 Zellen ab m = 34)."""
    return budget // (zellen * m)


def gitter_punkte(g: int) -> list:
    """g × g Punkte, gleichmäßig über den Suchraum einschließlich der Ränder (g = 1: die Mitte)."""
    if g < 1:
        return []
    if g == 1:
        return [(10.0 ** ((LOG_T0F[0] + LOG_T0F[1]) / 2), (C_BEREICH[0] + C_BEREICH[1]) / 2)]
    xs = [LOG_T0F[0] + (LOG_T0F[1] - LOG_T0F[0]) * i / (g - 1) for i in range(g)]
    ys = [C_BEREICH[0] + (C_BEREICH[1] - C_BEREICH[0]) * i / (g - 1) for i in range(g)]
    return [(10.0 ** x, y) for x in xs for y in ys]


def zufalls_punkte(zahl: int, rng: SplitMix64, box: bool = False) -> list:
    """Gleichverteilt in (log10 t0f, c); `box`: nur im Bereich des groben Gitters (t0f 0,01 bis 3, c 1 bis 6)."""
    lo_x, hi_x = (-2.0, math.log10(3.0)) if box else LOG_T0F
    lo_y, hi_y = (1.0, 6.0) if box else C_BEREICH
    return [(10.0 ** (lo_x + (hi_x - lo_x) * rng.random()), lo_y + (hi_y - lo_y) * rng.random()) for _ in range(zahl)]


# --- Anfragen und ihre Auswertung --------------------------------------------------------------------------------------------------------

@dataclass
class Anfrage:
    instanzen: list      # je Lauf die Instanz
    t0f: list
    c: list
    seeds: list

    def __len__(self):
        return len(self.seeds)


@dataclass(frozen=True)
class Auswahl:
    t0f: float
    c: float
    kandidat: int
    kandidaten: int
    laeufe: int               # verbrauchte Läufe
    auswahlluecke: float      # mittlere Lücke des Gewählten auf den Konfigurationsinstanzen (optimistisch)


def lauf_nummer(rep: int, kandidat: int, wiederholung: int) -> int:
    return rep * 1_000_000 + kandidat * 1_000 + wiederholung


def seed_fuer(inst, zweck: int, rep: int, kandidat: int, wiederholung: int) -> int:
    return basis.lauf_seed(inst.code, zweck, lauf_nummer(rep, kandidat, wiederholung))


class Auswerter:
    """Rechnet Anfragen mit der Stapelfassung des Annealing und gibt Lücken in Prozent gegen die beste bekannte Länge zurück."""

    def __init__(self, referenz: dict, budget: int = sa.B_STANDARD, stapel: int = 20000):
        self.referenz = referenz
        self.budget = budget
        self.stapel = stapel
        self.laeufe = 0

    def __call__(self, anfrage: Anfrage) -> np.ndarray:
        if len(anfrage) == 0:
            return np.zeros(0)
        einzig = {}
        for inst in anfrage.instanzen:
            einzig.setdefault(inst.schluessel, inst)
        liste = list(einzig.values())
        platz = {inst.schluessel: k for k, inst in enumerate(liste)}
        dd, n, skala = I.gepackt(liste)
        idx = np.array([platz[inst.schluessel] for inst in anfrage.instanzen], dtype=np.int64)
        ref = np.array([self.referenz[inst.schluessel] for inst in liste])[idx]
        t0f, c = np.asarray(anfrage.t0f, dtype=float), np.asarray(anfrage.c, dtype=float)
        beste = np.empty(len(anfrage))
        for a in range(0, len(anfrage), self.stapel):
            teil = slice(a, a + self.stapel)
            beste[teil] = sa.sa_stapel(dd, idx[teil], n[idx[teil]], skala[idx[teil]], t0f[teil], c[teil], anfrage.seeds[teil], self.budget)
        self.laeufe += len(anfrage)
        return (beste - ref) / ref * 100.0


def treibe(generatoren: list, auswerter) -> list:
    """Führt viele Generatoren im Gleichschritt: sammelt ihre Anfragen, rechnet sie in einem Aufruf und verteilt die Lücken. Rückgabe: ihre Ergebnisse."""
    ergebnis = [None] * len(generatoren)
    offen = {}
    for k, g in enumerate(generatoren):
        try:
            offen[k] = next(g)
        except StopIteration as stop:
            ergebnis[k] = stop.value
    while offen:
        reihenfolge = list(offen)
        gesamt = Anfrage([], [], [], [])
        for k in reihenfolge:
            a = offen[k]
            gesamt.instanzen += list(a.instanzen)
            gesamt.t0f += list(a.t0f)
            gesamt.c += list(a.c)
            gesamt.seeds += list(a.seeds)
        luecken = auswerter(gesamt)
        pos = 0
        for k in reihenfolge:
            teil = luecken[pos : pos + len(offen[k])]
            pos += len(offen[k])
            try:
                offen[k] = generatoren[k].send(teil)
            except StopIteration as stop:
                ergebnis[k] = stop.value
                del offen[k]
    return ergebnis


# --- Strategien (Generatoren) ------------------------------------------------------------------------------------------------------------

def strategie_tabelle(kandidaten: list, instanzen: list, laeufe_je: int, zweck: int, rep: int):
    """Jeder Kandidat bekommt auf jeder Instanz `laeufe_je` Läufe; gewählt wird die kleinste mittlere Lücke (Gitter, Zufallssuche, grobes Gitter)."""
    zahl, m = len(kandidaten), len(instanzen)
    if zahl == 0 or m == 0 or laeufe_je < 1:
        raise ValueError("kein Kandidat, keine Instanz oder kein Lauf: das Budget reicht nicht für diese Anlage")
    a = Anfrage([], [], [], [])
    for k, (t0f, c) in enumerate(kandidaten):
        for inst in instanzen:
            for w in range(laeufe_je):
                a.instanzen.append(inst)
                a.t0f.append(t0f)
                a.c.append(c)
                a.seeds.append(seed_fuer(inst, zweck, rep, k, w))
    luecken = yield a
    mittel = np.asarray(luecken, dtype=float).reshape(zahl, m * laeufe_je).mean(axis=1)
    bester = int(np.argmin(mittel))            # Gleichstand: kleinste Nummer
    return Auswahl(kandidaten[bester][0], kandidaten[bester][1], bester, zahl, zahl * m * laeufe_je, float(mittel[bester]))


def strategie_racing(kandidaten: list, instanzen: list, zweck: int, rep: int, budget: int = R_LAEUFE):
    """Racing in einer Runde: Instanz für Instanz ein Lauf je Überlebendem; ab der dritten Instanz nach jeder Instanz ein Prüfschritt.

    Ende: Instanzen aufgebraucht, höchstens 3 Überlebende, oder die nächste Instanz passt nicht mehr ins Budget. Gewählt wird unter den
    Überlebenden die kleinste mittlere Lücke über die gerechneten Instanzen."""
    if not kandidaten or not instanzen:
        raise ValueError("kein Kandidat oder keine Instanz")
    lebend = list(range(len(kandidaten)))
    zeilen = []                        # je Instanz: {Kandidat: Lücke}
    verbraucht = 0
    for inst in instanzen:
        if verbraucht + len(lebend) > budget:
            break
        luecken = yield Anfrage([inst] * len(lebend), [kandidaten[k][0] for k in lebend], [kandidaten[k][1] for k in lebend],
                                [seed_fuer(inst, zweck, rep, k, 0) for k in lebend])
        zeilen.append({k: float(v) for k, v in zip(lebend, luecken)})
        verbraucht += len(lebend)
        if len(zeilen) >= racing.ERSTER_TEST and len(lebend) > racing.MINDEST_REST:
            schritt = racing.racing_schritt([[z[k] for k in lebend] for z in zeilen])
            lebend = [lebend[j] for j in schritt["bleiben"]]
        if len(lebend) <= racing.MINDEST_REST and len(zeilen) >= racing.ERSTER_TEST:
            break
    if not zeilen:
        raise ValueError("das Budget reicht nicht für eine Instanz")
    mittel = [sum(z[k] for z in zeilen) / len(zeilen) for k in lebend]
    bester = min(range(len(lebend)), key=lambda j: (mittel[j], lebend[j]))
    k = lebend[bester]
    return Auswahl(kandidaten[k][0], kandidaten[k][1], k, len(kandidaten), verbraucht, float(mittel[bester]))


STRATEGIEN = ("gitter", "zufall", "racing", "grob", "zufall_box", "zufall_r5", "zufall_r25")
STRATEGIE_TEXT = {
    "gitter": "Gitter g × g",
    "zufall": "Zufallssuche",
    "racing": "Racing",
    "grob": "grobes Gitter, mehrere Läufe",
    "zufall_box": "Zufallssuche in der Box",
    "zufall_r5": "Zufallssuche, 5 Läufe je Kandidat",
    "zufall_r25": "Zufallssuche, 25 Läufe je Kandidat",
}
STRATEGIE_CODE = {name: k + 1 for k, name in enumerate(STRATEGIEN)}
ZWECK_KANDIDATEN, ZWECK_INSTANZEN, ZWECK_TEST, ZWECK_GRUNDLINIE = 900, 800, 500, 600


def strategie(name: str, instanzen: list, bed_code: int, rep: int):
    """Generator der Strategie `name` für die Konfigurationsinstanzen einer Wiederholung; Kandidaten aus einem eigenen Strom je (Bedingung, Strategie, Wiederholung)."""
    m = len(instanzen)
    code = STRATEGIE_CODE[name]
    zweck = 1000 * code + bed_code
    rng = SplitMix64(basis.lauf_seed(bed_code, ZWECK_KANDIDATEN + code, rep))
    if name == "gitter":
        return strategie_tabelle(gitter_punkte(gitter_seite(m)), instanzen, 1, zweck, rep)
    if name == "zufall":
        return strategie_tabelle(zufalls_punkte(zufall_kandidaten(m), rng), instanzen, 1, zweck, rep)
    if name == "zufall_box":
        return strategie_tabelle(zufalls_punkte(zufall_kandidaten(m), rng, box=True), instanzen, 1, zweck, rep)
    if name in ("zufall_r5", "zufall_r25"):
        r = int(name.split("_r")[1])
        return strategie_tabelle(zufalls_punkte(zufall_kandidaten(m, r), rng), instanzen, r, zweck, rep)
    if name == "grob":
        return strategie_tabelle(list(GROB_ZELLEN), instanzen, grob_laeufe_je_zelle(m), zweck, rep)
    if name == "racing":
        return strategie_racing(zufalls_punkte(racing.anfangskandidaten(m, R_LAEUFE), rng), instanzen, zweck, rep)
    raise ValueError(f"unbekannte Strategie: {name}")


def konfigurationsinstanzen(art: str, rep: int, m: int) -> list:
    """Die ersten m der 50 Instanzen, die Wiederholung `rep` für die Art (U oder M) zieht: verschachtelt (m = 5 liegt in m = 20 liegt in m = 50)
    und für alle Strategien einer Wiederholung gleich."""
    if not 1 <= m <= 50:
        raise ValueError("m zwischen 1 und 50")
    rng = SplitMix64(basis.lauf_seed(0 if art == "U" else 1, ZWECK_INSTANZEN, rep))
    return I.ziehe_konfigurationsinstanzen(art, 50, rng)[:m]


def test_anfrage(t0f: float, c: float, art: str, zweck: int, rep: int, laeufe: int) -> Anfrage:
    """Frische Testläufe: `laeufe` je Testinstanz, Zufalls-Seeds je (Zweck, Wiederholung), also für jede Strategie und Wiederholung neue Läufe."""
    insts = I.test_menge(art)
    a = Anfrage([], [], [], [])
    for inst in insts:
        for w in range(laeufe):
            a.instanzen.append(inst)
            a.t0f.append(t0f)
            a.c.append(c)
            a.seeds.append(seed_fuer(inst, zweck, rep, 0, w))
    return a


def wiederholung(name: str, art: str, m: int, rep: int, bed_code: int, tests=("U", "M"), test_laeufe: int = 10):
    """Eine Wiederholung einer Strategie: einstellen, dann die gewählte Einstellung mit frischen Läufen auf den Testmengen bewerten."""
    wahl = yield from strategie(name, konfigurationsinstanzen(art, rep, m), bed_code, rep)
    zeile = {"t0f": wahl.t0f, "c": wahl.c, "laeufe": wahl.laeufe, "kandidaten": wahl.kandidaten, "auswahl": wahl.auswahlluecke}
    for k, test in enumerate(tests):
        zweck = 1000 * (ZWECK_TEST + STRATEGIE_CODE[name]) + 100 * (k + 1) + bed_code
        luecken = yield test_anfrage(wahl.t0f, wahl.c, test, zweck, rep, test_laeufe)
        je_instanz = np.asarray(luecken).reshape(I.TEST_ZAHL, test_laeufe).mean(axis=1)
        zeile[f"test_{test}"] = float(je_instanz.mean())
        zeile[f"inst_{test}"] = je_instanz
    return zeile


def grundlinie(einstellung: tuple, kennung: int, rep: int, tests=("U", "M"), test_laeufe: int = 10):
    """Feste Einstellung (Standard oder Pilot-Wert) mit frischen Testläufen je Wiederholung."""
    zeile = {"t0f": einstellung[0], "c": einstellung[1], "laeufe": 0, "kandidaten": 1, "auswahl": float("nan")}
    for k, test in enumerate(tests):
        luecken = yield test_anfrage(einstellung[0], einstellung[1], test, 1000 * (ZWECK_GRUNDLINIE + kennung) + 100 * (k + 1), rep, test_laeufe)
        je_instanz = np.asarray(luecken).reshape(I.TEST_ZAHL, test_laeufe).mean(axis=1)
        zeile[f"test_{test}"] = float(je_instanz.mean())
        zeile[f"inst_{test}"] = je_instanz
    return zeile


# --- Statistik ---------------------------------------------------------------------------------------------------------------------------

def bootstrap_intervall(werte, seed: int = 20261121, zuege: int = 2000, niveau: float = 0.95) -> tuple:
    """Perzentil-Bootstrap-Intervall des Mittelwerts; Ziehungen aus SplitMix64 (auf jeder Plattform dieselben)."""
    x = np.asarray(werte, dtype=float)
    n = len(x)
    if n == 0:
        raise ValueError("keine Werte")
    if n == 1:
        return float(x[0]), float(x[0])
    with np.errstate(over="ignore"):
        zustand = np.uint64(seed & ((1 << 64) - 1)) + np.arange(1, zuege * n + 1, dtype=np.uint64) * sa._GAMMA
        idx = (sa._mische(zustand) % np.uint64(n)).astype(np.int64).reshape(zuege, n)
    mittel = x[idx].mean(axis=1)
    rand = (1 - niveau) / 2 * 100
    return float(np.percentile(mittel, rand)), float(np.percentile(mittel, 100 - rand))


SCHWELLE_PUNKTE = 0.10


def vergleich(diff_wiederholungen, diff_instanzen=None, schwelle: float = SCHWELLE_PUNKTE) -> dict:
    """Regel „A schlägt B“ (A minus B, kleiner ist besser): mittlere gepaarte Differenz höchstens −0,10 Prozentpunkte UND das 95-%-Bootstrap-Intervall
    über die Wiederholungen ganz unter 0 UND (falls gegeben) das Intervall über die Testinstanzen ganz unter 0. Sonst: kein Unterschied festgestellt
    (das heißt nicht „gleichwertig“). `umgekehrt`: dieselbe Regel für B gegen A."""
    d = np.asarray(diff_wiederholungen, dtype=float)
    mittel = float(d.mean())
    lo, hi = bootstrap_intervall(d)
    aus = {"mittel": mittel, "lo": lo, "hi": hi, "besser_in": int((d < 0).sum()), "zahl": int(len(d)), "lo_inst": None, "hi_inst": None}
    unter = hi < 0
    ueber = lo > 0
    if diff_instanzen is not None:
        lo_i, hi_i = bootstrap_intervall(np.asarray(diff_instanzen, dtype=float), seed=20261122)
        aus["lo_inst"], aus["hi_inst"] = lo_i, hi_i
        unter = unter and hi_i < 0
        ueber = ueber and lo_i > 0
    aus["schlaegt"] = bool(mittel <= -schwelle and unter)
    aus["umgekehrt"] = bool(mittel >= schwelle and ueber)
    return aus
