"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# --- Zusätze dieser Demo (unter der Vorlage): jede Option, jedes Preset mit seiner erwarteten Verdikt-Zeile, Adresszeile, Expander per Titel ---

import pytest  # noqa: E402

import esl_constants as C  # noqa: E402
import esl_evaluation as ev  # noqa: E402
import esl_presets as P  # noqa: E402
import esl_study as S  # noqa: E402


def _app(**query) -> AppTest:
    at = AppTest.from_file(APP_PATH)
    for k, v in query.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at) -> str:
    return "\n".join([e.value for art in ("success", "info", "warning") for e in getattr(at, art)] + [m.value for m in at.markdown] + [c.value for c in at.caption])


def test_standardlauf_zeigt_vier_kennzahlen_und_den_titel():
    at = _app()
    assert len(at.metric) == 4
    assert at.title[0].value.endswith("Einstellen lohnt: Gitter, Zufallssuche und Racing bei gleichem Budget")


@pytest.mark.parametrize("state_key", [k for k, s in P.SETTING_SPECS.items() if s.optionen is not None])
def test_jede_option_jedes_auswahlreglers_laeuft(state_key):
    at = _app()
    for wert in P.SETTING_SPECS[state_key].optionen:
        regler = next(w for art in ("select_slider", "selectbox", "radio") for w in getattr(at.sidebar, art) if w.key == state_key)
        regler.set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception, (state_key, wert, [str(e) for e in at.exception])


# je Preset eine Zeile, die im Verdikt stehen muss, und eine, die nicht stehen darf (kein Preset ohne Effekt meldet einen Effekt)
ERWARTET = {
    "Standard gegen gute Zone": ("Die Standardeinstellung (0,3; 3) hat auf Test-M (gemischt)", "Punkte unter** dem Standard"),
    "Von Hand (Spielmodell)": ("Das liegt über 0,05: kein Nachtest, **keiner scheidet aus**", "scheiden aus**"),
    "Landschaft Test-M": ("Raster fein, 12 × 12 Zellen", "Raster grob, 6 × 5 Zellen: beste"),
    "Gleiches Budget m = 6": ("Gemischte Konfigurationsinstanzen, m = 6, 100 Wiederholungen", "m = 5, 50 Wiederholungen, Test-M"),
    "Wenige Konfigurationsinstanzen": ("Gemischte Konfigurationsinstanzen, m = 3, 100 Wiederholungen", "m = 5, 50 Wiederholungen, Test-M"),
    "Viele Konfigurationsinstanzen": ("Gemischte Konfigurationsinstanzen, m = 50, 50 Wiederholungen", "m = 5, 50 Wiederholungen, Test-M"),
    "Einheitliche Instanzen (Test-U)": ("Einheitliche Konfigurationsinstanzen, m = 20, 50 Wiederholungen, Test-U (gleichverteilt)", "Die Standardeinstellung (0,3; 3) hat auf Test-M"),
    "Heißer Start, schnelle Abkühlung": ("Punkte über** dem Standard", "Punkte unter** dem Standard"),
}


def test_erwartungen_decken_alle_presets():
    assert set(ERWARTET) == set(C.PRESETS)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_seine_erwartete_verdikt_zeile(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    text = _texte(at)
    drin, nicht = ERWARTET[name]
    assert drin in text, name
    assert nicht not in text, name


def test_heisser_start_meldet_keinen_vorteil_und_die_beste_zelle_keinen_nachteil():
    at = _app(t0f="3.0", c="1.0")
    assert "Punkte über** dem Standard" in _texte(at)
    beste = S.landschaft("grob", "M")["beste_zelle"]
    at = _app(t0f=str(beste[0]), c=str(beste[1]))
    assert "Punkte unter** dem Standard" in _texte(at)


def test_adresszeile_wird_uebernommen_und_ungueltiges_faellt_auf_den_standard():
    at = _app(bed="M12", test="U", raster="fein", inst="99", t0f="0.77", teilung="2 × 6", racing="4")
    werte = {w.key: w.value for art in ("select_slider", "selectbox", "radio", "slider") for w in getattr(at.sidebar, art)}
    assert werte["bed_select"] == "M12" and werte["test_radio"] == "U" and werte["raster_radio"] == "fein" and werte["teilung_select"] == "2 × 6" and werte["racing_radio"] == 4
    assert werte["inst_slider"] == 30                    # begrenzt
    assert werte["t0f_select"] == C.DEFAULTS["t0f"]     # 0,77 ist keine Stufe: Standard bleibt
    assert "m = 12, 100 Wiederholungen" in _texte(at)


def test_kernfragen_stehen_vor_den_experimenten_und_nennen_die_voraussetzung():
    at = _app()
    text = _texte(at)
    for stelle in ("Kernfrage 1: Lohnt Einstellen?", "Kernfrage 2: Lohnt ein besseres Verfahren zum Einstellen?", "Kernfrage 3: Wie viel Rauschen steckt in der Auswahl?"):
        assert stelle in text
    assert text.index("Kernfrage 3") < text.index("Spielmodell (erfunden, keine Messung)")
    assert "Zählweise voll (jeder vorgeschlagene Zug zählt eine Auswertung)" in text and "Kein Konfigurator-Ranking" in text and "kein Konfigurator-Ranking" in text
    assert ev.REGEL_TEXT in text
    assert len([s for s in at.subheader if s.value.startswith("🔬 Experiment")]) == 4        # höchstens fünf Experimente je Seite


def test_expander_per_titel():
    at = _app()
    titel = [e.label for e in at.expander]
    for erwartet in ("So funktioniert das Einstellen bei festem Budget", "Auswahlrauschen im Einzelnen", "📐 Mathematische Formulierung"):
        assert erwartet in titel
    assert titel[-1] == "📐 Mathematische Formulierung"
    formel = next(e for e in at.expander if e.label == "📐 Mathematische Formulierung")
    inhalt = "\n".join(m.value for m in formel.markdown)
    assert "| Symbol | Bedeutung |" in inhalt and "nicht irace" not in inhalt and "(gelesen)" in inhalt and "(nicht gelesen; hier nicht nachgebaut)" in inhalt


def test_live_wiederholung_auf_knopfdruck_zeigt_ein_einzelwert_verdikt():
    at = _app(bed="M3")
    assert "Neue Wiederholung" not in _texte(at)
    at.button(key="live_knopf").click().run(timeout=TIMEOUT)
    assert not at.exception
    text = _texte(at)
    assert "Neue Wiederholung, Zufallssuche: gewählt" in text and "Eine Wiederholung ist ein Einzelwert, kein Befund." in text
    at.sidebar.number_input(key="seed_input").set_value(36).run(timeout=TIMEOUT)        # anderes Szenario: das alte Ergebnis verschwindet
    assert "Neue Wiederholung" not in _texte(at)
