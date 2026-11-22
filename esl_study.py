"""Die Messreihe der Demo: Bedingungen, Rechnen in Teilen, Zusammenfassen und Lesen der eingefrorenen Datei `data/esl_studie.json`.

Die Messreihe hat rund 3,9 Millionen Annealing-Läufe und wird vorgerechnet (`tools/esl_make_studie.py`); die App liest nur die Datei.
Zähleinheit aller Vergleiche: die Wiederholung (Konfigurationsinstanzen, Kandidaten und alle Läufe neu). Die Testinstanzen sind fest."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

import esl_configure as K
import esl_instances as I

DATEN = Path(__file__).resolve().parent / "data"
TEST_LAEUFE = 10                  # frische Läufe je Testinstanz und Wiederholung, für jede Strategie gleich
LANDSCHAFT_LAEUFE = {"grob": 40, "fein": 10}

# Bedingung: Name → (Art der Konfigurationsinstanzen, m, Kennung, Strategien, Wiederholungen, Testmengen)
BEDINGUNGEN = {
    "U5": ("U", 5, 1, ("gitter", "zufall", "racing"), 50, ("U", "M")),
    "U20": ("U", 20, 2, ("gitter", "zufall", "racing"), 50, ("U", "M")),
    "U50": ("U", 50, 3, ("gitter", "zufall", "racing"), 50, ("U", "M")),
    "M5": ("M", 5, 4, ("gitter", "zufall", "racing", "zufall_r5", "zufall_r25"), 50, ("U", "M")),
    "M20": ("M", 20, 5, ("gitter", "zufall", "racing"), 50, ("U", "M")),
    "M50": ("M", 50, 6, ("gitter", "zufall", "racing"), 50, ("U", "M")),
    "M3": ("M", 3, 11, ("grob", "zufall", "zufall_box", "racing"), 100, ("M",)),
    "M6": ("M", 6, 12, ("grob", "zufall", "zufall_box", "racing"), 100, ("M",)),
    "M12": ("M", 12, 13, ("grob", "zufall", "zufall_box", "racing"), 100, ("M",)),
}
GLEICHES_BUDGET_WIE_V4 = ("U5", "U20", "U50", "M5", "M20", "M50")     # die sechs Bedingungen mit Gitter, Zufallssuche, Racing
GROBES_GITTER = ("M3", "M6", "M12")
GRUNDLINIEN = {"standard": (K.STANDARD, 1), "pilot": (K.PILOT, 2)}
GRUNDLINIEN_WIEDERHOLUNGEN = 100


def bedingung_text(name: str) -> str:
    art, m = BEDINGUNGEN[name][0], BEDINGUNGEN[name][1]
    return f"{'einheitlich (U)' if art == 'U' else 'gemischt (M)'}, m = {m}"


@lru_cache(maxsize=1)
def referenz() -> dict:
    roh = json.loads((DATEN / "esl_referenz.json").read_text(encoding="utf-8"))
    return {k: float(v) for k, v in roh["laengen"].items()}


# --- Rechnen ------------------------------------------------------------------------------------------------------------------------------

def rechne_bedingung(name: str, reps, strategien=None, auswerter=None) -> dict:
    """Rechnet die Wiederholungen `reps` einer Bedingung: {Strategie: [Zeile je Wiederholung]}."""
    art, m, code, alle, _, tests = BEDINGUNGEN[name]
    strategien = strategien or alle
    auswerter = auswerter or K.Auswerter(referenz())
    paare = [(s, r) for s in strategien for r in reps]
    zeilen = K.treibe([K.wiederholung(s, art, m, r, code, tests, TEST_LAEUFE) for s, r in paare], auswerter)
    aus = {s: [] for s in strategien}
    for (s, r), z in zip(paare, zeilen):
        z["rep"] = r
        aus[s].append(z)
    return aus


def rechne_grundlinien(reps, auswerter=None) -> dict:
    auswerter = auswerter or K.Auswerter(referenz())
    paare = [(g, r) for g in GRUNDLINIEN for r in reps]
    zeilen = K.treibe([K.grundlinie(GRUNDLINIEN[g][0], GRUNDLINIEN[g][1], r, ("U", "M"), TEST_LAEUFE) for g, r in paare], auswerter)
    aus = {g: [] for g in GRUNDLINIEN}
    for (g, r), z in zip(paare, zeilen):
        z["rep"] = r
        aus[g].append(z)
    return aus


def raster_zellen(raster: str) -> list:
    return list(K.GROB_ZELLEN) if raster == "grob" else K.gitter_punkte(K.FEIN_SEITE)


def rechne_landschaft(raster: str, test: str, variante: int = 0, laeufe: int | None = None, auswerter=None, nur=None) -> dict:
    """Mittlere Testlücke je Zelle des Rasters; `variante` wählt einen anderen Satz Zufalls-Seeds (0: Hauptmessung, 1: Gegenprobe).

    `nur`: Liste von Zellennummern des Rasters (Stichprobe); die Zufalls-Seeds hängen an der Zellennummer, eine Stichprobe rechnet also dieselben Läufe."""
    auswerter = auswerter or K.Auswerter(referenz())
    alle = raster_zellen(raster)
    nummern = list(range(len(alle))) if nur is None else list(nur)
    zellen = [alle[k] for k in nummern]
    laeufe = laeufe or LANDSCHAFT_LAEUFE[raster]
    insts = I.test_menge(test)
    zweck = 700 + (1 if raster == "grob" else 2) + (10 if test == "M" else 0)
    a = K.Anfrage([], [], [], [])
    for k, (t0f, c) in zip(nummern, zellen):
        for inst in insts:
            for w in range(laeufe):
                a.instanzen.append(inst)
                a.t0f.append(t0f)
                a.c.append(c)
                a.seeds.append(K.seed_fuer(inst, zweck, variante, k, w))
    g = auswerter(a).reshape(len(zellen), len(insts), laeufe)
    je_instanz = g.mean(axis=2)
    fehler = np.sqrt((g.var(axis=2, ddof=1) / laeufe).sum(axis=1)) / len(insts)      # Standardfehler des Zellenmittels aus der Streuung der Läufe
    return {"mittel": je_instanz.mean(axis=1).tolist(), "fehler": fehler.tolist(), "kleinste_luecke": float(g.min())}


# --- Zusammenfassen und Lesen -----------------------------------------------------------------------------------------------------------

def _rund(x, stellen=4):
    return [round(float(v), stellen) for v in x]


def fasse_strategie(zeilen: list, tests) -> dict:
    """Aus den Zeilen je Wiederholung die gespeicherte Form: Listen je Wiederholung, dazu je Testinstanz das Mittel über die Wiederholungen."""
    zeilen = sorted(zeilen, key=lambda z: z["rep"])
    aus = {
        "t0f": [float(f"{z['t0f']:.6g}") for z in zeilen],
        "c": _rund([z["c"] for z in zeilen]),
        "laeufe": [int(z["laeufe"]) for z in zeilen],
        "kandidaten": [int(z["kandidaten"]) for z in zeilen],
        "auswahl": [None if z["auswahl"] != z["auswahl"] else round(float(z["auswahl"]), 4) for z in zeilen],
    }
    for t in tests:
        aus[f"test_{t}"] = _rund([z[f"test_{t}"] for z in zeilen])
        aus[f"inst_{t}"] = _rund(np.mean([z[f"inst_{t}"] for z in zeilen], axis=0))
    return aus


@lru_cache(maxsize=1)
def lade() -> dict:
    return json.loads((DATEN / "esl_studie.json").read_text(encoding="utf-8"))


def strategie_daten(bed: str, name: str, daten: dict | None = None) -> dict:
    daten = daten or lade()
    if name in GRUNDLINIEN:
        g = daten["grundlinien"][name]
        zahl = BEDINGUNGEN[bed][4]
        return {k: (v[:zahl] if k.startswith("test_") else v) for k, v in g.items()}
    return daten["bedingungen"][bed][name]


def paar(bed: str, a: str, b: str, test: str, daten: dict | None = None) -> dict:
    """Gepaarter Vergleich A minus B auf der Testmenge `test` nach der Regel aus `esl_configure.vergleich` (beide Intervalle)."""
    da, db = strategie_daten(bed, a, daten), strategie_daten(bed, b, daten)
    diff = np.asarray(da[f"test_{test}"]) - np.asarray(db[f"test_{test}"])
    # je Testinstanz: das Mittel einer Grundlinie läuft über alle 100 Wiederholungen, das einer Strategie über ihre eigenen
    diff_inst = np.asarray(da[f"inst_{test}"]) - np.asarray(db[f"inst_{test}"])
    return K.vergleich(diff, diff_inst)


def kennzahlen(bed: str, name: str, test: str, daten: dict | None = None) -> dict:
    """Mittel, Standardabweichung und 90. Perzentil der Testlücke, verbrauchte Läufe, Auswahllücke und Siegerfluch (Test minus Auswahl)."""
    d = strategie_daten(bed, name, daten)
    t = np.asarray(d[f"test_{test}"], dtype=float)
    aus = {"mittel": float(t.mean()), "sd": float(t.std(ddof=1)), "p90": float(np.percentile(t, 90)), "zahl": int(len(t))}
    if name in GRUNDLINIEN:
        aus.update(laeufe_mittel=0.0, laeufe_min=0, laeufe_max=0, auswahl=None, fluch=None, kandidaten=1)
        return aus
    laeufe = np.asarray(d["laeufe"])
    wahl = np.asarray(d["auswahl"], dtype=float)
    aus.update(laeufe_mittel=float(laeufe.mean()), laeufe_min=int(laeufe.min()), laeufe_max=int(laeufe.max()),
               auswahl=float(wahl.mean()), fluch=float((t - wahl).mean()), kandidaten=int(d["kandidaten"][0]))
    return aus


def eigene_testmenge(bed: str) -> str:
    """Hauptmaß: einheitliche Konfigurationsinstanzen werden auf Test-U gemessen, gemischte auf Test-M."""
    return BEDINGUNGEN[bed][0]


def zaehle_schlaegt(a: str, b: str, bedingungen=GLEICHES_BUDGET_WIE_V4, daten: dict | None = None) -> dict:
    """In wie vielen Bedingungen schlägt A B (und umgekehrt), je auf der eigenen Testmenge der Bedingung."""
    paare = {bed: paar(bed, a, b, eigene_testmenge(bed), daten) for bed in bedingungen}
    return {"schlaegt": sum(p["schlaegt"] for p in paare.values()), "umgekehrt": sum(p["umgekehrt"] for p in paare.values()),
            "zahl": len(paare), "paare": paare}


def landschaft(raster: str, test: str, daten: dict | None = None, gegenprobe: bool = False) -> dict:
    """Zellen des Rasters mit mittlerer Testlücke und die Kennzahlen des Wärmebilds."""
    daten = daten or lade()
    eintrag = daten["landschaft"][raster + ("_gegenprobe" if gegenprobe else "")][test]
    zellen = raster_zellen(raster)
    mittel = np.asarray(eintrag["mittel"], dtype=float)
    beste = int(np.argmin(mittel))
    return {
        "zellen": zellen, "mittel": mittel, "fehler": np.asarray(eintrag["fehler"], dtype=float), "beste": beste, "beste_zelle": zellen[beste],
        "beste_luecke": float(mittel[beste]), "median": float(np.median(mittel)), "schlechteste": float(mittel.max()),
        "schlechteste_zelle": zellen[int(np.argmax(mittel))],
        "innerhalb_03": int((mittel <= mittel[beste] + 0.3).sum()), "innerhalb_10": int((mittel <= mittel[beste] + 1.0).sum()), "zahl": len(zellen),
        "laeufe": LANDSCHAFT_LAEUFE[raster],
    }


def zelle_wert(test: str, einstellung: tuple, daten: dict | None = None, gegenprobe: bool = False) -> float:
    """Mittlere Testlücke einer Zelle des groben Rasters."""
    land = landschaft("grob", test, daten, gegenprobe)
    return float(land["mittel"][list(K.GROB_ZELLEN).index(tuple(einstellung))])


def aufloesung(test: str, name: str = "standard", daten: dict | None = None) -> float:
    """Standardabweichung eines Mittels aus 300 Läufen (30 Testinstanzen × 10 Läufe) über die 100 Wiederholungen der Grundlinie."""
    daten = daten or lade()
    return float(np.std(daten["grundlinien"][name][f"test_{test}"], ddof=1))
