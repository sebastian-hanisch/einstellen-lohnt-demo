"""Einstellen lohnt: Gitter, Zufallssuche und Racing bei gleichem Budget - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Annealing für die Rundtour hat zwei Stellschrauben (Starttemperatur, Gesamtabkühlung). Die Demo zeigt die verrauschte Landschaft dieser
Einstellungen und vergleicht Gitter, Zufallssuche, Racing und ein grobes Gitter mit mehreren Läufen bei gleichem Budget (1 000 Läufe).
Die Messreihe ist vorgerechnet (data/esl_studie.json); live laufen ein einzelnes Annealing und auf Knopfdruck eine Wiederholung einer Strategie.

Lauffähig mit: streamlit run app.py
"""

import time

import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import esl_configure as K
import esl_constants as C
import esl_evaluation as E
import esl_layout as L
import esl_presets as P
import esl_racing as R
import esl_spielmodell as SP
import esl_study as S
import esl_visualization as V

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Einstellen lohnt: Gitter, Zufallssuche und Racing bei gleichem Budget – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _uebersicht():
    return E.uebersicht()


@st.cache_data(show_spinner=False)
def _instanzzahl():
    return E.instanzzahl()


@st.cache_data(show_spinner=False)
def _lauf(settings):
    return E.live_lauf(settings)


@st.cache_data(show_spinner=False)
def _paar(bed, a, b, test):
    return S.paar(bed, a, b, test)


def _tabelle(kopf, zeilen):
    return "\n".join(["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)] + ["| " + " | ".join(z) + " |" for z in zeilen])


z, zv = E.z, E.zv

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in esl_layout.py).
st.html(L.kopf_css(L.dunkles_design()))
with st.container(key="kopf"):
    st.title("🎛️ Einstellen lohnt: Gitter, Zufallssuche und Racing bei gleichem Budget")
st.markdown(
    """
Ein Verfahren hat Stellschrauben, und auch die Einstellungen bilden eine **Landschaft**: Jeder Punkt ist eine Einstellung, seine Höhe die Güte des Verfahrens.
Anders als bei der Länge einer Tour ist hier **jeder Wert der Ausgang eines verrauschten Laufs und kostet Budget**. Diese Demo stellt ein **Simulated Annealing**
für die Rundtour ein (Starttemperatur und Gesamtabkühlung) und vergleicht **Gitter, Zufallssuche, Racing** und ein **grobes Gitter mit mehreren Läufen je Zelle**
bei gleichem Gesamtbudget von 1 000 Läufen. Gemessen wird auf getrennten **Testinstanzen**, jede Strategie mit frischen Testläufen.

**Voraussetzung:** Zählweise „voll“: jeder vorgeschlagene Zug zählt eine Auswertung, ein Lauf hat 3 000 Auswertungen (die Zählweisen selbst vergleicht das Stück
„Nachbarschaft und Landschaft“ dieser Reihe). Alle Instanzen sind erfunden, alle Verfahren eigene Umsetzungen; es wird kein Konfigurator-Ranking behauptet.

Weiter unten: vier Abschnitte **🔬 Experiment**, der Expander **Auswahlrauschen im Einzelnen**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert das Einstellen bei festem Budget", expanded=True):
    st.markdown(
        """
1. **Kandidaten anlegen:** Einstellungen (Starttemperatur t0f, Gesamtabkühlung c) als Gitter oder zufällig im Suchraum (t0f von 0,01 bis 3,16 Skalen, c von 0,5 bis 6 Zehnerpotenzen).
2. **Läufe verteilen:** Jeder Kandidat läuft auf den **Konfigurationsinstanzen** (m Stück); zusammen höchstens 1 000 Läufe zu je 3 000 Auswertungen.
3. **Wählen und testen:** Gewählt wird die kleinste mittlere **Lücke** (Abstand zur besten bekannten Tour in Prozent). Die Wahl wird danach auf 30 Testinstanzen mit je 10 neuen Läufen gemessen.
4. **Warum das nicht trivial ist:** Die Auswahl nimmt das Minimum verrauschter Werte. Das Minimum sieht besser aus, als die Einstellung ist (**Siegerfluch**), und mehr Kandidaten heißt weniger Läufe je Kandidat.

| Strategie | Was sie tut |
|---|---|
| **Gitter g × g** | g = ⌊√(1000/m)⌋ Stufen je Achse über den ganzen Suchraum, ein Lauf je Zelle und Instanz (m = 5, 20, 50: 196, 49, 16 Zellen). |
| **Zufallssuche** | ⌊1000/m⌋ gleichverteilte Kandidaten (in log t0f und c), ein Lauf je Kandidat und Instanz. |
| **Racing** | Einrunden-Fassung des F-Race-Prinzips: Instanz für Instanz ein Lauf je Überlebendem; ab der dritten Instanz Friedman-Test und Conover-Nachtest, signifikant Schlechtere scheiden aus. Eigene Umsetzung, nicht irace. |
| **Grobes Gitter, mehrere Läufe** | 30 feste Zellen (t0f 0,01 bis 3; c 1 bis 6), ⌊1000/(30 m)⌋ Läufe je Zelle und Instanz (m = 3, 6, 12: 11, 5, 2 Läufe). |
| **Standard / Pilot-Wert** | Keine Suche: die geratene Einstellung (0,3; 3) und der Wert (1; 2) aus einem Vorversuch der Planung (dort mit dem 1,8-fachen Budget gewählt). |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.init_session_state_defaults()

with st.sidebar:
    P.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Einstellung des Annealing**")
    t0f = st.select_slider("Starttemperatur t0f (in Skalen)", options=list(C.T0F_STUFEN), key="t0f_select", format_func=lambda v: f"{v:g}".replace(".", ","),
                           help="Starttemperatur in Einheiten der Skala s (mittlere Kantenlänge der Nächste-Nachbar-Tour der Instanz).")
    c = st.select_slider("Gesamtabkühlung c (Zehnerpotenzen)", options=list(C.C_STUFEN), key="c_select", format_func=lambda v: f"{v:g}",
                         help="Die Endtemperatur liegt c Zehnerpotenzen unter der Starttemperatur.")
    st.markdown("**Landschaft**")
    test = st.radio("Testmenge", C.TESTMENGEN, key="test_radio", format_func=C.TESTMENGE_TEXT.get,
                    help="Test-M: je 10 gleichverteilte, geclusterte und Gitter-Instanzen. Test-U: 30 gleichverteilte. Gilt für Ergebnis und Experiment 2.")
    raster = st.radio("Raster des Wärmebilds", C.RASTER, key="raster_radio", format_func=C.RASTER_TEXT.get,
                      help="Grob: 30 Zellen mit 40 Läufen je Testinstanz. Fein: 144 Felder mit 10 Läufen je Testinstanz.")
    st.markdown("**Strategien bei gleichem Budget**")
    bed = st.selectbox("Konfigurationsinstanzen", C.BEDINGUNGEN, key="bed_select", format_func=S.bedingung_text,
                       help="Art und Zahl m der Instanzen, auf denen die Strategien wählen. m = 3, 6, 12: mit grobem Gitter; m = 5, 20, 50: mit Gitter g × g.")
    st.markdown("**Von Hand**")
    teilung = st.selectbox("Budget 12: Kandidaten × Läufe", C.TEILUNGEN, key="teilung_select", help="Spielmodell zum Siegerfluch: 12 Läufe auf K Kandidaten mit je r Läufen verteilt.")
    racing_inst = st.radio("Racing-Schritt nach … Instanzen", C.RACING_INSTANZEN, key="racing_radio", horizontal=True, help="Handbeispiel mit vier Kandidaten A bis D.")
    st.markdown("**Einzelner Lauf**")
    instanz = st.slider("Testinstanz (Nummer)", *P.bounds("inst_slider"), key="inst_slider", help="Auf welcher der 30 Testinstanzen der eine Lauf oben gerechnet wird.")
    seed = st.number_input("Zufalls-Seed des Laufs", *P.bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuen Lauf würfeln", width="stretch", on_click=P.randomize_seed)

P.sync_query_params({"test_radio": test, "raster_radio": raster, "t0f_select": t0f, "c_select": c, "inst_slider": int(instanz), "seed_input": int(seed),
                     "bed_select": bed, "teilung_select": teilung, "racing_radio": racing_inst})

settings = E.Settings(test, raster, float(t0f), float(c), int(instanz), int(seed), bed, teilung, int(racing_inst))
grob = S.landschaft("grob", settings.test)
standard_zelle = S.zelle_wert(settings.test, K.STANDARD)
pilot_zelle = S.zelle_wert(settings.test, K.PILOT)
wahl_zelle = S.zelle_wert(settings.test, (settings.t0f, settings.c))
wahl_fehler = float(grob["fehler"][list(K.GROB_ZELLEN).index((settings.t0f, settings.c))])
lauf = _lauf(settings)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: eine Einstellung, viele Läufe")
m1, m2, m3, m4 = st.columns(4)
# Delta immer als „mein Wert minus Referenz“; die Farbe regelt delta_color="inverse" (Vorzeichen-Falle, DEMO-PLAYBOOK §2).
m1.metric(f"Ihre Einstellung {E.einstellung_text(settings.t0f, settings.c)}", f"{z(wahl_zelle)} %", delta=f"{zv(wahl_zelle - standard_zelle)} Punkte gegen Standard", delta_color="inverse")
m2.metric("Standard (0,3; 3)", f"{z(standard_zelle)} %", delta="Referenz", delta_color="off")
m3.metric(f"Beste Zelle {E.einstellung_text(*grob['beste_zelle'])}", f"{z(grob['beste_luecke'])} %", delta=f"{zv(grob['beste_luecke'] - standard_zelle)} Punkte gegen Standard", delta_color="inverse")
m4.metric("Dieser eine Lauf", f"{z(lauf['luecke'])} %", delta=f"{lauf['auswertungen']} Auswertungen", delta_color="off")
st.caption(f"Mittlere Testlücke auf {C.TESTMENGE_TEXT[settings.test]}: Abstand zur besten bekannten Tour in Prozent, Mittel über 30 Testinstanzen × 40 Läufe (vorgerechnet). "
           "Die beste bekannte Tour stammt aus einer iterierten Lokalsuche und ist nicht als optimal bewiesen.")
kind, text = E.verdict_zelle(settings.t0f, settings.c, wahl_zelle, standard_zelle, grob["beste_luecke"], grob["beste_zelle"], settings.test, wahl_fehler)
getattr(st, kind)(text)
links, rechts = st.columns([3, 2])
with links:
    st.plotly_chart(V.build_lauf(lauf["lauf"]["spur"], lauf["referenz"]), width="stretch", key="lauf_chart")
with rechts:
    st.plotly_chart(V.build_tour(lauf["inst"].punkte, lauf["lauf"]["tour"]), width="stretch", key="tour_chart")
st.caption(f"Ein Lauf auf Testinstanz {settings.instanz} ({lauf['inst'].n} Orte, Familie „{lauf['inst'].familie}“): links die Lücke der aktuellen und der besten gesehenen Tour über die "
           "3 000 Auswertungen, rechts die beste gesehene Tour.")
kind, text = E.verdict_lauf(lauf["luecke"], lauf["start_luecke"], lauf["auswertungen"], lauf["lauf"]["angenommen"])
getattr(st, kind)(text)

# --- Kernfragen ----------------------------------------------------------------------------------------------------------------------------

u = _uebersicht()
grob_m = S.landschaft("grob", "M")
st.markdown("## ❓ Kernfrage 1: Lohnt Einstellen?")
grob_m2 = S.landschaft("grob", "M", gegenprobe=True)
kind, text = E.verdict_lohnt(u["gegen_standard"], S.zelle_wert("M", K.STANDARD), grob_m["beste_luecke"], grob_m["beste_zelle"], S.zelle_wert("M", K.PILOT),
                             S.zelle_wert("M", K.STANDARD, gegenprobe=True) - grob_m2["beste_luecke"])
getattr(st, kind)(text)
st.markdown("## ❓ Kernfrage 2: Lohnt ein besseres Verfahren zum Einstellen?")
kind, text = E.verdict_verfahren(u["racing_zufall"], u["racing_anteil"], u["racing_kleinster"], u["grob"], u["racing_zufall_grob"])
getattr(st, kind)(text)
st.markdown("## ❓ Kernfrage 3: Wie viel Rauschen steckt in der Auswahl?")
rausch, rausch_paare = E.rauschen_zeilen(), E.rauschen_paare()
kind, text = E.verdict_rauschen(rausch, rausch_paare)
getattr(st, kind)(text)
st.caption(E.REGEL_TEXT + " " + E.VORAUSSETZUNG + " Die Vergleiche sind nicht für Mehrfachtests korrigiert; wie stabil solche Urteile sind, ist Thema des Stücks zum Vergleichen dieser Reihe. "
           "Welche Strategie man wählen soll, ist damit nicht gesichert: die Zählungen gelten für diesen Aufbau.")

st.markdown("---")

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Von Hand – Siegerfluch und ein Racing-Schritt")
st.markdown(
    "**Spielmodell (erfunden, keine Messung):** Ein Kandidat ist mit Wahrscheinlichkeit 1/4 gut (wahre Lücke 3), sonst schlecht (5); jeder Lauf zeigt den wahren Wert plus oder minus 1. "
    "Das Budget von 12 Läufen wird auf K Kandidaten mit je r Läufen verteilt, gewählt wird die kleinste Summe. Alle Werte sind exakte Brüche."
)
spiel_zeilen = SP.tabelle()
k_wahl, r_wahl = settings.teilung_paar
sp1, sp2 = st.columns([3, 2])
with sp1:
    st.plotly_chart(V.build_spielmodell(spiel_zeilen, (k_wahl, r_wahl)), width="stretch", key="spiel_chart")
with sp2:
    st.markdown(_tabelle(["K × r", "wahrer Wert", "Auswahlwert", "Siegerfluch"],
                         [[f"{q['K']} × {q['r']}", z(float(q["wahr"]), 3), z(float(q["auswahl"]), 3), z(float(q["fluch"]), 3)] for q in spiel_zeilen]))
kind, text = E.verdict_spielmodell(spiel_zeilen, k_wahl, r_wahl)
getattr(st, kind)(text)
st.markdown(
    "**Ein Racing-Schritt:** vier Kandidaten A bis D, erfundene Lücken in Prozent je Instanz. Je Instanz werden Ränge vergeben (1 = kleinste Lücke); "
    "der Friedman-Test fragt, ob die Rangsummen mehr streuen als bei gleich guten Kandidaten."
)
hand = R.hand_matrix(settings.racing)
schritt = R.racing_schritt(hand)
st.markdown(_tabelle(["Instanz", "A", "B", "C", "D"],
                     [[str(i + 1)] + [z(float(x), 1) for x in zeile] for i, zeile in enumerate(hand)]
                     + [["**Rangsumme**"] + [f"**{int(x)}**" for x in schritt["rangsummen"]]]))
kind, text = E.verdict_racing_hand(schritt, settings.racing)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Die Landschaft der Einstellungen")
land = S.landschaft(settings.raster, settings.test)
marken = {"Standard": K.STANDARD, "Pilot-Wert": K.PILOT, "beste Zelle": land["beste_zelle"]}
if settings.raster == "grob":
    marken["Ihre Wahl"] = (settings.t0f, settings.c)
st.plotly_chart(V.build_waermebild(land, settings.raster, marken), width="stretch", key="land_chart")
st.caption(f"Mittlere Testlücke je Einstellung auf {C.TESTMENGE_TEXT[settings.test]} ({land['laeufe']} Läufe je Testinstanz und Zelle, vorgerechnet). Die Farbskala endet 2,5 Punkte über der besten Zelle. "
           + ("Standard und Pilot-Wert liegen nicht auf dem feinen Raster und sind dort nicht eingezeichnet." if settings.raster == "fein" else "Rahmen: Standard, Pilot-Wert, beste Zelle, Ihre Wahl."))
kind, text = E.verdict_landschaft(land, standard_zelle, pilot_zelle, S.aufloesung(settings.test), settings.test, settings.raster)
getattr(st, kind)(text)
gegen = S.landschaft("grob", settings.test, gegenprobe=True)
st.caption(f"Gegenprobe mit anderen Zufalls-Seeds (grobes Raster, {C.TESTMENGE_TEXT[settings.test]}): beste Zelle {E.einstellung_text(*gegen['beste_zelle'])} mit {z(gegen['beste_luecke'])} %, "
           f"Standard {z(S.zelle_wert(settings.test, K.STANDARD, gegenprobe=True))} %, Pilot-Wert {z(S.zelle_wert(settings.test, K.PILOT, gegenprobe=True))} %, Median {z(gegen['median'])} %. "
           "Der Abstand einer Einstellung zur besten Zelle ist ein Bedauern (Mehrkosten im Rückblick gegen die beste Einstellung, hier in Prozentpunkten der Lücke); "
           "für die beste Zelle selbst ist er optimistisch, weil sie auf denselben Testinstanzen gewählt ist.")

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Strategien bei gleichem Budget")
bed_test = S.eigene_testmenge(settings.bedingung)
zeilen = E.strategie_zeilen(settings.bedingung, bed_test)
st.caption(f"Konfigurationsinstanzen: {S.bedingung_text(settings.bedingung)}; {zeilen[0]['zahl']} Wiederholungen (Instanzen, Kandidaten und Läufe je Wiederholung neu); "
           f"Testlücke auf {C.TESTMENGE_TEXT[bed_test]} aus 300 frischen Läufen je Strategie und Wiederholung. Vorgerechnet.")
st.plotly_chart(V.build_strategien(zeilen, next(q["mittel"] for q in zeilen if q["name"] == "standard")), width="stretch", key="strategien_chart")
st.markdown(_tabelle(
    ["Strategie", "Kandidaten", "verbrauchte Läufe (Mittel)", "Testlücke Mittel ± SD", "90. Perzentil", "Auswahllücke", "Test minus Auswahl"],
    [[q["text"], str(q["kandidaten"]), z(q["laeufe_mittel"], 0), f"{z(q['mittel'])} ± {z(q['sd'])}", z(q["p90"]),
      "–" if q["auswahl"] is None else z(q["auswahl"]), "–" if q["fluch"] is None else zv(q["fluch"])] for q in zeilen]))
namen = [q["name"] for q in zeilen if q["name"] not in ("standard", "pilot")]
paar_namen = [(a, b) for i, a in enumerate(namen) for b in namen[i + 1:]] + [(a, "standard") for a in namen]
texte = {q["name"]: q["text"] for q in zeilen}
paare = [(texte[a], texte[b], _paar(settings.bedingung, a, b, bed_test)) for a, b in paar_namen]
st.markdown(_tabelle(
    ["A", "B", "A minus B (Punkte)", "95 % über Wiederholungen", "95 % über Testinstanzen", "A besser in", "Urteil"],
    [[a, b, zv(p["mittel"]), f"[{zv(p['lo'])}; {zv(p['hi'])}]", f"[{zv(p['lo_inst'])}; {zv(p['hi_inst'])}]", f"{p['besser_in']} von {p['zahl']}",
      "**A schlägt B**" if p["schlaegt"] else ("**B schlägt A**" if p["umgekehrt"] else "kein Unterschied festgestellt")] for a, b, p in paare]))
kind, text = E.verdict_strategien(settings.bedingung, bed_test, zeilen, [x for x in paare if "Standard" not in x[1]])
getattr(st, kind)(text)
st.caption("„Test minus Auswahl“ ist der Siegerfluch: positiv heißt, die Auswahl sah besser aus, als die Einstellung ist. " + E.REGEL_TEXT)
live_namen = [n for n in E.LIVE_STRATEGIEN if n in namen]
lc1, lc2 = st.columns([2, 3])
with lc1:
    live_name = st.selectbox("Strategie für eine neue Wiederholung", live_namen, key="live_strategie", format_func=K.STRATEGIE_TEXT.get)
with lc2:
    st.write("")
    if st.button("🧮 Eine neue Wiederholung rechnen (rund 1 300 Läufe, wenige Sekunden)", key="live_knopf"):
        with st.spinner("Rechne rund 1 300 Annealing-Läufe (wenige Sekunden) …"):
            start = time.perf_counter()
            ergebnis = E.live_wiederholung(settings.bedingung, live_name, settings.seed)
            st.session_state["live_ergebnis"] = (settings.bedingung, live_name, settings.seed, ergebnis, time.perf_counter() - start)
live = st.session_state.get("live_ergebnis")
if live and live[:3] == (settings.bedingung, live_name, settings.seed):
    kind, text = E.verdict_live(live[3], next(q["mittel"] for q in zeilen if q["name"] == live_name), K.STRATEGIE_TEXT[live_name], live[4])
    getattr(st, kind)(text)
else:
    st.caption("Der Knopf rechnet eine neue Wiederholung mit dem Zufalls-Seed aus der Seitenleiste (nicht Teil der vorgerechneten Messreihe). Racing läuft hier nicht live: "
               "seine bis zu 50 Stufen brauchen ein Vielfaches der Zeit.")

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Wie viele Konfigurationsinstanzen, welche Vielfalt?")
iz = _instanzzahl()
reihen = {}
for (art, name), punkte in iz["reihen"].items():
    reihen[f"{K.STRATEGIE_TEXT[name]}, {'einheitlich' if art == 'U' else 'gemischt'}"] = (name, punkte, art == "U")
st.plotly_chart(V.build_instanzzahl(reihen, "Richtwert der Literatur: etwa 50 bei homogenen, mindestens 300 bei heterogenen Mengen"), width="stretch", key="instanz_chart")
st.caption("Mittlere Testlücke gegen die Zahl der Konfigurationsinstanzen; einheitlich konfiguriert wird auf Test-U gemessen, gemischt auf Test-M (die beiden Testmengen sind verschieden schwer, "
           "die Linienpaare also nicht direkt vergleichbar). Der Richtwert nach Eggensperger u. a. (arXiv 1705.06058, nur Kurzfassung und Auszug gelesen) liegt bei oder über dem rechten Rand.")
kind, text = E.verdict_instanzzahl(iz["reihen"], iz["vielfalt"])
getattr(st, kind)(text)

with st.expander("Auswahlrauschen im Einzelnen"):
    st.markdown("Zufallssuche bei 5 gemischten Konfigurationsinstanzen und gleichem Budget (1 000 Läufe), je 50 Wiederholungen: viele Kandidaten mit einem Lauf gegen wenige Kandidaten mit vielen Läufen.")
    st.plotly_chart(V.build_rauschen(rausch), width="stretch", key="rausch_chart")
    st.markdown(_tabelle(["Variante", "Auswahllücke", "Testlücke Mittel ± SD", "Test minus Auswahl (Siegerfluch)"],
                         [[q["text"], z(q["auswahl"]), f"{z(q['mittel'])} ± {z(q['sd'])}", zv(q["fluch"])] for q in rausch]))
    kind, text = E.verdict_rauschen(rausch, rausch_paare)
    getattr(st, kind)(text)
    st.markdown("In `noisy-bo-demo` (Gauß-Prozess, adaptive Auswahl) schaden Wiederholungen bei gleichmäßiger Verteilung; hier (feste Strategien, getrennte Testmenge) schlägt die Fassung mit 5 Läufen je Kandidat "
                "die mit einem Lauf, die mit 25 Läufen nicht; beide liegen im Mittel unter der Fassung mit einem Lauf. Verschiedener Aufbau, kein Widerspruch; welche Teilung des Budgets besser ist, "
                "ist offen: eine unabhängige Wiederholung mit neuen Zufalls-Seeds erfüllt die Regel nur für 25 Läufe.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Zählweise voll, zufälliger Zug aus der vollen Nachbarschaft** | Mit Nachbarlisten ist der Zug ein anderer; ob die Landschaft der Einstellungen dann dieselbe Form hat, ist nicht gemessen. | Stück „Nachbarschaft und Landschaft“ (Zählweisen) |
| **Was nach einer Messung vorn liegt, liegt vorn** | Die Urteile hier beruhen auf 50 bzw. 100 Wiederholungen und einer festen Regel ohne Korrektur für Mehrfachtests; die Testinstanzen sind fest. | Stück zum ehrlichen Vergleichen dieser Reihe |
| **Ein Zellenmittel ist die Höhe der Landschaft** | Ein Mittel aus 300 Läufen streut mit einer Standardabweichung von {z(S.aufloesung("M"))} Punkten (Test-M) bzw. {z(S.aufloesung("U"))} (Test-U): Unterschiede von 0,1 Punkten liegen darunter. | mehr Läufe je Zelle |
| **Das grobe Gitter kennt einen vernünftigen Bereich** | Seine 30 Zellen wurden in der Planung festgelegt, bevor eine Strategie lief; die beste Zelle liegt am Rand (c = 1), die beste Stelle ist also vermutlich nicht gefunden. Ab m = 34 passt das Gitter nicht mehr ins Budget. | – |
| **Lauflänge 3 000, 20 bis 40 Orte, zwei Parameter** | Andere Lauflängen, Größen und Parameterzahlen sind nicht gemessen. | – |
| **Racing in einer Runde** | Mehrere Runden mit neu gezogenen Kandidaten (wie in irace) oder ein Ersatzmodell (wie in `bayes-opt-demo`) sind hier kein Gegner. | `bayes-opt-demo` (Verweis) |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben und gesucht.** Gegeben sind ein Verfahren mit Einstellung $\theta = (t_{0f}, c)$, Instanzen $i$ und ein Budget von $R$ Läufen. Gesucht ist eine Einstellung mit kleiner erwarteter Lücke auf neuen Instanzen.

| Symbol | Bedeutung |
|---|---|
| $n$ | Zahl der Orte einer Instanz (20 bis 40) |
| $s_i$ | Skala der Instanz $i$: mittlere Kantenlänge der Nächste-Nachbar-Tour |
| $t_{0f}$, $c$ | Starttemperatur in Skalen, Gesamtabkühlung in Zehnerpotenzen |
| $B$ | Auswertungen je Lauf (3 000) |
| $R$ | Budget in Läufen (1 000) |
| $m$ | Zahl der Konfigurationsinstanzen |
| $L^*_i$ | Länge der besten bekannten Tour der Instanz $i$ (nicht als optimal bewiesen) |
| $G_i(\theta)$ | Lücke eines Laufs: Zufallsgröße |

**Annealing.** Start mit einer zufälligen Tour (1 Auswertung). In Schritt $t = 1, \dots, B-1$ wird ein 2-opt-Zug gleichverteilt aus den $n(n-3)/2$ Zügen gezogen und bewertet (1 Auswertung); er wird angenommen, wenn seine Längenänderung $\Delta \le 0$ ist, sonst mit Wahrscheinlichkeit

$$\exp\!\left(-\frac{\Delta}{T_t}\right), \qquad T_t = t_{0f}\, s_i \cdot 10^{-c\,(t-1)/(B-1)}.$$

Gewertet wird die beste gesehene Länge $L$.

**Lücke und Auswahl.**

$$G_i(\theta) = 100 \cdot \frac{L - L^*_i}{L^*_i}, \qquad \hat\theta = \arg\min_{\theta \in \text{Kandidaten}} \; \frac{1}{m\,r} \sum_{i=1}^{m} \sum_{k=1}^{r} G_{i,k}(\theta).$$

Die **Auswahllücke** ist der Wert dieses Minimums, die **Testlücke** das Mittel von $G$ für $\hat\theta$ über 30 Testinstanzen und je 10 neue Läufe; **Siegerfluch** = Testlücke minus Auswahllücke.

**Budget.** Gitter: $g = \lfloor \sqrt{R/m} \rfloor$, $g^2 m$ Läufe. Zufallssuche: $\lfloor R/(m r) \rfloor$ Kandidaten. Grobes Gitter: $\rho = \lfloor R/(30\,m) \rfloor$ Läufe je Zelle und Instanz. Racing: $\min(2\lfloor R/m \rfloor, \lfloor R/6 \rfloor)$ Anfangskandidaten.

**Racing-Schritt.** Bei $b$ Instanzen und $k$ Kandidaten mit Rängen $r_{ij}$ und Rangsummen $R_j$ (ohne Gleichstände):

$$\chi^2_F = \frac{12}{b\,k\,(k+1)} \sum_{j=1}^{k} R_j^2 \;-\; 3\,b\,(k+1).$$

Ist der p-Wert (Chi-Quadrat mit $k-1$ Freiheitsgraden) kleiner als 0,05, scheidet Kandidat $j$ aus, wenn

$$R_j - \min_l R_l \;>\; t_{0{,}975;\,(b-1)(k-1)} \cdot \sqrt{\frac{2\left(b \sum_{i,j} r_{ij}^2 - \sum_j R_j^2\right)}{(b-1)(k-1)}}.$$

Bei Gleichständen gelten mittlere Ränge und die übliche Korrektur der Friedman-Statistik. Die Schwelle des Nachtests ist eine Handformel nach Conover; sie ist hier nur gegen die Handrechnung und über Eigenschaften geprüft, nicht gegen eine unabhängige Referenz.

**Siegerfluch im Spielmodell.** Mit $S$ = Summe der $r$ Läufe eines Kandidaten und $K$ unabhängigen Kandidaten:

$$P(\min S = s) = P(S \ge s)^K - P(S > s)^K, \qquad E[\text{wahrer Wert des Gewählten}] = \sum_s P(\min S = s)\, E[\text{wahrer Wert} \mid S = s].$$

**Vergleichsregel.** „A schlägt B“, wenn die mittlere gepaarte Differenz der Testlücke über die Wiederholungen höchstens $-0{,}10$ Punkte beträgt und die 95-%-Bootstrap-Intervalle des Mittels über die Wiederholungen und über die Testinstanzen ganz unter 0 liegen.

Das ist eine vollständige Beschreibung der gerechneten Verfahren bis auf drei Festlegungen: Racing prüft erstmals nach 3 Instanzen und endet bei höchstens 3 Überlebenden; es rechnet eine weitere Instanz nur, wenn alle Überlebenden noch ins Budget passen; und Gleichstände der Auswahl gehen an den Kandidaten mit der kleineren Nummer.

**Literatur** (Lesestand je Quelle): Birattari, Stützle, Paquete, Varrentrapp (2002), „A Racing Algorithm for Configuring Metaheuristics“, GECCO 2002, S. 11–18 (gelesen). López-Ibáñez, Dubois-Lacoste, Pérez Cáceres, Birattari, Stützle (2016), „The irace package“, Operations Research Perspectives 3:43–58 (nicht gelesen; hier nicht nachgebaut). Hutter, Hoos, Leyton-Brown (2011), „Sequential Model-Based Optimization for General Algorithm Configuration“, LION 5, LNCS 6683:507–523 (Kurzfassung und Einleitung gelesen; hier nicht nachgebaut). Eggensperger, Lindauer, Hutter, „Pitfalls and Best Practices in Algorithm Configuration“, arXiv 1705.06058 (Kurzfassung und Auszug gelesen).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Landschaften: Rauigkeit bis Verfahrenswahl](https://sebastianhanisch.net/konzepte-landschaften-einstellung-vergleich.html)."
)
