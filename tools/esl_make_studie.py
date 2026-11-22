"""Rechnet die Messreihe der Demo in Teilen und friert sie in data/esl_studie.json ein.

Aufruf (im Demo-Ordner, jeder Teil für sich, damit kein Lauf länger als einige Minuten dauert):
    python tools/esl_make_studie.py --teil landschaft        Wärmebilder (grob mit Gegenprobe, fein) für Test-U und Test-M
    python tools/esl_make_studie.py --teil grundlinien       Standard und Pilot-Wert, 100 Wiederholungen mit frischen Testläufen
    python tools/esl_make_studie.py --teil U5                eine Bedingung (U5, U20, U50, M5, M20, M50, M3, M6, M12); mit --von A --bis B nur ein Block
    python tools/esl_make_studie.py --zusammen               fasst alle Teile aus tools/roh/ zu data/esl_studie.json zusammen
    python tools/esl_make_studie.py --check                  rechnet eine Stichprobe neu und vergleicht mit der eingefrorenen Datei (Band 0,05 Punkte)

Quelle je Feld: dieses Skript mit esl_study.py und esl_configure.py; Zufall aus SplitMix64 (esl_rng.py), Seeds aus esl_basis.lauf_seed.
Die Rohteile (tools/roh/) liegen nicht im Repository; data/esl_studie.json ist der eingefrorene Stand."""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL))

import esl_configure as K  # noqa: E402
import esl_study as S  # noqa: E402

ROH = WURZEL / "tools" / "roh"
ZIEL = WURZEL / "data" / "esl_studie.json"
STAND = "2026-11-21"


def _json(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    raise TypeError(type(o))


def schreibe_roh(name, inhalt):
    ROH.mkdir(exist_ok=True)
    (ROH / f"{name}.json").write_text(json.dumps(inhalt, default=_json), encoding="utf-8")


def teil_landschaft():
    aus = {}
    for raster, variante, schluessel in (("grob", 0, "grob"), ("grob", 1, "grob_gegenprobe"), ("fein", 0, "fein")):
        aus[schluessel] = {}
        for test in ("U", "M"):
            t = time.time()
            aus[schluessel][test] = S.rechne_landschaft(raster, test, variante)
            print(schluessel, test, round(time.time() - t), "s", "kleinste Lücke", round(aus[schluessel][test]["kleinste_luecke"], 4), flush=True)
    schreibe_roh("landschaft", aus)


def teil_grundlinien():
    t = time.time()
    aus = S.rechne_grundlinien(range(S.GRUNDLINIEN_WIEDERHOLUNGEN))
    schreibe_roh("grundlinien", aus)
    print("grundlinien", round(time.time() - t), "s")


def teil_bedingung(name, von, bis):
    zahl = S.BEDINGUNGEN[name][4]
    von, bis = von or 0, zahl if bis is None else bis
    t = time.time()
    auswerter = K.Auswerter(S.referenz())
    aus = S.rechne_bedingung(name, range(von, bis), auswerter=auswerter)
    schreibe_roh(f"{name}_{von:03d}_{bis:03d}", aus)
    kleinste = min(float(np.min(z["inst_" + S.BEDINGUNGEN[name][5][-1]])) for zs in aus.values() for z in zs)
    print(name, von, bis, round(time.time() - t), "s,", auswerter.laeufe, "Läufe, kleinstes Instanzmittel", round(kleinste, 4), flush=True)


def zusammen():
    land = json.loads((ROH / "landschaft.json").read_text(encoding="utf-8"))
    kleinste = min(e["kleinste_luecke"] for r in land.values() for e in r.values())
    for r in land.values():
        for e in r.values():
            e.pop("kleinste_luecke")
            e["mittel"] = [round(v, 4) for v in e["mittel"]]
            e["fehler"] = [round(v, 4) for v in e["fehler"]]
    grund_roh = json.loads((ROH / "grundlinien.json").read_text(encoding="utf-8"))
    grund = {g: S.fasse_strategie(z, ("U", "M")) for g, z in grund_roh.items()}
    bedingungen = {}
    laeufe_gesamt = 0
    for name, (art, m, code, strategien, zahl, tests) in S.BEDINGUNGEN.items():
        zeilen = {s: [] for s in strategien}
        for datei in sorted(ROH.glob(f"{name}_*.json")):
            for s, zs in json.loads(datei.read_text(encoding="utf-8")).items():
                zeilen[s] += zs
        eintrag = {}
        for s in strategien:
            reps = sorted(z["rep"] for z in zeilen[s])
            assert reps == list(range(zahl)), (name, s, len(reps))
            eintrag[s] = S.fasse_strategie(zeilen[s], tests)
            laeufe_gesamt += sum(eintrag[s]["laeufe"]) + zahl * len(tests) * 30 * S.TEST_LAEUFE
        bedingungen[name] = eintrag
    laeufe_gesamt += S.GRUNDLINIEN_WIEDERHOLUNGEN * 2 * 2 * 30 * S.TEST_LAEUFE
    laeufe_gesamt += 2 * 30 * (2 * 30 * 40 + 144 * 10)
    out = {
        "meta": {
            "quelle": "tools/esl_make_studie.py (Teile landschaft, grundlinien, je Bedingung; dann --zusammen)",
            "stand": STAND,
            "auswertungen_je_lauf": 3000,
            "budget_laeufe": K.R_LAEUFE,
            "testlaeufe_je_instanz": S.TEST_LAEUFE,
            "laeufe_gesamt": laeufe_gesamt,
            "kleinste_luecke_landschaft": round(kleinste, 4),
            "zaehlweise": "voll: jeder vorgeschlagene Zug und die Starttour zählen je eine Auswertung",
        },
        "landschaft": land,
        "grundlinien": grund,
        "bedingungen": bedingungen,
    }
    ZIEL.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("geschrieben:", ZIEL, ZIEL.stat().st_size, "Bytes,", laeufe_gesamt, "Läufe")


def check():
    """Stichprobe: je Bedingung die Wiederholung 0 der Zufallssuche (bei M3 auch das grobe Gitter), dazu zwei Zellen der Landschaft."""
    daten = json.loads(ZIEL.read_text(encoding="utf-8"))
    fehler = geprueft = 0
    auswerter = K.Auswerter(S.referenz())
    for name in ("U5", "M20", "M3"):
        strategien = ("zufall", "grob") if name == "M3" else ("zufall",)
        neu = S.rechne_bedingung(name, [0], strategien, auswerter)
        for s in strategien:
            alt = daten["bedingungen"][name][s]
            z = neu[s][0]
            test = S.BEDINGUNGEN[name][5][-1]
            for was, a, b in (("t0f", alt["t0f"][0], z["t0f"]), ("auswahl", alt["auswahl"][0], z["auswahl"]), ("test", alt[f"test_{test}"][0], z[f"test_{test}"])):
                geprueft += 1
                if abs(a - b) > 0.05 + 1e-4 * abs(b):
                    fehler += 1
                    print("ABWEICHUNG", name, s, was, a, b)
    zellen = [K.STANDARD, K.PILOT]
    neu = S.rechne_landschaft("grob", "M", 0, auswerter=auswerter, nur=[list(K.GROB_ZELLEN).index(q) for q in zellen])
    for k, z in enumerate(zellen):
        geprueft += 1
        if abs(neu["mittel"][k] - S.zelle_wert("M", z, daten)) > 0.05:
            fehler += 1
            print("ABWEICHUNG Landschaft", z)
    print(f"GESAMT: {geprueft} Prüfungen, {fehler} Fehler")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--teil")
    ap.add_argument("--von", type=int)
    ap.add_argument("--bis", type=int)
    ap.add_argument("--zusammen", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        check()
    elif a.zusammen:
        zusammen()
    elif a.teil == "landschaft":
        teil_landschaft()
    elif a.teil == "grundlinien":
        teil_grundlinien()
    elif a.teil in S.BEDINGUNGEN:
        teil_bedingung(a.teil, a.von, a.bis)
    else:
        ap.error("--teil landschaft | grundlinien | " + " | ".join(S.BEDINGUNGEN))
