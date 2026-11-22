"""Kennzahlen und Verdikte. Jedes Verdikt ist eine reine Funktion (Art, Text): die App ruft `getattr(st, Art)(Text)`, die Tests prüfen jede Zahl an handgesetzten Werten.

Sprachregel: „schlägt“ steht nur, wenn die Regel aus `esl_configure.vergleich` erfüllt ist (mittlere gepaarte Differenz höchstens −0,10 Punkte,
95-%-Intervall über die Wiederholungen und über die Testinstanzen ganz unter 0); sonst „kein Unterschied festgestellt“ (nicht „gleichwertig“)."""

from dataclasses import dataclass
from fractions import Fraction

import numpy as np

import esl_annealing as sa
import esl_basis as basis
import esl_configure as K
import esl_constants as C
import esl_instances as I
import esl_racing as racing
import esl_spielmodell as spiel
import esl_study as S

VORAUSSETZUNG = ("Gilt für ein Annealing mit zwei Parametern an erfundenen Rundtouren mit 20 bis 40 Orten, 3 000 Auswertungen je Lauf, "
                 "Zählweise voll (jeder vorgeschlagene Zug zählt eine Auswertung), eigene Umsetzungen.")
REGEL_TEXT = ("Regel „A schlägt B“: mittlere gepaarte Differenz der Testlücke höchstens −0,10 Prozentpunkte, und die 95-%-Bootstrap-Intervalle "
              "über die Wiederholungen und über die Testinstanzen liegen beide ganz unter 0. Sonst: kein Unterschied festgestellt (das heißt nicht gleichwertig).")


def z(x: float, stellen: int = 2) -> str:
    """Zahl mit Dezimalkomma; negative Werte mit echtem Minuszeichen."""
    return f"{x:.{stellen}f}".replace(".", ",").replace("-", "−")


def zv(x: float, stellen: int = 2) -> str:
    """Wie `z`, aber immer mit Vorzeichen."""
    return ("+" if x >= 0 else "−") + f"{abs(x):.{stellen}f}".replace(".", ",")


def einstellung_text(t0f: float, c: float) -> str:
    return f"({f'{t0f:.3g}'.replace('.', ',')}; {f'{c:.3g}'.replace('.', ',')})"


@dataclass(frozen=True)
class Settings:
    test: str = C.DEFAULTS["test"]
    raster: str = C.DEFAULTS["raster"]
    t0f: float = C.DEFAULTS["t0f"]
    c: float = C.DEFAULTS["c"]
    instanz: int = C.DEFAULTS["instanz"]
    seed: int = C.DEFAULTS["seed"]
    bedingung: str = C.DEFAULTS["bedingung"]
    teilung: str = C.DEFAULTS["teilung"]
    racing: int = C.DEFAULTS["racing"]

    @property
    def teilung_paar(self) -> tuple:
        k, r = self.teilung.split(" × ")
        return int(k), int(r)


# --- Live-Rechnungen -----------------------------------------------------------------------------------------------------------------------

def live_lauf(s: Settings) -> dict:
    """Ein Annealing-Lauf mit der gewählten Einstellung auf der gewählten Testinstanz (3 000 Auswertungen, Einzelfassung mit Zähler)."""
    inst = I.test_menge(s.test)[s.instanz - 1]
    ref = S.referenz()[inst.schluessel]
    lauf = sa.sa_lauf(inst.d, inst.skala, s.t0f, s.c, basis.lauf_seed(inst.code, 9999, s.seed), spur=True)
    return {"inst": inst, "referenz": ref, "lauf": lauf, "luecke": (lauf["beste"] - ref) / ref * 100.0,
            "start_luecke": (lauf["spur"][0][0] - ref) / ref * 100.0, "auswertungen": lauf["zaehler"].gesamt}


LIVE_STRATEGIEN = ("zufall", "gitter", "grob")


def live_wiederholung(bed: str, name: str, seed: int) -> dict:
    """Eine neue Wiederholung einer Strategie (nicht Teil der eingefrorenen Messreihe): einstellen und auf der eigenen Testmenge frisch testen."""
    art, m, code = S.BEDINGUNGEN[bed][:3]
    rep = 1000 + seed % 1000
    auswerter = K.Auswerter(S.referenz())
    zeile = K.treibe([K.wiederholung(name, art, m, rep, code, (art,), S.TEST_LAEUFE)], auswerter)[0]
    return {"t0f": zeile["t0f"], "c": zeile["c"], "laeufe": zeile["laeufe"], "kandidaten": zeile["kandidaten"], "auswahl": zeile["auswahl"],
            "test": zeile[f"test_{art}"], "testmenge": art, "gerechnet": auswerter.laeufe}


# --- Zusammenfassungen aus der eingefrorenen Messreihe -------------------------------------------------------------------------------------

def uebersicht(daten: dict | None = None) -> dict:
    """Die Zählungen der Kernfragen über die sechs Bedingungen mit Gitter, Zufallssuche und Racing."""
    gegen_standard = {s: S.zaehle_schlaegt(s, "standard", daten=daten) for s in ("gitter", "zufall", "racing")}
    racing_zufall = S.zaehle_schlaegt("racing", "zufall", daten=daten)
    racing_gitter = S.zaehle_schlaegt("racing", "gitter", daten=daten)
    zufall_gitter = S.zaehle_schlaegt("zufall", "gitter", daten=daten)
    verbrauch = [S.kennzahlen(b, "racing", S.eigene_testmenge(b), daten) for b in S.GLEICHES_BUDGET_WIE_V4]
    grob = {b: {gegner: S.paar(b, "grob", gegner, "M", daten) for gegner in ("zufall", "zufall_box", "racing", "standard")} for b in S.GROBES_GITTER}
    box = {b: S.paar(b, "zufall_box", "zufall", "M", daten) for b in S.GROBES_GITTER}
    return {
        "gegen_standard": gegen_standard, "racing_zufall": racing_zufall, "racing_gitter": racing_gitter, "zufall_gitter": zufall_gitter,
        "racing_anteil": (min(v["laeufe_mittel"] for v in verbrauch) / K.R_LAEUFE * 100, max(v["laeufe_mittel"] for v in verbrauch) / K.R_LAEUFE * 100),
        "racing_kleinster": min(v["laeufe_min"] for v in verbrauch), "grob": grob, "box": box,
        "racing_zufall_grob": S.zaehle_schlaegt("racing", "zufall", S.GROBES_GITTER, daten),
    }


def strategie_zeilen(bed: str, test: str, daten: dict | None = None) -> list:
    """Tabellenzeilen des Experiments 3: je Strategie der Bedingung die Kennzahlen, dazu Standard und Pilot-Wert."""
    zeilen = []
    for name in S.BEDINGUNGEN[bed][3] + ("standard", "pilot"):
        if name.startswith("zufall_r"):
            continue
        k = S.kennzahlen(bed, name, test, daten)
        k.update(name=name, text={"standard": "Standard (0,3; 3)", "pilot": "Pilot-Wert (1; 2)"}.get(name) or K.STRATEGIE_TEXT[name])
        zeilen.append(k)
    return zeilen


def rauschen_zeilen(daten: dict | None = None) -> list:
    """Expander „Auswahlrauschen“: Zufallssuche bei m = 5 (gemischt) mit 1, 5 und 25 Läufen je Kandidat und Instanz."""
    zeilen = []
    for name, laeufe in (("zufall", 1), ("zufall_r5", 5), ("zufall_r25", 25)):
        k = S.kennzahlen("M5", name, "M", daten)
        k.update(name=name, r=laeufe, text=f"{k['kandidaten']} Kandidaten × {laeufe} {'Lauf' if laeufe == 1 else 'Läufe'}")
        zeilen.append(k)
    return zeilen


def rauschen_paare(daten: dict | None = None) -> dict:
    """Vergleich der Zufallssuche mit 5 bzw. 25 Läufen je Kandidat gegen einen Lauf je Kandidat (m = 5, gemischt, Test-M)."""
    return {5: S.paar("M5", "zufall_r5", "zufall", "M", daten), 25: S.paar("M5", "zufall_r25", "zufall", "M", daten)}


def instanzzahl(daten: dict | None = None) -> dict:
    """Experiment 4: Testlücke gegen m je Strategie und Art; dazu die 18 Differenzen gemischt minus einheitlich (gleiche Testmenge)."""
    reihen = {}
    for art in ("U", "M"):
        for name in ("gitter", "zufall", "racing"):
            reihen[(art, name)] = [(m, S.kennzahlen(f"{art}{m}", name, art, daten)["mittel"]) for m in (5, 20, 50)]
    vielfalt = []
    for name in ("gitter", "zufall", "racing"):
        for m in (5, 20, 50):
            for test in ("U", "M"):
                gem = np.asarray(S.strategie_daten(f"M{m}", name, daten)[f"test_{test}"])
                ein = np.asarray(S.strategie_daten(f"U{m}", name, daten)[f"test_{test}"])
                v = K.vergleich(gem - ein)
                v.update(strategie=name, m=m, test=test)
                vielfalt.append(v)
    return {"reihen": reihen, "vielfalt": vielfalt}


# --- Verdikte ------------------------------------------------------------------------------------------------------------------------------

def verdict_zelle(t0f: float, c: float, wert: float, standard: float, beste: float, beste_zelle: tuple, test: str, fehler: float) -> tuple:
    """Primäransicht: die gewählte Zelle des groben Rasters gegen Standard und beste Zelle (Mittel aus 40 Läufen je Testinstanz)."""
    wo = C.TESTMENGE_TEXT[test]
    if (t0f, c) == K.STANDARD:
        return "info", (f"Die Standardeinstellung {einstellung_text(t0f, c)} hat auf {wo} eine mittlere Testlücke von **{z(wert)} %**; die beste Zelle des groben Rasters "
                        f"{einstellung_text(*beste_zelle)} liegt bei {z(beste)} %, also **{z(wert - beste)} Punkte** darunter (Zellenmittel aus 1 200 Läufen, Standardfehler etwa {z(fehler)}).")
    diff = round(wert - standard, 6)          # die Zellenwerte sind auf 4 Stellen gespeichert; ohne Runden kippt die Grenze 0,10 an der letzten Binärstelle
    if diff <= -0.10:
        return "success", (f"Die Einstellung {einstellung_text(t0f, c)} liegt auf {wo} mit **{z(wert)} %** um **{z(-diff)} Punkte unter** dem Standard ({z(standard)} %); "
                           f"die beste Zelle {einstellung_text(*beste_zelle)} hat {z(beste)} % (Zellenmittel aus 1 200 Läufen, Standardfehler etwa {z(fehler)}).")
    if diff >= 0.10:
        return "warning", (f"Die Einstellung {einstellung_text(t0f, c)} liegt auf {wo} mit **{z(wert)} %** um **{z(diff)} Punkte über** dem Standard ({z(standard)} %); "
                           f"die beste Zelle {einstellung_text(*beste_zelle)} hat {z(beste)} % (Zellenmittel aus 1 200 Läufen, Standardfehler etwa {z(fehler)}).")
    return "info", (f"Die Einstellung {einstellung_text(t0f, c)} liegt auf {wo} mit {z(wert)} % weniger als 0,10 Punkte vom Standard ({z(standard)} %) entfernt: "
                    f"kein Unterschied festgestellt (Standardfehler eines Zellenmittels etwa {z(fehler)}).")


def verdict_lauf(luecke: float, start_luecke: float, auswertungen: int, angenommen: int) -> tuple:
    """Der eine Lauf der Primäransicht: Einzelwert, kein Befund."""
    return "info", (f"Dieser eine Lauf endet **{z(luecke)} %** über der besten bekannten Tour (Start: {z(start_luecke, 0)} %), nach {auswertungen} Auswertungen "
                    f"(1 Starttour und {auswertungen - 1} vorgeschlagene Züge, davon {angenommen} angenommen). Ein Einzellauf ist keine Messung: "
                    "die Zahlen der Seite sind Mittel über viele Läufe.")


def verdict_lohnt(gegen_standard: dict, standard: float, beste: float, beste_zelle: tuple, pilot: float, abstand_gegenprobe: float) -> tuple:
    """Kernfrage 1. `gegen_standard`: {Strategie: {"schlaegt", "umgekehrt", "zahl"}}; Zellenwerte des groben Rasters auf Test-M; der Abstand
    Standard minus beste Zelle auch aus der Gegenprobe mit anderen Zufalls-Seeds."""
    g, zf, r = (gegen_standard[s] for s in ("gitter", "zufall", "racing"))
    zahl = g["zahl"]
    text = (f"Gitter, Zufallssuche und Racing schlagen die geratene Standardeinstellung in **{g['schlaegt']}, {zf['schlaegt']} und {r['schlaegt']} von {zahl} Bedingungen** "
            f"(m = 5, 20, 50; einheitlich und gemischt; je 50 Wiederholungen); der Standard schlägt sie in {g['umgekehrt']}, {zf['umgekehrt']} und {r['umgekehrt']}. "
            "Die Reihenfolge der drei Zahlen ist nicht stabil (zwei unabhängige Wiederholungen mit neuen Zufalls-Seeds: 4, 6 und 5 sowie 5, 5 und 4). "
            f"Auf Test-M liegt der Standard bei {z(standard)} %, der Pilot-Wert (1; 2) bei {z(pilot)} % und die beste Zelle {einstellung_text(*beste_zelle)} "
            f"des groben Rasters bei {z(beste)} %: **{z(standard - beste)} Punkte** Abstand zwischen Standard und guter Zone (Gegenprobe mit anderen Zufalls-Seeds: {z(abstand_gegenprobe)}). ")
    kleinste = min(g["schlaegt"], zf["schlaegt"], r["schlaegt"])
    if 2 * kleinste >= zahl:
        return "success", text + "Einstellen lohnt in diesem Aufbau."
    if max(g["schlaegt"], zf["schlaegt"], r["schlaegt"]) == 0:
        return "warning", text + "Bei diesem Budget schlägt keine der drei Strategien den Standard nach der Regel."
    return "info", text + "Einstellen lohnt hier nicht in jeder Bedingung: die Strategien finden die gute Zone mit 1 000 Läufen nicht zuverlässig."


def verdict_verfahren(racing_zufall: dict, anteil: tuple, kleinster: int, grob: dict, racing_zufall_grob: dict) -> tuple:
    """Kernfrage 2. `grob`: {Bedingung: {"zufall": Paar, "racing": Paar}} für das grobe Gitter; `racing_zufall_grob`: Zählung Racing gegen
    Zufallssuche in den drei Bedingungen m = 3, 6, 12."""
    text = (f"Racing schlägt die Zufallssuche in **{racing_zufall['schlaegt']} von {racing_zufall['zahl']} Bedingungen** (umgekehrt: {racing_zufall['umgekehrt']}) "
            f"und verbraucht dabei im Mittel {z(anteil[0], 0)} bis {z(anteil[1], 0)} % des Budgets von 1 000 Läufen (kleinster Verbrauch einer Wiederholung: {kleinster} Läufe). "
            f"In den drei Bedingungen m = 3, 6, 12 (100 Wiederholungen) schlägt Racing die Zufallssuche in {racing_zufall_grob['schlaegt']}, die Zufallssuche Racing in {racing_zufall_grob['umgekehrt']}. "
            "Solche Zählungen liegen an der Nachweisgrenze: in zwei unabhängigen Wiederholungen der Messung mit neuen Zufalls-Seeds schlug Racing die Zufallssuche in 0 von 6 Bedingungen, "
            "und die Ausnahme bei m = 3, 6, 12 wechselt die Stelle; bei m = 3 hat Racing nur 3 Konfigurationsinstanzen und kann nichts ausscheiden. ")
    teile = []
    for bed, paare in grob.items():
        p = paare["zufall"]
        urteil = "schlägt" if p["schlaegt"] else ("unterliegt" if p["umgekehrt"] else "kein Unterschied festgestellt")
        teile.append(f"m = {S.BEDINGUNGEN[bed][1]}: {zv(p['mittel'])} [{zv(p['lo'])}; {zv(p['hi'])}], {urteil}")
    text += ("Das grobe 30-Zellen-Gitter mit mehreren Läufen je Zelle gegen die Zufallssuche bei gleichem Budget (Differenz der Testlücke auf Test-M, 100 Wiederholungen, "
             "Intervall über die Wiederholungen): " + "; ".join(teile) + ". ")
    gegen_racing = sum(p["racing"]["schlaegt"] for p in grob.values())
    text += f"Gegen Racing schlägt das grobe Gitter in {gegen_racing} von {len(grob)} dieser Bedingungen. Kein Konfigurator-Ranking: eigene Einrunden-Umsetzung, nicht irace."
    return ("success" if 2 * racing_zufall["schlaegt"] >= racing_zufall["zahl"] else "info"), text


def verdict_rauschen(zeilen: list, paare: dict) -> tuple:
    """Kernfrage 3 und Expander. `zeilen`: Kennzahlen der Zufallssuche bei m = 5 mit 1, 5, 25 Läufen je Kandidat (Schlüssel r, fluch, mittel, auswahl);
    `paare`: {r: Vergleich „r Läufe je Kandidat minus ein Lauf je Kandidat“ nach der Regel}."""
    eins = zeilen[0]
    text = (f"Bei m = 5 und einem Lauf je Kandidat und Instanz sieht die gewählte Einstellung auf den Konfigurationsinstanzen um **{z(eins['fluch'])} Punkte** besser aus, "
            f"als sie auf den Testinstanzen ist (Auswahllücke {z(eins['auswahl'])} %, Testlücke {z(eins['mittel'])} %; Zufallssuche, 50 Wiederholungen).")
    for q in zeilen[1:]:
        p = paare[q["r"]]
        if p["schlaegt"]:
            urteil = "schlägt die Fassung mit einem Lauf"
        elif p["umgekehrt"]:
            urteil = "unterliegt der Fassung mit einem Lauf"
        else:
            urteil = "kein Unterschied zur Fassung mit einem Lauf festgestellt"
        text += (f" Mit {q['r']} Läufen je Kandidat ({q['kandidaten']} Kandidaten) sind es {z(q['fluch'])} Punkte; Testlücke {z(q['mittel'])} %, "
                 f"Differenz {zv(p['mittel'])} [{zv(p['lo'])}; {zv(p['hi'])}]: {urteil}.")
    text += (" Der Siegerfluch fällt mit mehr Läufen je Kandidat; ob die Testgüte steigt, ist eine zweite Frage. Welche Teilung des Budgets besser ist, ist offen: in zwei unabhängigen Wiederholungen "
             "mit neuen Zufalls-Seeds war die Regel in der einen für keine der beiden Fassungen, in der anderen nur für 25 Läufe erfüllt.")
    return ("warning" if eins["fluch"] >= 1.0 else "info"), text


def verdict_spielmodell(zeilen: list, kandidaten: int, r: int) -> tuple:
    """Experiment 1a. `zeilen` aus `esl_spielmodell.tabelle`."""
    wahl = next(q for q in zeilen if (q["K"], q["r"]) == (kandidaten, r))
    bester = min(zeilen, key=lambda q: q["wahr"])
    groesster = max(zeilen, key=lambda q: q["fluch"])
    text = (f"Budget 12 als {kandidaten} Kandidaten × {r} {'Lauf' if r == 1 else 'Läufe'}: Der Gewählte sieht nach **{z(float(wahl['auswahl']), 3)}** aus und ist im Mittel "
            f"**{z(float(wahl['wahr']), 3)}** wert, Siegerfluch {z(float(wahl['fluch']), 3)} (ohne Auswahl: {z(float(spiel.OHNE_AUSWAHL), 1)}). "
            f"Den größten Siegerfluch ({z(float(groesster['fluch']), 3)}) hat {groesster['K']} × {groesster['r']}, den besten wahren Wert ({z(float(bester['wahr']), 3)}) hat {bester['K']} × {bester['r']}: "
            "Siegerfluch und Auswahlqualität sind verschiedene Dinge. Spielmodell mit erfundenen Zahlen, keine Messung.")
    return "info", text


def verdict_racing_hand(schritt: dict, instanzen: int) -> tuple:
    """Experiment 1b: ein Racing-Schritt am Handbeispiel."""
    summen = ", ".join(str(int(x)) if float(x).is_integer() else z(x, 1) for x in schritt["rangsummen"])
    kopf = f"Nach {instanzen} Instanzen: Rangsummen A, B, C, D = {summen}; Friedman-Statistik {z(schritt['statistik'])}, p = {z(schritt['p'], 4)}. "
    if not schritt["nachtest"]:
        return "info", kopf + "Das liegt über 0,05: kein Nachtest, **keiner scheidet aus**. Racing braucht Instanzen, bevor es Läufe spart."
    raus = [racing.HAND_NAMEN[j] for j in range(len(racing.HAND_NAMEN)) if j not in schritt["bleiben"]]
    bleibt = [racing.HAND_NAMEN[j] for j in schritt["bleiben"]]
    return "success", kopf + (f"Der Nachtest läuft: Schwelle {z(schritt['schwelle'], 3)} für den Abstand zur kleinsten Rangsumme; **{' und '.join(raus)} "
                              f"{'scheidet' if len(raus) == 1 else 'scheiden'} aus**, {' und '.join(bleibt)} {'bleibt' if len(bleibt) == 1 else 'bleiben'}.")


def verdict_landschaft(land: dict, standard: float, pilot: float, sd_300: float, test: str, raster: str) -> tuple:
    """Experiment 2. `standard`, `pilot`: Zellenwerte des groben Rasters; `sd_300`: Standardabweichung eines Mittels aus 300 Läufen."""
    rand = ""
    ts = sorted({t for t, _ in land["zellen"]})
    cs = sorted({c for _, c in land["zellen"]})
    if land["beste_zelle"][0] in (ts[0], ts[-1]) or land["beste_zelle"][1] in (cs[0], cs[-1]):
        rand = " (am Rand des Rasters)"
    text = (f"{C.TESTMENGE_TEXT[test]}, Raster {C.RASTER_TEXT[raster]}: beste Zelle {einstellung_text(*land['beste_zelle'])} mit **{z(land['beste_luecke'])} %**{rand}, "
            f"Median der {land['zahl']} Zellen {z(land['median'])} %, schlechteste {einstellung_text(*land['schlechteste_zelle'])} mit {z(land['schlechteste'], 1)} %. "
            f"**{land['innerhalb_03']} von {land['zahl']}** Zellen liegen innerhalb 0,3 Punkte der besten, {land['innerhalb_10']} innerhalb 1,0 Punkt (Zählung an festen Schwellen, bei Zellenmitteln mit Standardfehler rauschempfindlich). "
            f"Standard (0,3; 3): {z(standard)} %, Pilot-Wert (1; 2): {z(pilot)} % (beide aus dem groben Raster, 40 Läufe je Testinstanz). "
            f"Ein Zellenmittel aus {land['laeufe']} Läufen je Testinstanz ist nur begrenzt genau: aus 10 Läufen je Testinstanz streut es mit einer Standardabweichung von {z(sd_300)} Punkten.")
    if raster == "fein":
        text += " Im feinen Raster ist die beste Zelle auf denselben Testinstanzen gewählt, an denen sie gemessen ist: der Wert ist optimistisch."
    return "info", text


def verdict_strategien(bed: str, test: str, zeilen: list, paare: list) -> tuple:
    """Experiment 3. `paare`: Liste (Text A, Text B, Paar)."""
    art, m = S.BEDINGUNGEN[bed][0], S.BEDINGUNGEN[bed][1]
    zahl = paare[0][2]["zahl"]
    teile = []
    for a, b, p in paare:
        if p["schlaegt"]:
            urteil = f"**{a} schlägt {b}**"
        elif p["umgekehrt"]:
            urteil = f"**{b} schlägt {a}**"
        else:
            urteil = f"{a} gegen {b}: kein Unterschied festgestellt"
        teile.append(f"{urteil} ({zv(p['mittel'])} [{zv(p['lo'])}; {zv(p['hi'])}], {a} besser in {p['besser_in']} von {p['zahl']})")
    verbrauch = ", ".join(f"{q['text']} {z(q['laeufe_mittel'], 0)}" for q in zeilen if q["name"] not in ("standard", "pilot"))
    text = (f"{'Einheitliche' if art == 'U' else 'Gemischte'} Konfigurationsinstanzen, m = {m}, {zahl} Wiederholungen, {C.TESTMENGE_TEXT[test]}: "
            + "; ".join(teile) + f". Verbrauchte Läufe im Mittel: {verbrauch} (Budget 1 000).")
    return ("success" if any(p["schlaegt"] or p["umgekehrt"] for _, _, p in paare) else "info"), text


def verdict_instanzzahl(reihen: dict, vielfalt: list) -> tuple:
    """Experiment 4. `reihen`: {(Art, Strategie): [(m, Mittel)]}; `vielfalt`: 18 Vergleiche gemischt minus einheitlich."""
    teile = []
    for name in ("gitter", "zufall", "racing"):
        diffs = [reihen[(art, name)][-1][1] - reihen[(art, name)][0][1] for art in ("U", "M")]
        teile.append(f"{K.STRATEGIE_TEXT[name]} {zv(diffs[0])} (einheitlich) und {zv(diffs[1])} (gemischt)")
    mit_null = sum(1 for v in vielfalt if v["lo"] <= 0 <= v["hi"])
    kleinste, groesste = min(v["mittel"] for v in vielfalt), max(v["mittel"] for v in vielfalt)
    text = ("Von m = 5 auf m = 50 ändert sich die mittlere Testlücke (eigene Testmenge, 50 Wiederholungen) um: " + "; ".join(teile) + " Punkte. "
            f"**Vielfalt:** Von den {len(vielfalt)} Differenzen gemischt minus einheitlich (gleiche Testmenge) enthalten **{mit_null}** die 0 im 95-%-Intervall; "
            f"die Differenzen liegen zwischen {zv(kleinste)} und {zv(groesste)} Punkten. ")
    if mit_null == len(vielfalt):
        text += ("Kein Einfluss festgestellt; das heißt nicht „kein Einfluss“ (die Auflösung liegt bei etwa ±0,2 Punkten). "
                 "In zwei unabhängigen Wiederholungen mit neuen Zufalls-Seeds enthielten 18 und 14 von 18 Intervallen die 0 (Differenzen bis etwa ±0,3 Punkte): 18 von 18 ist kein scharfer Wert.")
    else:
        text += f"In {len(vielfalt) - mit_null} Fällen schließt das Intervall die 0 aus (ohne Korrektur für {len(vielfalt)} Vergleiche)."
    return "info", text


def verdict_live(zeile: dict, mittel_studie: float, text_strategie: str, sekunden: float) -> tuple:
    """Experiment 3, Knopf: eine neue Wiederholung."""
    return "info", (f"Neue Wiederholung, {text_strategie}: gewählt {einstellung_text(zeile['t0f'], zeile['c'])} unter {zeile['kandidaten']} Kandidaten mit {zeile['laeufe']} Läufen; "
                    f"Auswahllücke {z(zeile['auswahl'])} %, Testlücke **{z(zeile['test'])} %** auf {C.TESTMENGE_TEXT[zeile['testmenge']]} (Mittel der Messreihe: {z(mittel_studie)} %). "
                    f"Gerechnet: {zeile['gerechnet']} Läufe in {z(sekunden, 1)} s. Eine Wiederholung ist ein Einzelwert, kein Befund.")


def bruch_text(x: Fraction) -> str:
    return f"{x.numerator}/{x.denominator}" if x.denominator != 1 else str(x.numerator)
