"""Konstanten: Auswahlmöglichkeiten der Regler, Farben, Presets und Texte, die App und README gemeinsam nutzen."""

T0F_STUFEN = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0)        # Zeilen des groben Rasters
C_STUFEN = (1.0, 2.0, 3.0, 4.0, 6.0)                 # Spalten des groben Rasters
TESTMENGEN = ("M", "U")
TESTMENGE_TEXT = {"M": "Test-M (gemischt)", "U": "Test-U (gleichverteilt)"}
RASTER = ("grob", "fein")
RASTER_TEXT = {"grob": "grob, 6 × 5 Zellen", "fein": "fein, 12 × 12 Zellen"}
BEDINGUNGEN = ("M5", "M20", "M50", "U5", "U20", "U50", "M3", "M6", "M12")
TEILUNGEN = ("12 × 1", "6 × 2", "4 × 3", "3 × 4", "2 × 6", "1 × 12")      # Kandidaten × Läufe je Kandidat, Budget 12
RACING_INSTANZEN = (3, 4, 5)
INSTANZ_MIN, INSTANZ_MAX = 1, 30
SEED_MAX, DEFAULT_SEED = 999999, 35

DEFAULTS = {"test": "M", "raster": "grob", "t0f": 0.3, "c": 3.0, "instanz": 1, "seed": DEFAULT_SEED, "bedingung": "M5", "teilung": "12 × 1", "racing": 5}

COLOR_STANDARD = "#B8860B"
COLOR_PILOT = "#4c78a8"
COLOR_BESTE = "#2F6B65"
COLOR_WAHL = "#C0392B"
COLOR_GRAU = "rgba(120,120,120,0.75)"
STRATEGIE_FARBE = {
    "standard": COLOR_STANDARD, "pilot": COLOR_PILOT, "gitter": "#7b6fa6", "zufall": "#C0392B", "racing": "#2F6B65", "grob": "#1f77b4",
    "zufall_box": "#e39c5a", "zufall_r5": "#b05c8a", "zufall_r25": "#6d3b5a",
}

PRESETS = {
    "Standard gegen gute Zone": dict(DEFAULTS),
    "Von Hand (Spielmodell)": {**DEFAULTS, "teilung": "3 × 4", "racing": 3},
    "Landschaft Test-M": {**DEFAULTS, "raster": "fein", "t0f": 1.0, "c": 2.0},
    "Gleiches Budget m = 6": {**DEFAULTS, "bedingung": "M6", "t0f": 0.3, "c": 1.0},
    "Wenige Konfigurationsinstanzen": {**DEFAULTS, "bedingung": "M3"},
    "Viele Konfigurationsinstanzen": {**DEFAULTS, "bedingung": "M50"},
    "Einheitliche Instanzen (Test-U)": {**DEFAULTS, "test": "U", "bedingung": "U20"},
    "Heißer Start, schnelle Abkühlung": {**DEFAULTS, "t0f": 3.0, "c": 1.0},
}
PRESET_HELP = {
    "Standard gegen gute Zone": "Voreinstellung: die geratene Standardeinstellung (Starttemperatur 0,3 Skalen, Abkühlung 3 Zehnerpotenzen) auf dem groben Raster, Strategien bei 5 gemischten Konfigurationsinstanzen.",
    "Von Hand (Spielmodell)": "Das Handbeispiel: Budget 12 als 3 Kandidaten mit je 4 Läufen, Racing-Schritt nach 3 Instanzen (keiner scheidet aus).",
    "Landschaft Test-M": "Das feine Raster mit 144 Feldern auf den gemischten Testinstanzen; der Lauf nutzt die Einstellung (1; 2).",
    "Gleiches Budget m = 6": "Grobes Gitter mit 5 Läufen je Zelle und Instanz gegen Zufallssuche und Racing bei 6 Konfigurationsinstanzen; der Lauf nutzt die Zelle (0,3; 1).",
    "Wenige Konfigurationsinstanzen": "Nur 3 Konfigurationsinstanzen: das grobe Gitter bewertet jede Zelle mit 11 Läufen je Instanz.",
    "Viele Konfigurationsinstanzen": "50 gemischte Konfigurationsinstanzen: das Gitter hat nur noch 4 × 4 Zellen, die Zufallssuche 20 Kandidaten.",
    "Einheitliche Instanzen (Test-U)": "Gleichverteilte Konfigurations- und Testinstanzen, m = 20.",
    "Heißer Start, schnelle Abkühlung": "Der Randfall (3; 1): heißer Start, nur eine Zehnerpotenz Abkühlung. Die Endtemperatur liegt bei 0,3 Skalen, so hoch wie die Starttemperatur des Standards.",
}
