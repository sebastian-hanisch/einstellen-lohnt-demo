"""Erzeugt data/esl_referenz.json: beste bekannte Tourlänge je Instanz (Testmengen und Pool der Konfigurationsinstanzen).

Aufruf:  python tools/esl_make_referenz.py          (rechnet alle 330 Instanzen, etwa 3 Minuten)
         python tools/esl_make_referenz.py --check  (rechnet 12 Instanzen neu und vergleicht, relative Toleranz 1e-9)
Quelle je Feld: iterierte Lokalsuche aus esl_reference.py (3 Starts, je 300 Störungen), Zufalls-Seed 5 + Kennung der Instanz. Nicht als optimal bewiesen."""

import json
import sys
import time
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL))

import esl_instances as I  # noqa: E402
import esl_reference as R  # noqa: E402

ZIEL = WURZEL / "data" / "esl_referenz.json"


def alle_instanzen():
    return I.test_menge("U") + I.test_menge("M") + [x for f in I.FAMILIEN for x in I.pool(f)]


def rechne(inst):
    return R.beste_bekannte([list(z) for z in inst.d], 5 + inst.code)[0]


def main():
    insts = alle_instanzen()
    if "--check" in sys.argv:
        alt = json.loads(ZIEL.read_text(encoding="utf-8"))["laengen"]
        fehler = 0
        for inst in insts[::28]:
            neu = rechne(inst)
            if abs(neu - float(alt[inst.schluessel])) > 1e-9 * neu:
                print("ABWEICHUNG", inst.schluessel, neu, alt[inst.schluessel])
                fehler += 1
        print(f"geprüft: {len(insts[::28])} Instanzen, {fehler} Abweichungen")
        sys.exit(1 if fehler else 0)
    t = time.time()
    laengen = {}
    for k, inst in enumerate(insts):
        laengen[inst.schluessel] = repr(rechne(inst))
        if k % 50 == 49:
            print(k + 1, "von", len(insts), round(time.time() - t), "s", flush=True)
    out = {
        "quelle": "tools/esl_make_referenz.py: iterierte Lokalsuche (2-opt, steilster Abstieg, Double-Bridge), 3 Starts mit je 300 Störungen; nicht als optimal bewiesen",
        "stand": "2026-11-21",
        "instanzen": len(laengen),
        "laengen": laengen,
    }
    ZIEL.write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    print("geschrieben:", ZIEL, len(laengen), "Instanzen,", round(time.time() - t), "s")


if __name__ == "__main__":
    main()
