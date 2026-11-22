"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt Zahlen, nicht Seeds."""

import esl_evaluation as ev
import esl_racing as R
import esl_spielmodell as SP


def _paar(mittel, lo, hi, schlaegt=False, umgekehrt=False, besser=30, zahl=50):
    return {"mittel": mittel, "lo": lo, "hi": hi, "lo_inst": lo, "hi_inst": hi, "schlaegt": schlaegt, "umgekehrt": umgekehrt, "besser_in": besser, "zahl": zahl}


def _zaehlung(schlaegt, umgekehrt=0, zahl=6):
    return {"schlaegt": schlaegt, "umgekehrt": umgekehrt, "zahl": zahl}


# --- Zahlformate -----------------------------------------------------------------------------------------------------------------------------

def test_zahlformate():
    assert ev.z(3.456) == "3,46" and ev.z(-0.5, 1) == "−0,5" and ev.zv(0.25) == "+0,25" and ev.zv(-0.25) == "−0,25" and ev.zv(0.0) == "+0,00"
    assert ev.einstellung_text(0.3, 3.0) == "(0,3; 3)" and ev.einstellung_text(0.01, 1.0) == "(0,01; 1)" and ev.einstellung_text(0.1234567, 2.5) == "(0,123; 2,5)"
    assert ev.Settings(teilung="6 × 2").teilung_paar == (6, 2)


# --- Primäransicht ---------------------------------------------------------------------------------------------------------------------------

def test_verdict_zelle_standard_nennt_abstand_zur_besten_zelle():
    kind, text = ev.verdict_zelle(0.3, 3.0, 4.60, 4.60, 3.90, (0.3, 1.0), "M", 0.08)
    assert kind == "info"
    assert "Standardeinstellung (0,3; 3)" in text and "**4,60 %**" in text and "(0,3; 1) liegt bei 3,90 %" in text and "**0,70 Punkte** darunter" in text and "Standardfehler etwa 0,08" in text


def test_verdict_zelle_schwellen_sind_inklusive_bei_0_10_punkten():
    assert ev.verdict_zelle(1.0, 2.0, 4.50, 4.60, 3.90, (0.3, 1.0), "M", 0.1)[0] == "success"          # genau −0,10
    kind, text = ev.verdict_zelle(1.0, 2.0, 4.20, 4.60, 3.90, (0.3, 1.0), "M", 0.1)
    assert kind == "success" and "**4,20 %**" in text and "**0,40 Punkte unter**" in text and "Standard (4,60 %)" in text and "Test-M (gemischt)" in text
    assert ev.verdict_zelle(1.0, 2.0, 4.52, 4.60, 3.90, (0.3, 1.0), "M", 0.1)[0] == "info"             # −0,08: kein Unterschied festgestellt
    assert "kein Unterschied festgestellt" in ev.verdict_zelle(1.0, 2.0, 4.65, 4.60, 3.90, (0.3, 1.0), "M", 0.1)[1]
    assert ev.verdict_zelle(1.0, 2.0, 4.70, 4.60, 3.90, (0.3, 1.0), "M", 0.1)[0] == "warning"          # genau +0,10
    kind, text = ev.verdict_zelle(3.0, 1.0, 20.5, 4.60, 3.90, (0.3, 1.0), "U", 0.2)
    assert kind == "warning" and "**20,50 %**" in text and "**15,90 Punkte über**" in text and "Test-U (gleichverteilt)" in text


def test_verdict_lauf_nennt_zaehlung():
    kind, text = ev.verdict_lauf(4.321, 250.4, 3000, 1234)
    assert kind == "info" and "**4,32 %**" in text and "Start: 250 %" in text and "nach 3000 Auswertungen" in text and "2999 vorgeschlagene Züge, davon 1234 angenommen" in text
    assert "keine Messung" in text


# --- Kernfragen ------------------------------------------------------------------------------------------------------------------------------

def test_verdict_lohnt_drei_arten():
    alle = {"gitter": _zaehlung(5), "zufall": _zaehlung(4, 1), "racing": _zaehlung(5)}
    kind, text = ev.verdict_lohnt(alle, 4.60, 3.90, (0.3, 1.0), 4.20, 0.98)
    assert kind == "success" and "**5, 4 und 5 von 6 Bedingungen**" in text and "schlägt sie in 0, 1 und 0" in text
    assert "Standard bei 4,60 %" in text and "Pilot-Wert (1; 2) bei 4,20 %" in text and "(0,3; 1) des groben Rasters bei 3,90 %" in text and "**0,70 Punkte**" in text and "Gegenprobe mit anderen Zufalls-Seeds: 0,98" in text
    assert text.endswith("Einstellen lohnt in diesem Aufbau.")
    grenze = {"gitter": _zaehlung(3), "zufall": _zaehlung(3), "racing": _zaehlung(6)}
    assert ev.verdict_lohnt(grenze, 4.6, 3.9, (0.3, 1.0), 4.2, 1.0)[0] == "success"                    # die Hälfte genügt (inklusive)
    teils = {"gitter": _zaehlung(2), "zufall": _zaehlung(3), "racing": _zaehlung(4)}
    kind, text = ev.verdict_lohnt(teils, 4.6, 3.9, (0.3, 1.0), 4.2, 1.0)
    assert kind == "info" and "nicht in jeder Bedingung" in text
    keine = {"gitter": _zaehlung(0), "zufall": _zaehlung(0), "racing": _zaehlung(0)}
    kind, text = ev.verdict_lohnt(keine, 4.6, 3.9, (0.3, 1.0), 4.2, 1.0)
    assert kind == "warning" and "schlägt keine der drei Strategien den Standard" in text


def test_verdict_verfahren_nennt_racing_und_das_grobe_gitter():
    grob = {
        "M3": {"zufall": _paar(-0.33, -0.57, -0.08, schlaegt=True), "racing": _paar(-0.30, -0.5, -0.1, schlaegt=True)},
        "M6": {"zufall": _paar(-0.36, -0.53, -0.19, schlaegt=True), "racing": _paar(-0.1, -0.3, 0.1)},
        "M12": {"zufall": _paar(-0.11, -0.23, 0.02), "racing": _paar(0.2, 0.05, 0.4, umgekehrt=True)},
    }
    kind, text = ev.verdict_verfahren(_zaehlung(0, 0), (75.5, 98.3), 638, grob, _zaehlung(0, 1, 3))
    assert kind == "info"
    assert "**0 von 6 Bedingungen** (umgekehrt: 0)" in text and "im Mittel 76 bis 98 % des Budgets" in text and "638 Läufe" in text
    assert "In den drei Bedingungen m = 3, 6, 12 (100 Wiederholungen) schlägt Racing die Zufallssuche in 0, die Zufallssuche Racing in 1." in text
    assert "m = 3: −0,33 [−0,57; −0,08], schlägt" in text and "m = 6: −0,36 [−0,53; −0,19], schlägt" in text
    assert "m = 12: −0,11 [−0,23; +0,02], kein Unterschied festgestellt" in text
    assert "Gegen Racing schlägt das grobe Gitter in 1 von 3 dieser Bedingungen" in text and "Kein Konfigurator-Ranking" in text and "nicht irace" in text
    assert ev.verdict_verfahren(_zaehlung(2, 0), (75.5, 98.3), 638, grob, _zaehlung(0, 1, 3))[0] == "info"          # 2 von 6: unter der Hälfte
    assert ev.verdict_verfahren(_zaehlung(3, 0), (75.5, 98.3), 638, grob, _zaehlung(0, 1, 3))[0] == "success"       # die Hälfte genügt (inklusive)
    grob["M12"]["zufall"] = _paar(0.3, 0.1, 0.5, umgekehrt=True)
    assert "m = 12: +0,30 [+0,10; +0,50], unterliegt" in ev.verdict_verfahren(_zaehlung(0, 1), (75.5, 98.3), 638, grob, _zaehlung(0, 1, 3))[1]


def _rausch(fluch_eins=3.27):
    return [
        {"r": 1, "kandidaten": 200, "fluch": fluch_eins, "auswahl": 1.35, "mittel": 4.62},
        {"r": 5, "kandidaten": 40, "fluch": 1.47, "auswahl": 2.89, "mittel": 4.36},
        {"r": 25, "kandidaten": 8, "fluch": 0.78, "auswahl": 3.70, "mittel": 4.48},
    ]


def test_verdict_rauschen_nennt_jede_variante_mit_urteil():
    paare = {5: _paar(-0.26, -0.41, -0.11, schlaegt=True), 25: _paar(-0.14, -0.29, 0.02)}
    kind, text = ev.verdict_rauschen(_rausch(), paare)
    assert kind == "warning"
    assert "um **3,27 Punkte** besser" in text and "Auswahllücke 1,35 %, Testlücke 4,62 %" in text
    assert "Mit 5 Läufen je Kandidat (40 Kandidaten) sind es 1,47 Punkte; Testlücke 4,36 %, Differenz −0,26 [−0,41; −0,11]: schlägt die Fassung mit einem Lauf." in text
    assert "Mit 25 Läufen je Kandidat (8 Kandidaten) sind es 0,78 Punkte; Testlücke 4,48 %, Differenz −0,14 [−0,29; +0,02]: kein Unterschied zur Fassung mit einem Lauf festgestellt." in text
    paare[25] = _paar(0.2, 0.05, 0.4, umgekehrt=True)
    assert "unterliegt der Fassung mit einem Lauf" in ev.verdict_rauschen(_rausch(), paare)[1]
    assert ev.verdict_rauschen(_rausch(1.0), paare)[0] == "warning" and ev.verdict_rauschen(_rausch(0.99), paare)[0] == "info"      # Schwelle 1,0 inklusive


# --- Experimente -----------------------------------------------------------------------------------------------------------------------------

def test_verdict_spielmodell_nennt_die_gewaehlte_teilung_und_die_extreme():
    zeilen = SP.tabelle()
    kind, text = ev.verdict_spielmodell(zeilen, 3, 4)
    assert kind == "info" and "3 Kandidaten × 4 Läufe" in text and "**3,626**" in text and "**3,847**" in text and "Siegerfluch 0,221" in text and "ohne Auswahl: 4,5" in text
    assert "größten Siegerfluch (0,899) hat 12 × 1" in text and "besten wahren Wert (3,302) hat 12 × 1" in text and "keine Messung" in text
    assert "12 Kandidaten × 1 Lauf:" in ev.verdict_spielmodell(zeilen, 12, 1)[1]


def test_verdict_racing_hand_drei_vier_fuenf_instanzen():
    kind, text = ev.verdict_racing_hand(R.racing_schritt(R.hand_matrix(3)), 3)
    assert kind == "info" and "Rangsummen A, B, C, D = 5, 8, 5, 12" in text and "Friedman-Statistik 6,60, p = 0,0858" in text and "**keiner scheidet aus**" in text
    kind, text = ev.verdict_racing_hand(R.racing_schritt(R.hand_matrix(5)), 5)
    assert kind == "success" and "8, 14, 8, 20" in text and "11,88, p = 0,0078" in text and "Schwelle 4,536" in text and "**B und D scheiden aus**, A und C bleiben" in text
    kind, text = ev.verdict_racing_hand(R.racing_schritt(R.hand_matrix(4)), 4)
    assert kind == "success" and "7, 11, 6, 16" in text and "**B und D scheiden aus**" in text
    einer = {"rangsummen": [3.0, 4.5, 4.5, 12.0], "statistik": 9.0, "p": 0.01, "nachtest": True, "schwelle": 5.0, "bleiben": [0, 1, 2]}
    assert "= 3, 4,5, 4,5, 12;" in ev.verdict_racing_hand(einer, 3)[1] and "**D scheidet aus**, A und B und C bleiben" in ev.verdict_racing_hand(einer, 3)[1]


def _land(beste_zelle=(0.3, 1.0), zahl=30):
    zellen = [(t, c) for t in (0.01, 0.03, 0.1, 0.3, 1.0, 3.0) for c in (1.0, 2.0, 3.0, 4.0, 6.0)]
    return {"zellen": zellen, "beste_zelle": beste_zelle, "beste_luecke": 3.88, "median": 5.0, "schlechteste": 20.53, "schlechteste_zelle": (3.0, 1.0),
            "innerhalb_03": 1, "innerhalb_10": 11, "zahl": zahl, "laeufe": 40}


def test_verdict_landschaft_nennt_alle_kennzahlen_und_den_rand():
    kind, text = ev.verdict_landschaft(_land(), 4.59, 4.20, 0.17, "M", "grob")
    assert kind == "info"
    assert "beste Zelle (0,3; 1) mit **3,88 %** (am Rand des Rasters)" in text and "Median der 30 Zellen 5,00 %" in text and "schlechteste (3; 1) mit 20,5 %" in text
    assert "**1 von 30** Zellen liegen innerhalb 0,3 Punkte der besten, 11 innerhalb 1,0 Punkt" in text
    assert "Standard (0,3; 3): 4,59 %, Pilot-Wert (1; 2): 4,20 %" in text and "Standardabweichung von 0,17 Punkten" in text and "optimistisch" not in text
    mitte = ev.verdict_landschaft(_land((0.3, 2.0)), 4.59, 4.20, 0.17, "U", "fein")[1]
    assert "(am Rand des Rasters)" not in mitte and "optimistisch" in mitte and "Test-U (gleichverteilt)" in mitte


def _zeile(name, text, laeufe):
    return {"name": name, "text": text, "laeufe_mittel": laeufe}


def test_verdict_strategien_drei_urteile():
    zeilen = [_zeile("grob", "grobes Gitter", 990.0), _zeile("zufall", "Zufallssuche", 999.0), _zeile("standard", "Standard (0,3; 3)", 0.0)]
    paare = [("grobes Gitter", "Zufallssuche", _paar(-0.33, -0.57, -0.08, schlaegt=True, besser=68, zahl=100))]
    kind, text = ev.verdict_strategien("M3", "M", zeilen, paare)
    assert kind == "success"
    assert "Gemischte Konfigurationsinstanzen, m = 3, 100 Wiederholungen, Test-M (gemischt)" in text
    assert "**grobes Gitter schlägt Zufallssuche** (−0,33 [−0,57; −0,08], grobes Gitter besser in 68 von 100)" in text
    assert "Verbrauchte Läufe im Mittel: grobes Gitter 990, Zufallssuche 999 (Budget 1 000)" in text and "Standard" not in text.split("Verbrauchte")[1]
    kein = [("Racing", "Zufallssuche", _paar(0.04, -0.09, 0.17, besser=23))]
    kind, text = ev.verdict_strategien("U50", "U", zeilen, kein)
    assert kind == "info" and "Einheitliche Konfigurationsinstanzen, m = 50" in text and "Racing gegen Zufallssuche: kein Unterschied festgestellt (+0,04 [−0,09; +0,17], Racing besser in 23 von 50)" in text
    um = [("Gitter g × g", "Zufallssuche", _paar(0.34, 0.2, 0.48, umgekehrt=True, besser=10))]
    kind, text = ev.verdict_strategien("M50", "M", zeilen, um)
    assert kind == "success" and "**Zufallssuche schlägt Gitter g × g**" in text


def test_verdict_instanzzahl_zaehlt_die_intervalle_mit_null():
    reihen = {(art, s): [(5, 4.8), (20, 4.6), (50, 4.3 if s != "gitter" else 4.9)] for art in ("U", "M") for s in ("gitter", "zufall", "racing")}
    vielfalt = [{"mittel": d, "lo": d - 0.2, "hi": d + 0.2} for d in (-0.1, 0.0, 0.05, 0.09) * 4 + (-0.06, 0.02)]
    kind, text = ev.verdict_instanzzahl(reihen, vielfalt)
    assert kind == "info" and "Gitter g × g +0,10 (einheitlich) und +0,10 (gemischt)" in text and "Zufallssuche −0,50 (einheitlich) und −0,50 (gemischt)" in text
    assert "Von den 18 Differenzen" in text and "enthalten **18** die 0" in text and "zwischen −0,10 und +0,09 Punkten" in text
    assert "Kein Einfluss festgestellt; das heißt nicht „kein Einfluss“" in text
    vielfalt[0] = {"mittel": -0.5, "lo": -0.7, "hi": -0.3}
    text = ev.verdict_instanzzahl(reihen, vielfalt)[1]
    assert "enthalten **17** die 0" in text and "In 1 Fällen schließt das Intervall die 0 aus (ohne Korrektur für 18 Vergleiche)" in text
    vielfalt[1] = {"mittel": 0.0, "lo": 0.0, "hi": 0.3}          # Grenze: 0 am Rand zählt als enthalten
    assert "enthalten **17** die 0" in ev.verdict_instanzzahl(reihen, vielfalt)[1]


def test_verdict_live_ist_als_einzelwert_gekennzeichnet():
    zeile = {"t0f": 0.3, "c": 1.0, "laeufe": 990, "kandidaten": 30, "auswahl": 3.21, "test": 4.05, "testmenge": "M", "gerechnet": 1290}
    kind, text = ev.verdict_live(zeile, 4.39, "grobes Gitter, mehrere Läufe", 2.34)
    assert kind == "info" and "gewählt (0,3; 1) unter 30 Kandidaten mit 990 Läufen" in text and "Auswahllücke 3,21 %, Testlücke **4,05 %**" in text
    assert "Mittel der Messreihe: 4,39 %" in text and "1290 Läufe in 2,3 s" in text and "kein Befund" in text
