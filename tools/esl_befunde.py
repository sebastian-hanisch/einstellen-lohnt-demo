"""Erzeugt den Tabellenblock „Messwerte“ der README aus data/esl_studie.json (dieselben Funktionen wie die App).

Aufruf:  python tools/esl_befunde.py            gibt den Block aus
         python tools/esl_befunde.py --write    schreibt ihn zwischen die Marken der README
         python tools/esl_befunde.py --check    vergleicht README und Daten (Fehlercode 1 bei Abweichung)
tests/test_claims.py prüft dasselbe: jede Zahl des Blocks stammt aus der eingefrorenen Messreihe."""

import sys
from pathlib import Path

import numpy as np

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL))

import esl_configure as K  # noqa: E402
import esl_evaluation as E  # noqa: E402
import esl_study as S  # noqa: E402

ANFANG, ENDE = "<!-- MESSWERTE:ANFANG (erzeugt von tools/esl_befunde.py, nicht von Hand ändern) -->", "<!-- MESSWERTE:ENDE -->"
z, zv = E.z, E.zv
TEXT = dict(K.STRATEGIE_TEXT, standard="Standard (0,3; 3)", pilot="Pilot-Wert (1; 2)")


def _tab(kopf, zeilen):
    return ["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)] + ["| " + " | ".join(q) + " |" for q in zeilen] + [""]


def _urteil(p):
    return "A schlägt B" if p["schlaegt"] else ("B schlägt A" if p["umgekehrt"] else "kein Unterschied festgestellt")


def haelften(bed: str, a: str, b: str, test: str, daten=None) -> list:
    """Gegenprobe: dieselbe Differenz getrennt für die erste und die zweite Hälfte der Wiederholungen (eigene Zufalls-Seeds je Wiederholung)."""
    da, db = S.strategie_daten(bed, a, daten), S.strategie_daten(bed, b, daten)
    d = np.asarray(da[f"test_{test}"]) - np.asarray(db[f"test_{test}"])
    h = len(d) // 2
    return [K.vergleich(d[:h]), K.vergleich(d[h:])]


def block(daten=None) -> str:
    aus = []
    # 1 Landschaft
    aus.append("**Tabelle 1: Landschaft der Einstellungen** (mittlere Testlücke in %, grobes Raster: 30 Zellen × 30 Testinstanzen × 40 Läufe; feines Raster: 144 Felder × 30 × 10 Läufe; "
               "Gegenprobe: grobes Raster mit anderen Zufalls-Seeds).")
    aus.append("")
    zeilen = []
    for test in ("M", "U"):
        for gegen in (False, True):
            land = S.landschaft("grob", test, daten, gegen)
            zeilen.append([f"Test-{test}" + (", Gegenprobe" if gegen else ""), f"{E.einstellung_text(*land['beste_zelle'])}: {z(land['beste_luecke'])}",
                           z(S.zelle_wert(test, K.PILOT, daten, gegen)), z(S.zelle_wert(test, K.STANDARD, daten, gegen)), z(land["median"]),
                           f"{E.einstellung_text(*land['schlechteste_zelle'])}: {z(land['schlechteste'])}", f"{land['innerhalb_03']} von 30", f"{land['innerhalb_10']} von 30"])
    aus += _tab(["Testmenge", "beste Zelle", "Pilot-Wert (1; 2)", "Standard (0,3; 3)", "Median", "schlechteste Zelle", "innerhalb 0,3 Punkte", "innerhalb 1,0 Punkt"], zeilen)
    zeilen = []
    for test in ("M", "U"):
        land = S.landschaft("fein", test, daten)
        zeilen.append([f"Test-{test}", f"{E.einstellung_text(*land['beste_zelle'])}: {z(land['beste_luecke'])}", z(land["median"]), z(land["schlechteste"], 1),
                       f"{land['innerhalb_03']} von 144", f"{land['innerhalb_10']} von 144", z(S.aufloesung(test, "standard", daten)), z(S.aufloesung(test, "pilot", daten))])
    aus.append("**Tabelle 2: feines Raster und Auflösung** (bestes Feld auf den Testinstanzen selbst gewählt, also optimistisch; Auflösung = Standardabweichung eines Mittels aus 300 Läufen "
               "über 100 Wiederholungen mit neuen Zufalls-Seeds).")
    aus.append("")
    aus += _tab(["Testmenge", "bestes Feld", "Median", "schlechtestes Feld", "innerhalb 0,3 Punkte", "innerhalb 1,0 Punkt", "Auflösung Standard", "Auflösung Pilot-Wert"], zeilen)
    # 3 Strategien je Bedingung
    aus.append("**Tabelle 3: Strategien bei gleichem Budget** (Testlücke in %, Mittel ± Standardabweichung über die Wiederholungen; einheitlich konfiguriert auf Test-U, gemischt auf Test-M; "
               "frische Testläufe für jede Strategie; „Test minus Auswahl“ = Siegerfluch).")
    aus.append("")
    zeilen = []
    for bed in S.BEDINGUNGEN:
        test = S.eigene_testmenge(bed)
        for name in S.BEDINGUNGEN[bed][3] + ("standard", "pilot"):
            k = S.kennzahlen(bed, name, test, daten)
            fest = name in S.GRUNDLINIEN
            zeilen.append([S.bedingung_text(bed), TEXT[name], str(k["zahl"]), "–" if fest else str(k["kandidaten"]),
                           "–" if fest else f"{z(k['laeufe_mittel'], 0)} ({k['laeufe_min']} bis {k['laeufe_max']})", f"{z(k['mittel'])} ± {z(k['sd'])}", z(k["p90"]),
                           "–" if fest else z(k["auswahl"]), "–" if fest else zv(k["fluch"])])
    aus += _tab(["Konfigurationsinstanzen", "Strategie", "Wiederholungen", "Kandidaten", "verbrauchte Läufe: Mittel (kleinster bis größter)", "Testlücke", "90. Perzentil", "Auswahllücke", "Test minus Auswahl"], zeilen)
    # 4 Paare
    aus.append("**Tabelle 4: gepaarte Vergleiche nach der Regel** (A minus B in Prozentpunkten der Testlücke; 95-%-Bootstrap-Intervalle über die Wiederholungen und über die Testinstanzen; "
               "„schlägt“: Differenz höchstens −0,10 und beide Intervalle unter 0; ohne Korrektur für Mehrfachtests).")
    aus.append("")
    zeilen = []
    for bed in S.BEDINGUNGEN:
        test = S.eigene_testmenge(bed)
        namen = [n for n in S.BEDINGUNGEN[bed][3] if not n.startswith("zufall_r")]
        for a, b in [(a, b) for i, a in enumerate(namen) for b in namen[i + 1:]] + [(a, "standard") for a in namen] + [(a, "pilot") for a in namen]:
            p = S.paar(bed, a, b, test, daten)
            zeilen.append([S.bedingung_text(bed), TEXT[a], TEXT[b], zv(p["mittel"]), f"[{zv(p['lo'])}; {zv(p['hi'])}]", f"[{zv(p['lo_inst'])}; {zv(p['hi_inst'])}]",
                           f"{p['besser_in']} von {p['zahl']}", _urteil(p)])
    aus += _tab(["Konfigurationsinstanzen", "A", "B", "A minus B", "95 % über Wiederholungen", "95 % über Testinstanzen", "A besser in", "Urteil"], zeilen)
    # 5 Zählungen
    aus.append("**Tabelle 5: Zählung über die sechs Bedingungen** (m = 5, 20, 50; einheitlich und gemischt; je 50 Wiederholungen; eigene Testmenge).")
    aus.append("")
    zeilen = []
    for a, b in (("gitter", "standard"), ("zufall", "standard"), ("racing", "standard"), ("racing", "zufall"), ("racing", "gitter"), ("zufall", "gitter"),
                 ("gitter", "pilot"), ("zufall", "pilot"), ("racing", "pilot")):
        q = S.zaehle_schlaegt(a, b, daten=daten)
        zeilen.append([TEXT[a], TEXT[b], f"{q['schlaegt']} von {q['zahl']}", f"{q['umgekehrt']} von {q['zahl']}"])
    aus += _tab(["A", "B", "A schlägt B in", "B schlägt A in"], zeilen)
    # 6 grobes Gitter: Hälften
    aus.append("**Tabelle 6: grobes Gitter gegen Zufallssuche und Racing, Gegenprobe in Hälften** (Test-M; Differenz grobes Gitter minus Gegner; Intervall über die Wiederholungen; "
               "die beiden Hälften haben keine Wiederholung gemeinsam).")
    aus.append("")
    zeilen = []
    for bed in S.GROBES_GITTER:
        for gegner in ("zufall", "racing", "zufall_box"):
            p = S.paar(bed, "grob", gegner, "M", daten)
            h1, h2 = haelften(bed, "grob", gegner, "M", daten)
            zeilen.append([f"m = {S.BEDINGUNGEN[bed][1]}", TEXT[gegner], f"{zv(p['mittel'])} [{zv(p['lo'])}; {zv(p['hi'])}], besser in {p['besser_in']} von {p['zahl']}",
                           f"{zv(h1['mittel'])} [{zv(h1['lo'])}; {zv(h1['hi'])}]", f"{zv(h2['mittel'])} [{zv(h2['lo'])}; {zv(h2['hi'])}]", _urteil(p).replace("A", "grobes Gitter").replace("B", TEXT[gegner])])
    aus += _tab(["m", "Gegner", "alle 100 Wiederholungen", "Wiederholungen 1 bis 50", "Wiederholungen 51 bis 100", "Urteil nach der Regel (alle 100)"], zeilen)
    # 7 Auswahlrauschen
    aus.append("**Tabelle 7: Auswahlrauschen** (Zufallssuche, 5 gemischte Konfigurationsinstanzen, je 1 000 Läufe, 50 Wiederholungen, Test-M; Differenz gegen die Fassung mit einem Lauf). "
               "Das Urteil der letzten Spalte wiederholt sich nicht: in zwei unabhängigen Wiederholungen mit neuen Zufalls-Seeds war die Regel in der einen für keine der beiden Fassungen, in der anderen nur für 25 Läufe erfüllt.")
    aus.append("")
    paare = E.rauschen_paare(daten)
    zeilen = []
    for q in E.rauschen_zeilen(daten):
        p = paare.get(q["r"])
        zeilen.append([str(q["kandidaten"]), str(q["r"]), z(q["auswahl"]), f"{z(q['mittel'])} ± {z(q['sd'])}", zv(q["fluch"]),
                       "–" if p is None else f"{zv(p['mittel'])} [{zv(p['lo'])}; {zv(p['hi'])}]", "–" if p is None else _urteil(p).replace("A", "mehr Läufe").replace("B", "ein Lauf")])
    aus += _tab(["Kandidaten", "Läufe je Kandidat und Instanz", "Auswahllücke", "Testlücke", "Test minus Auswahl", "Differenz der Testlücke", "Urteil"], zeilen)
    # 8 Vielfalt
    iz = E.instanzzahl(daten)
    aus.append("**Tabelle 8: Vielfalt der Konfigurationsinstanzen** (Testlücke gemischt konfiguriert minus einheitlich konfiguriert, gleiche Testmenge, 50 Wiederholungen; Intervall über die Wiederholungen).")
    aus.append("")
    zeilen = [[TEXT[v["strategie"]], str(v["m"]), f"Test-{v['test']}", zv(v["mittel"]), f"[{zv(v['lo'])}; {zv(v['hi'])}]", "ja" if v["lo"] <= 0 <= v["hi"] else "nein"] for v in iz["vielfalt"]]
    aus += _tab(["Strategie", "m", "Testmenge", "gemischt minus einheitlich", "95 % über Wiederholungen", "Intervall enthält 0"], zeilen)
    return "\n".join(aus).rstrip() + "\n"


def _drei(werte):
    return " / ".join(str(v) for v in werte)


def kern(daten=None) -> list:
    """Die Zeilen der Tabelle „Befunde“: (Frage, Befund, Test in tests/test_claims.py). Jede Zahl kommt aus den Funktionen der App."""
    u = E.uebersicht(daten)
    drei = ("gitter", "zufall", "racing")
    gm, gu = S.landschaft("grob", "M", daten), S.landschaft("grob", "U", daten)
    std_m, std_u = S.kennzahlen("M5", "standard", "M", daten), S.kennzahlen("U5", "standard", "U", daten)
    pil_m, pil_u = S.kennzahlen("M5", "pilot", "M", daten), S.kennzahlen("U5", "pilot", "U", daten)
    gegen_pilot = {s: S.zaehle_schlaegt(s, "pilot", daten=daten) for s in drei}
    zeilen = []
    zeilen.append(("Lohnt Einstellen gegenüber der geratenen Standardeinstellung?",
                   f"Gitter / Zufallssuche / Racing schlagen den Standard in {_drei(u['gegen_standard'][s]['schlaegt'] for s in drei)} von 6 Bedingungen, der Standard sie in "
                   f"{_drei(u['gegen_standard'][s]['umgekehrt'] for s in drei)}. Standard im Mittel über 50 Wiederholungen: {z(std_m['mittel'])} % (Test-M), {z(std_u['mittel'])} % (Test-U). "
                   "Zwei unabhängige Wiederholungen der ganzen Messung mit neuen Zufalls-Seeds ergaben 4 / 6 / 5 und 5 / 5 / 4 von 6; der Standard schlug nie. Die Reihenfolge der drei Zahlen ist nicht stabil, "
                   "jede der drei Strategien schlägt den Standard in mindestens 4 von 6 Bedingungen.",
                   "`test_strategien_gegen_standard`"))
    abst_m = S.zelle_wert("M", K.STANDARD, daten) - gm["beste_luecke"]
    abst_u = S.zelle_wert("U", K.STANDARD, daten) - gu["beste_luecke"]
    abst_m2 = S.zelle_wert("M", K.STANDARD, daten, True) - S.landschaft("grob", "M", daten, True)["beste_luecke"]
    abst_u2 = S.zelle_wert("U", K.STANDARD, daten, True) - S.landschaft("grob", "U", daten, True)["beste_luecke"]
    zeilen.append(("Wie weit liegt die gute Zone vom Standard entfernt?",
                   f"Grobes Raster, Test-M: beste Zelle {E.einstellung_text(*gm['beste_zelle'])} {z(gm['beste_luecke'])} %, Standard {z(S.zelle_wert('M', K.STANDARD, daten))} %, "
                   f"Abstand {z(abst_m)} Punkte (Gegenprobe: {z(abst_m2)}); Test-U: {E.einstellung_text(*gu['beste_zelle'])} {z(gu['beste_luecke'])} % gegen {z(S.zelle_wert('U', K.STANDARD, daten))} %, "
                   f"Abstand {z(abst_u)} (Gegenprobe: {z(abst_u2)}).",
                   "`test_landschaft`"))
    zeilen.append(("Schlägt eine Suche mit 1 000 Läufen einen festen guten Wert?",
                   f"Gitter / Zufallssuche / Racing schlagen den Pilot-Wert (1; 2) in {_drei(gegen_pilot[s]['schlaegt'] for s in drei)} von 6 Bedingungen; er schlägt sie in "
                   f"{_drei(gegen_pilot[s]['umgekehrt'] for s in drei)} (zusammen {sum(gegen_pilot[s]['umgekehrt'] for s in drei)} von 18). Pilot-Wert: {z(pil_m['mittel'])} % (Test-M), {z(pil_u['mittel'])} % (Test-U). "
                   "Der Wert stammt aus einem Vorversuch der Planung mit anderen Instanzen und dem 1,8-fachen Budget: Vorwissen, kein Wettbewerber bei gleichem Budget.",
                   "`test_strategien_gegen_pilot`"))
    rz, rg, zg = u["racing_zufall"], u["racing_gitter"], u["zufall_gitter"]
    zeilen.append(("Schlägt Racing die Zufallssuche?",
                   f"In {rz['schlaegt']} von 6 Bedingungen (umgekehrt {rz['umgekehrt']}); das liegt an der Nachweisgrenze, in zwei unabhängigen Wiederholungen der Messung mit neuen Zufalls-Seeds waren es 0 von 6. "
                   f"Racing verbraucht im Mittel {z(u['racing_anteil'][0], 0)} bis {z(u['racing_anteil'][1], 0)} % der 1 000 Läufe, "
                   f"kleinster Verbrauch einer Wiederholung {u['racing_kleinster']} Läufe (in den zwei Wiederholungen 519 und 458; als Einzelwert nicht scharf zu lesen). "
                   f"In den drei Bedingungen m = 3, 6, 12 (100 Wiederholungen, dort verbraucht Racing bei m = 3 nur 498 Läufe): "
                   f"Racing schlägt die Zufallssuche in {u['racing_zufall_grob']['schlaegt']} von 3, die Zufallssuche Racing in {u['racing_zufall_grob']['umgekehrt']} von 3 "
                   "(die Stelle wechselt zwischen den Messungen: m = 12 in der Hauptmessung, m = 3 in einer Wiederholung, keine in der anderen). "
                   "Bei m = 3 hat Racing nur 3 Konfigurationsinstanzen, prüft erstmals nach der dritten und kann nichts ausscheiden.",
                   "`test_racing_gegen_zufall`"))
    zeilen.append(("Und das Gitter g × g?",
                   f"Racing schlägt das Gitter in {rg['schlaegt']} von 6, die Zufallssuche schlägt es in {zg['schlaegt']} von 6 Bedingungen; das Gitter schlägt Racing in {rg['umgekehrt']} und die Zufallssuche in {zg['umgekehrt']}. "
                   "Bei m = 50 hat es nur 16 Zellen. Das „in 0“ für die Gegenrichtung wiederholt sich nur zum Teil: in zwei unabhängigen Wiederholungen schlägt das Gitter Racing und die Zufallssuche in 0 bis 1 von 6 Bedingungen.",
                   "`test_gitter_bei_vielen_instanzen`"))
    teile = []
    for bed in S.GROBES_GITTER:
        p = u["grob"][bed]["zufall"]
        teile.append(f"m = {S.BEDINGUNGEN[bed][1]}: {zv(p['mittel'])} [{zv(p['lo'])}; {zv(p['hi'])}], besser in {p['besser_in']} von {p['zahl']}, {_urteil(p).replace('A', 'Gitter').replace('B', 'Zufall')}")
    zeilen.append(("Grobes Gitter mit mehreren Läufen gegen Zufallssuche (gleiches Budget, Test-M, 100 Wiederholungen)?", "; ".join(teile) + ".", "`test_grobes_gitter_gegen_zufall`"))
    teile = []
    for bed in S.GROBES_GITTER:
        p = u["grob"][bed]["racing"]
        teile.append(f"m = {S.BEDINGUNGEN[bed][1]}: {zv(p['mittel'])} [{zv(p['lo'])}; {zv(p['hi'])}], {_urteil(p).replace('A', 'Gitter').replace('B', 'Racing')}")
    zeilen.append(("Grobes Gitter gegen Racing (im Plan nicht gemessen)?",
                   "; ".join(teile) + ". Bei m = 3 nutzt Racing nur die Hälfte des Budgets und kann nichts ausscheiden.", "`test_grobes_gitter_gegen_racing`"))
    teile = []
    for bed in S.GROBES_GITTER:
        p = u["box"][bed]
        teile.append(f"m = {S.BEDINGUNGEN[bed][1]}: {zv(p['mittel'])} [{zv(p['lo'])}; {zv(p['hi'])}]")
    zahl_box = sum(1 for bed in S.GROBES_GITTER if u["box"][bed]["schlaegt"])
    zeilen.append(("Erklärt die Box des groben Gitters seinen Vorsprung?",
                   "Zufallssuche in der Box minus Zufallssuche im ganzen Suchraum: " + "; ".join(teile) + f". Die Box-Fassung schlägt die im ganzen Raum in {zahl_box} von 3 Bedingungen.",
                   "`test_box_allein`"))
    fluch5 = [S.kennzahlen(b, s, S.eigene_testmenge(b), daten)["fluch"] for b in ("U5", "M5") for s in drei]
    fluch50 = [S.kennzahlen(b, s, S.eigene_testmenge(b), daten)["fluch"] for b in ("U50", "M50") for s in drei]
    fluch_grob = [S.kennzahlen(b, "grob", "M", daten)["fluch"] for b in S.GROBES_GITTER]
    fluch_zufall = [S.kennzahlen(b, "zufall", "M", daten)["fluch"] for b in S.GROBES_GITTER]
    zeilen.append(("Wie viel Rauschen steckt in der Auswahl (Siegerfluch = Testlücke minus Auswahllücke)?",
                   f"Ein Lauf je Kandidat und Instanz (Gitter, Zufallssuche, Racing): {zv(min(fluch5))} bis {zv(max(fluch5))} Punkte bei m = 5, {zv(min(fluch50))} bis {zv(max(fluch50))} bei m = 50. "
                   f"Grobes Gitter bei m = 3 / 6 / 12: {' / '.join(zv(f) for f in fluch_grob)}; Zufallssuche dort: {' / '.join(zv(f) for f in fluch_zufall)}.",
                   "`test_siegerfluch`"))
    r = E.rauschen_zeilen(daten)
    rp = E.rauschen_paare(daten)
    zeilen.append(("Helfen mehr Läufe je Kandidat (m = 5, gemischt)?",
                   f"Zufallssuche mit 200 × 1 / 40 × 5 / 8 × 25 (Kandidaten × Läufe je Instanz): Siegerfluch {' / '.join(zv(q['fluch']) for q in r)}, Testlücke {' / '.join(z(q['mittel']) for q in r)} %. "
                   f"Gegen einen Lauf je Kandidat: 5 Läufe {zv(rp[5]['mittel'])} [{zv(rp[5]['lo'])}; {zv(rp[5]['hi'])}] ({_urteil(rp[5]).replace('A', '5 Läufe').replace('B', '1 Lauf')}), "
                   f"25 Läufe {zv(rp[25]['mittel'])} [{zv(rp[25]['lo'])}; {zv(rp[25]['hi'])}] ({_urteil(rp[25]).replace('A', '25 Läufe').replace('B', '1 Lauf')}). "
                   "Beide Fassungen liegen in der Hauptmessung und in zwei unabhängigen Wiederholungen mit neuen Zufalls-Seeds im Mittel 0,1 bis 0,26 Punkte unter der Fassung mit einem Lauf; "
                   "ob 5 oder 25 Läufe je Kandidat besser sind, ist nicht entschieden (die Regel war in der Hauptmessung nur für 5, in einer Wiederholung nur für 25 erfüllt).",
                   "`test_mehr_laeufe_je_kandidat`"))
    iz = E.instanzzahl(daten)
    teile = []
    for s in drei:
        d = [iz["reihen"][(art, s)][-1][1] - iz["reihen"][(art, s)][0][1] for art in ("U", "M")]
        teile.append(f"{TEXT[s]} {zv(d[0])} (einheitlich) und {zv(d[1])} (gemischt)")
    zeilen.append(("Mehr Konfigurationsinstanzen (m = 5 → 50)?", "Änderung der mittleren Testlücke: " + "; ".join(teile) + " Punkte. "
                   "Die Zahlen sind Mittel von 50 Wiederholungen ohne Intervall; das Vorzeichenmuster wiederholt sich in zwei unabhängigen Wiederholungen, die Einzelwerte schwanken um bis zu 0,2 Punkte "
                   "(als Band: Gitter etwa −0,2 bis +0,2, Zufallssuche etwa −0,25 bis −0,45, Racing etwa −0,3 bis −0,65).", "`test_zahl_der_konfigurationsinstanzen`"))
    v = iz["vielfalt"]
    mit_null = sum(1 for q in v if q["lo"] <= 0 <= q["hi"])
    zeilen.append(("Vielfalt der Konfigurationsinstanzen (gemischt gegen einheitlich, gleiche Testmenge)?",
                   f"{mit_null} von {len(v)} Intervallen enthalten 0; Differenzen zwischen {zv(min(q['mittel'] for q in v))} und {zv(max(q['mittel'] for q in v))} Punkten. "
                   "In zwei unabhängigen Wiederholungen mit neuen Zufalls-Seeds waren es 18 und 14 von 18 (Differenzen bis etwa ±0,3 Punkte); die Zahlen 18 von 18 und ±0,18 sind keine scharfen Werte.",
                   "`test_vielfalt`"))
    fm = S.landschaft("fein", "M", daten)
    zeilen.append(("Wie breit ist die gute Zone?",
                   f"Test-M: {gm['innerhalb_03']} von 30 Zellen innerhalb 0,3 Punkte der besten, {gm['innerhalb_10']} innerhalb 1,0 Punkt; feines Raster: {fm['innerhalb_03']} und {fm['innerhalb_10']} von 144. "
                   "Zählungen an festen Schwellen sind bei Zellenmitteln mit einem Standardfehler von 0,09 bis 0,12 Punkten rauschempfindlich: unabhängige Läufe ergaben für Test-M 13 statt 11 und für Test-U 8 statt 4 von 30 Zellen innerhalb 1,0 Punkt; "
                   "die Lage der besten Zelle und das Band sind stabil. "
                   f"Schlechteste Zelle {E.einstellung_text(*gm['schlechteste_zelle'])}: {z(gm['schlechteste'], 1)} %.",
                   "`test_landschaft`"))
    zeilen.append(("Wie genau ist ein Zellenmittel?",
                   f"Mittel aus 300 Läufen (30 Testinstanzen × 10): Standardabweichung über 100 Wiederholungen {z(S.aufloesung('M', 'standard', daten))} (Standard, Test-M), {z(S.aufloesung('M', 'pilot', daten))} (Pilot-Wert, Test-M), "
                   f"{z(S.aufloesung('U', 'standard', daten))} und {z(S.aufloesung('U', 'pilot', daten))} (Test-U).",
                   "`test_aufloesung`"))
    return zeilen


def kern_block(daten=None) -> str:
    return "\n".join(_tab(["Frage", "Befund", "Test"], [list(q) for q in kern(daten)])).rstrip() + "\n"


KERN_ANFANG, KERN_ENDE = "<!-- BEFUNDE:ANFANG (erzeugt von tools/esl_befunde.py, nicht von Hand ändern) -->", "<!-- BEFUNDE:ENDE -->"


def in_readme(text: str, neu: str, anfang: str = ANFANG, ende: str = ENDE) -> str:
    a, b = text.index(anfang), text.index(ende)
    return text[: a + len(anfang)] + "\n\n" + neu + "\n" + text[b:]


def readme_soll(text: str, daten=None) -> str:
    return in_readme(in_readme(text, block(daten)), kern_block(daten), KERN_ANFANG, KERN_ENDE)


if __name__ == "__main__":
    readme = WURZEL / "README.md"
    text = readme.read_text(encoding="utf-8")
    if "--write" in sys.argv:
        readme.write_text(readme_soll(text), encoding="utf-8", newline="\n")
        print("README-Blöcke geschrieben")
    elif "--check" in sys.argv:
        gleich = readme_soll(text) == text
        print("ok: README-Blöcke stimmen mit den Daten" if gleich else "ABWEICHUNG: README-Blöcke passen nicht zu data/esl_studie.json")
        sys.exit(0 if gleich else 1)
    else:
        print(kern_block())
        print(block())
