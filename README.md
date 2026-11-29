# Einstellen lohnt: Gitter, Zufallssuche und Racing bei gleichem Budget – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-einstellen-lohnt-demo.streamlit.app/)** -->

Stück der Reihe **„Landschaften, Einstellung und Vergleich“** (Bereich Optimierung, Feld „Metaheuristiken und Suche“) in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Das Stück `landschaft-messen-demo` nimmt an, dass eine Landschaft exakt gegebene Werte hat (die Länge einer Tour ist ein Rechenergebnis). Diese Demo hebt die Annahme auf: Auch die Einstellungen eines Verfahrens bilden eine Landschaft, aber **jeder Wert ist der Ausgang eines verrauschten Laufs und kostet Budget**. Die Annahme, die dieses Stück stehen lässt, lautet „was nach einer Messung vorn liegt, liegt vorn“; wie stabil solche Urteile sind, ist Thema des Stücks zum ehrlichen Vergleichen (`vergleich-kippt-demo`).

Vehikel ist die Lieferroute als Rundtour über 20 bis 40 Orte (erfundene Instanzen, keine reale Datenquelle), eingestellt wird ein **Simulated Annealing mit 2-opt-Zügen** und zwei Parametern. Alle Verfahren sind eigene Umsetzungen. Nichts davon ist neu: Racing, Zufallssuche und Siegerfluch sind Lehrbuch und Forschung; neu ist hier nur, dass sich die Befunde mit genannten Zähleinheiten vorführen lassen.

## Kernfrage

Ein Annealing hat eine Starttemperatur und einen Abkühlplan. Lohnt es, sie einzustellen, statt einen Standard zu raten? Und wenn ja: Lohnt ein aufwendigeres Verfahren zum Einstellen (Racing), oder zählt eher, wie die Kandidaten angelegt und die Läufe verteilt werden? Alle Strategien bekommen dasselbe Budget von 1 000 Läufen zu je 3 000 Auswertungen und werden auf getrennten Testinstanzen mit frischen Läufen gemessen.

**Kurzfassung der Messung (Einzelheiten und Voraussetzungen unten):** Gitter, Zufallssuche und Racing schlagen die geratene Standardeinstellung in 4, 5 und 6 von 6 Bedingungen (zwei unabhängige Wiederholungen der Messung mit neuen Zufalls-Seeds: 4, 6 und 5 sowie 5, 5 und 4; die Reihenfolge der drei Strategien ist nicht stabil, jede schlägt den Standard in mindestens 4 von 6 Bedingungen). Racing schlägt die Zufallssuche in 1 von 6 Bedingungen und verbraucht im Mittel 76 bis 98 % des Budgets (diese 1 liegt an der Nachweisgrenze: in den zwei Wiederholungen waren es 0 von 6). Ein grobes 30-Zellen-Gitter mit mehreren Läufen je Zelle schlägt die Zufallssuche bei 3 und 6 Konfigurationsinstanzen (−0,37 und −0,23 Punkte), bei 12 ist kein Unterschied festgestellt (−0,04), die Differenz liegt dort an der Regelgrenze (in den zwei Wiederholungen −0,13 und −0,10). Ein fester guter Wert aus einem Vorversuch schlägt die drei Suchen in 15 von 18 Vergleichen. Es wird **kein Konfigurator-Ranking** behauptet, und welche Strategie man wählen soll, ist damit **nicht gesichert**: die Aussagen gelten für diesen Aufbau.

## Befunde und Korrekturen gegenüber Plan und Vormessung

Die Vormessung nutzte einen anderen Zufallsgenerator, andere Instanzen (Koordinaten im Einheitsquadrat, geclusterte Familie mit 3 bis 6 Zentren) und eine eigene Annealing-Fassung. Die Demo nutzt die gemeinsame Basis der Reihe (ganzzahlige Koordinaten, `esl_basis.py`) und SplitMix64; jede Zahl ist neu gemessen. Was sich verschoben oder gedreht hat:

| Aussage des Plans | Messung der Demo | Einordnung |
|---|---|---|
| Titel „Einstellen lohnt; Racing schlägt die Zufallssuche nicht“ (0 von 6 Bedingungen) | Racing schlägt die Zufallssuche in 1 von 6 Bedingungen (einheitlich, m = 50: −0,19 Punkte); bei m = 12 schlägt umgekehrt die Zufallssuche Racing (−0,13, 100 Wiederholungen) | **Befund an der Nachweisgrenze, Titel geändert.** Hauptmessung 1 von 6, in zwei unabhängigen Wiederholungen mit neuen Zufalls-Seeds 0 von 6; der Planbefund „kein Vorsprung von Racing“ ist damit nicht widerlegt. Die Zählung steht im Text. |
| Gitter / Zufallssuche / Racing schlagen den Standard in 5 / 4 / 5 von 6 | 4 / 5 / 6 von 6 | gleiche Richtung, andere Verteilung (in zwei Wiederholungen 4 / 6 / 5 und 5 / 5 / 4: die Verteilung ist nicht stabil) |
| Grobes Gitter gegen Zufallssuche: m = 3 und 6 gesichert (−0,26 und −0,36), m = 12 „nicht in beiden Umsetzungen gesichert“ (−0,23 gegen −0,105) | m = 3: −0,37, m = 6: −0,23 (beide nach der Regel), m = 12: −0,04 (kein Unterschied festgestellt) | m = 3 und 6 bestätigt; **m = 12 fällt auf die Seite der zweiten Umsetzung der Planung**, der Vorsprung ist dort nicht belegt (in zwei unabhängigen Wiederholungen −0,13 und −0,10: Grenzfall an der Regel) |
| Grobes Gitter gegen Racing: nicht gemessen | gemessen: das grobe Gitter schlägt Racing bei m = 3, 6 und 12 (−0,44, −0,28, −0,18) | Messlücke geschlossen (nur diese Racing-Fassung; bei m = 3 nutzt Racing nur die Hälfte des Budgets und kann nichts ausscheiden) |
| Mehr Läufe je Kandidat: Siegerfluch verschwindet, „die Testgüte wird dadurch nicht besser“ | Siegerfluch +3,27 → +1,47 → +0,78 (1, 5, 25 Läufe); mit 5 Läufen je Kandidat liegt die Testlücke 0,26 Punkte niedriger (Regel erfüllt), mit 25 Läufen ist kein Unterschied festgestellt | **teilweise gedreht:** der Siegerfluch schrumpft, verschwindet aber nicht, und welche Teilung des Budgets besser ist, ist offen (beide Fassungen liegen in drei Messungen 0,1 bis 0,26 Punkte unter der mit einem Lauf). Die Varianten sind andere als in der Vormessung (dort 3, 5, 8 Kandidaten). |
| Siegerfluch bei m = 50 „praktisch 0“ | +0,62 bis +0,98 Punkte | bleibt sichtbar |
| Siegerfluch des groben Gitters 0,2 bis 0,95 | +1,03 / +0,94 / +1,04 | am oberen Rand des Bandes |
| Landschaft Test-M: beste Zelle (0,3; 1) 3,27 %, Pilot-Wert 3,52 %, Standard 4,18 %, Median 4,51 %, 2 von 30 Zellen innerhalb 0,3 Punkte, 8 innerhalb 1,0 | (0,3; 1) 3,88 %, Pilot-Wert 4,20 %, Standard 4,59 %, Median 5,00 %, 1 von 30 und 11 von 30 | Form und Lage des Bandes gleich, alle Lücken rund 0,4 bis 0,7 Punkte höher (andere Instanzen); Schwellenzählungen sind rauschempfindlich (unabhängige Läufe: 13 statt 11 Zellen innerhalb 1,0 Punkt) |
| Abstand Standard zu guter Zone 0,7 bis 0,9 Punkte (zweite Umsetzung 0,8 bis 1,2) | Test-M 0,72 (Gegenprobe 0,98), Test-U 1,06 (Gegenprobe 1,18) | im Band der beiden Umsetzungen |
| Racing verbraucht 77 bis 97 %, kleinster Verbrauch 554 Läufe | 76 bis 98 %, kleinster Verbrauch 556 Läufe | die Spanne der Mittel bestätigt; der kleinste Verbrauch streut (in zwei Wiederholungen 519 und 458 Läufe) |
| Vielfalt: 18 von 18 Intervallen enthalten 0, Differenzen −0,10 bis +0,09 | 18 von 18, Differenzen −0,16 bis +0,18 | bestätigt, etwas breiter; in zwei Wiederholungen mit neuen Zufalls-Seeds 18 und 14 von 18 Intervallen mit 0, Differenzen bis etwa ±0,3 |
| Regel für das grobe Gitter gekürzt (nur Intervall über die Wiederholungen) | überall die volle Regel mit beiden Intervallen | strenger; je Testinstanz ist das Mittel über die Wiederholungen gespeichert |
| Konfigurationsinstanzen je Wiederholung frisch erzeugt (V4) bzw. Pool von 30 je Familie (grobes Gitter) | Pool von 90 je Familie, je Wiederholung 50 ohne Zurücklegen gezogen, die ersten m genutzt | Abweichung: frische Instanzen hätten je eine eigene Bezugslänge gebraucht |
| „Wenige Kandidaten, viele Läufe“ mit 3, 5, 8 Kandidaten, auch aus einem 4 × 4-Gitter | nur Zufallssuche mit 5 und 25 Läufen je Kandidat bei m = 5 (40 und 8 Kandidaten) | verkleinert, siehe 🚧 |
| Conover-Schwelle im Handbeispiel 4,535 | 4,536 (t(0,975; 12) · √(52/12) = 4,5356) | der Plan hat abgeschnitten statt gerundet |
| Experiment 2 mit Regler für die Lauflänge (nur falls vorgerechnet) | nicht vorgerechnet, kein Regler | siehe 🚧 |
| Maß „Abstand der Wahl zur besten Zelle“ je Strategie, Anteil der Wiederholungen über dem Standard | nicht ausgewiesen (dafür 90. Perzentil und „besser in k von n“) | verkleinert |

## Modell

**Verfahren.** Simulated Annealing für die Rundtour. Ein Lauf beginnt mit einer zufälligen Tour und schlägt in jedem der 2 999 Schritte einen 2-opt-Zug vor, gleichverteilt aus allen n(n − 3)/2 Zügen der vollen Nachbarschaft (keine Nachbarlisten). Verbesserungen werden angenommen, Verschlechterungen um Δ mit Wahrscheinlichkeit exp(−Δ/T). Gewertet wird die beste gesehene Tour.

**Zwei Parameter.** Starttemperatur T₀ = t0f · s mit der Skala s = mittlere Kantenlänge der Nächste-Nachbar-Tour der Instanz, und die Gesamtabkühlung c in Zehnerpotenzen: Schritt t hat die Temperatur T₀ · 10^(−c (t − 1)/2999). Suchraum: log₁₀ t0f zwischen −2 und 0,5 (t0f von 0,01 bis 3,16), c zwischen 0,5 und 6. Standard (geraten): (0,3; 3). Pilot-Wert: (1; 2), in der Planung an anderen Instanzen und mit dem 1,8-fachen Budget gewählt (30 Zellen × 12 Instanzen × 5 Läufe = 1 800 Läufe); er ist Vorwissen, kein Wettbewerber bei gleichem Budget.

**Zählweise (Voraussetzung aller Zahlen).** „Voll“ in der Definition der Reihe: Die Länge der Starttour zählt 1 Auswertung, jeder vorgeschlagene Zug zählt 1, ob er angenommen wird oder nicht; ein Lauf hat genau 3 000 Auswertungen. Ein Annealing durchsucht keine Nachbarschaft, eine Abstiegsregel und eine Zugreihenfolge gibt es hier nicht. Die Zählweisen selbst vergleicht `nachbarschaft-landschaft-demo`; diese Demo hat keinen Umschalter.

**Instanzen.** Drei Familien aus der gemeinsamen Basis (gleichverteilt, geclustert, Gitter mit Rauschen), 20 bis 40 Orte, ganzzahlige Koordinaten. Test-U: 30 gleichverteilte Instanzen; Test-M: je 10 aus den drei Familien. Konfigurationsinstanzen: ein getrennter Pool von 90 je Familie; je Wiederholung werden 50 ohne Zurücklegen gezogen und die ersten m genutzt („einheitlich“: nur gleichverteilte; „gemischt“: reihum durch die Familien).

**Lücke.** (Länge − beste bekannte Länge)/beste bekannte Länge in Prozent. Die beste bekannte Tour kommt aus einer iterierten Lokalsuche (2-opt, steilster Abstieg, Double-Bridge, 3 Starts mit je 300 Störungen) und ist **nicht als optimal bewiesen**; in den 230 400 Läufen der Landschaftsmessung hat kein Annealing-Lauf sie unterboten, und in den übrigen Teilen ist kein Mittel je Testinstanz negativ. **Testlücke** = mittlere Lücke der gewählten Einstellung über 30 Testinstanzen × 10 neue Läufe. **Auswahllücke** = mittlere Lücke der gewählten Einstellung auf den Konfigurationsinstanzen (optimistisch, weil sie das Minimum der Auswahl ist). **Siegerfluch** = Testlücke minus Auswahllücke. Der Abstand einer Einstellung zur besten Zelle der Testlandschaft ist ein **Bedauern** (Mehrkosten im Rückblick gegen die beste Einstellung, hier in Prozentpunkten der Lücke); für die beste Zelle selbst ist er optimistisch, weil sie auf denselben Testinstanzen gewählt ist.

Formeln und Symboltabelle stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Strategie | Anlage | Läufe |
|---|---|---|
| Gitter g × g | g = ⌊√(1000/m)⌋ Stufen je Achse über den ganzen Suchraum, ein Lauf je Zelle und Instanz | m = 5 / 20 / 50: 196 / 49 / 16 Zellen, 980 / 980 / 800 Läufe |
| Zufallssuche | ⌊1000/m⌋ gleichverteilte Kandidaten, ein Lauf je Kandidat und Instanz | m = 5 / 20 / 50: 200 / 50 / 20 Kandidaten, je 1 000 Läufe; m = 3 / 6 / 12: 333 / 166 / 83 Kandidaten, 999 / 996 / 996 Läufe |
| Racing | min(2⌊1000/m⌋, ⌊1000/6⌋) Anfangskandidaten (166 / 100 / 40 für m = 5 / 20 / 50); Instanz für Instanz ein Lauf je Überlebendem, ab der dritten Instanz Friedman-Test (5 %) und Conover-Nachtest gegen den Besten; Ende bei höchstens 3 Überlebenden | höchstens 1 000 |
| Grobes Gitter, mehrere Läufe | 30 feste Zellen (t0f 0,01; 0,03; 0,1; 0,3; 1; 3 mal c 1; 2; 3; 4; 6), ρ = ⌊1000/(30 m)⌋ Läufe je Zelle und Instanz | m = 3 / 6 / 12: ρ = 11 / 5 / 2, 990 / 900 / 720 Läufe |
| Zufallssuche in der Box | wie Zufallssuche, aber nur im Bereich des groben Gitters (t0f 0,01 bis 3, c 1 bis 6) | wie Zufallssuche |
| Zufallssuche mit r Läufen je Kandidat | ⌊1000/(5 r)⌋ Kandidaten bei m = 5: 40 (r = 5) und 8 (r = 25) | je 1 000 |

Racing ist eine eigene vereinfachte **Einrunden-Fassung** des F-Race-Prinzips nach Birattari u. a. (2002), **nicht irace**. Jede Strategie wählt die kleinste mittlere Lücke (Gleichstand: kleinere Kandidatennummer). **Jede Strategie wird mit frischen Testläufen bewertet**, gleich viele je Testinstanz; kein Testwert kommt aus einer einmal gerechneten Tabelle.

**Zähleinheit der Vergleiche:** die Wiederholung (Konfigurationsinstanzen, Kandidaten und alle Läufe neu), 50 je Bedingung bei m = 5, 20, 50 und 100 bei m = 3, 6, 12; die Testinstanzen sind fest. **Regel „A schlägt B“:** mittlere gepaarte Differenz der Testlücke höchstens −0,10 Prozentpunkte, und die 95-%-Bootstrap-Intervalle des Mittels über die Wiederholungen und über die Testinstanzen liegen beide ganz unter 0; sonst „kein Unterschied festgestellt“ (das heißt nicht „gleichwertig“). Die Vergleiche sind nicht für Mehrfachtests korrigiert.

Die Messreihe hat 3 349 627 Annealing-Läufe (rund 10 Milliarden Auswertungen) und ist in `data/esl_studie.json` eingefroren; `tools/esl_make_studie.py` rechnet sie in Teilen (rund 37 Minuten Rechenzeit auf dem Baurechner, Messung dieser README) und prüft mit `--check` eine Stichprobe.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen gelten für dieses Modell bei diesen Parametern: Annealing mit zwei Parametern, erfundene Rundtouren mit 20 bis 40 Orten, 3 000 Auswertungen je Lauf, Budget 1 000 Läufe, Zählweise voll, eigene Umsetzungen, Zähleinheit Wiederholung, feste Testinstanzen. „Bedingungen“ sind die sechs Kombinationen aus m = 5, 20, 50 und einheitlichen oder gemischten Konfigurationsinstanzen; einheitlich konfiguriert wird auf Test-U gemessen, gemischt auf Test-M.

<!-- BEFUNDE:ANFANG (erzeugt von tools/esl_befunde.py, nicht von Hand ändern) -->

| Frage | Befund | Test |
|---|---|---|
| Lohnt Einstellen gegenüber der geratenen Standardeinstellung? | Gitter / Zufallssuche / Racing schlagen den Standard in 4 / 5 / 6 von 6 Bedingungen, der Standard sie in 0 / 0 / 0. Standard im Mittel über 50 Wiederholungen: 4,66 % (Test-M), 5,13 % (Test-U). Zwei unabhängige Wiederholungen der ganzen Messung mit neuen Zufalls-Seeds ergaben 4 / 6 / 5 und 5 / 5 / 4 von 6; der Standard schlug nie. Die Reihenfolge der drei Zahlen ist nicht stabil, jede der drei Strategien schlägt den Standard in mindestens 4 von 6 Bedingungen. | `test_strategien_gegen_standard` |
| Wie weit liegt die gute Zone vom Standard entfernt? | Grobes Raster, Test-M: beste Zelle (0,3; 1) 3,88 %, Standard 4,59 %, Abstand 0,72 Punkte (Gegenprobe: 0,98); Test-U: (0,3; 1) 3,91 % gegen 4,96 %, Abstand 1,06 (Gegenprobe: 1,18). | `test_landschaft` |
| Schlägt eine Suche mit 1 000 Läufen einen festen guten Wert? | Gitter / Zufallssuche / Racing schlagen den Pilot-Wert (1; 2) in 0 / 0 / 0 von 6 Bedingungen; er schlägt sie in 6 / 5 / 4 (zusammen 15 von 18). Pilot-Wert: 4,17 % (Test-M), 4,24 % (Test-U). Der Wert stammt aus einem Vorversuch der Planung mit anderen Instanzen und dem 1,8-fachen Budget: Vorwissen, kein Wettbewerber bei gleichem Budget. | `test_strategien_gegen_pilot` |
| Schlägt Racing die Zufallssuche? | In 1 von 6 Bedingungen (umgekehrt 0); das liegt an der Nachweisgrenze, in zwei unabhängigen Wiederholungen der Messung mit neuen Zufalls-Seeds waren es 0 von 6. Racing verbraucht im Mittel 76 bis 98 % der 1 000 Läufe, kleinster Verbrauch einer Wiederholung 556 Läufe (in den zwei Wiederholungen 519 und 458; als Einzelwert nicht scharf zu lesen). In den drei Bedingungen m = 3, 6, 12 (100 Wiederholungen, dort verbraucht Racing bei m = 3 nur 498 Läufe): Racing schlägt die Zufallssuche in 0 von 3, die Zufallssuche Racing in 1 von 3 (die Stelle wechselt zwischen den Messungen: m = 12 in der Hauptmessung, m = 3 in einer Wiederholung, keine in der anderen). Bei m = 3 hat Racing nur 3 Konfigurationsinstanzen, prüft erstmals nach der dritten und kann nichts ausscheiden. | `test_racing_gegen_zufall` |
| Und das Gitter g × g? | Racing schlägt das Gitter in 2 von 6, die Zufallssuche schlägt es in 2 von 6 Bedingungen; das Gitter schlägt Racing in 0 und die Zufallssuche in 0. Bei m = 50 hat es nur 16 Zellen. Das „in 0“ für die Gegenrichtung wiederholt sich nur zum Teil: in zwei unabhängigen Wiederholungen schlägt das Gitter Racing und die Zufallssuche in 0 bis 1 von 6 Bedingungen. | `test_gitter_bei_vielen_instanzen` |
| Grobes Gitter mit mehreren Läufen gegen Zufallssuche (gleiches Budget, Test-M, 100 Wiederholungen)? | m = 3: −0,37 [−0,49; −0,25], besser in 72 von 100, Gitter schlägt Zufall; m = 6: −0,23 [−0,34; −0,13], besser in 68 von 100, Gitter schlägt Zufall; m = 12: −0,04 [−0,16; +0,07], besser in 53 von 100, kein Unterschied festgestellt. | `test_grobes_gitter_gegen_zufall` |
| Grobes Gitter gegen Racing (im Plan nicht gemessen)? | m = 3: −0,44 [−0,56; −0,32], Gitter schlägt Racing; m = 6: −0,28 [−0,40; −0,16], Gitter schlägt Racing; m = 12: −0,18 [−0,29; −0,07], Gitter schlägt Racing. Bei m = 3 nutzt Racing nur die Hälfte des Budgets und kann nichts ausscheiden. | `test_grobes_gitter_gegen_racing` |
| Erklärt die Box des groben Gitters seinen Vorsprung? | Zufallssuche in der Box minus Zufallssuche im ganzen Suchraum: m = 3: +0,07 [−0,04; +0,18]; m = 6: +0,03 [−0,08; +0,15]; m = 12: +0,13 [+0,01; +0,24]. Die Box-Fassung schlägt die im ganzen Raum in 0 von 3 Bedingungen. | `test_box_allein` |
| Wie viel Rauschen steckt in der Auswahl (Siegerfluch = Testlücke minus Auswahllücke)? | Ein Lauf je Kandidat und Instanz (Gitter, Zufallssuche, Racing): +3,15 bis +3,57 Punkte bei m = 5, +0,62 bis +0,98 bei m = 50. Grobes Gitter bei m = 3 / 6 / 12: +1,03 / +0,94 / +1,04; Zufallssuche dort: +3,88 / +2,75 / +1,81. | `test_siegerfluch` |
| Helfen mehr Läufe je Kandidat (m = 5, gemischt)? | Zufallssuche mit 200 × 1 / 40 × 5 / 8 × 25 (Kandidaten × Läufe je Instanz): Siegerfluch +3,27 / +1,47 / +0,78, Testlücke 4,62 / 4,36 / 4,48 %. Gegen einen Lauf je Kandidat: 5 Läufe −0,26 [−0,41; −0,11] (5 Läufe schlägt 1 Lauf), 25 Läufe −0,14 [−0,29; +0,01] (kein Unterschied festgestellt). Beide Fassungen liegen in der Hauptmessung und in zwei unabhängigen Wiederholungen mit neuen Zufalls-Seeds im Mittel 0,1 bis 0,26 Punkte unter der Fassung mit einem Lauf; ob 5 oder 25 Läufe je Kandidat besser sind, ist nicht entschieden (die Regel war in der Hauptmessung nur für 5, in einer Wiederholung nur für 25 erfüllt). | `test_mehr_laeufe_je_kandidat` |
| Mehr Konfigurationsinstanzen (m = 5 → 50)? | Änderung der mittleren Testlücke: Gitter g × g +0,16 (einheitlich) und +0,01 (gemischt); Zufallssuche −0,36 (einheitlich) und −0,33 (gemischt); Racing −0,64 (einheitlich) und −0,28 (gemischt) Punkte. Die Zahlen sind Mittel von 50 Wiederholungen ohne Intervall; das Vorzeichenmuster wiederholt sich in zwei unabhängigen Wiederholungen, die Einzelwerte schwanken um bis zu 0,2 Punkte (als Band: Gitter etwa −0,2 bis +0,2, Zufallssuche etwa −0,25 bis −0,45, Racing etwa −0,3 bis −0,65). | `test_zahl_der_konfigurationsinstanzen` |
| Vielfalt der Konfigurationsinstanzen (gemischt gegen einheitlich, gleiche Testmenge)? | 18 von 18 Intervallen enthalten 0; Differenzen zwischen −0,16 und +0,18 Punkten. In zwei unabhängigen Wiederholungen mit neuen Zufalls-Seeds waren es 18 und 14 von 18 (Differenzen bis etwa ±0,3 Punkte); die Zahlen 18 von 18 und ±0,18 sind keine scharfen Werte. | `test_vielfalt` |
| Wie breit ist die gute Zone? | Test-M: 1 von 30 Zellen innerhalb 0,3 Punkte der besten, 11 innerhalb 1,0 Punkt; feines Raster: 2 und 29 von 144. Zählungen an festen Schwellen sind bei Zellenmitteln mit einem Standardfehler von 0,09 bis 0,12 Punkten rauschempfindlich: unabhängige Läufe ergaben für Test-M 13 statt 11 und für Test-U 8 statt 4 von 30 Zellen innerhalb 1,0 Punkt; die Lage der besten Zelle und das Band sind stabil. Schlechteste Zelle (3; 1): 20,5 %. | `test_landschaft` |
| Wie genau ist ein Zellenmittel? | Mittel aus 300 Läufen (30 Testinstanzen × 10): Standardabweichung über 100 Wiederholungen 0,19 (Standard, Test-M), 0,16 (Pilot-Wert, Test-M), 0,20 und 0,19 (Test-U). | `test_aufloesung` |

<!-- BEFUNDE:ENDE -->

### Messwerte im Einzelnen

<!-- MESSWERTE:ANFANG (erzeugt von tools/esl_befunde.py, nicht von Hand ändern) -->

**Tabelle 1: Landschaft der Einstellungen** (mittlere Testlücke in %, grobes Raster: 30 Zellen × 30 Testinstanzen × 40 Läufe; feines Raster: 144 Felder × 30 × 10 Läufe; Gegenprobe: grobes Raster mit anderen Zufalls-Seeds).

| Testmenge | beste Zelle | Pilot-Wert (1; 2) | Standard (0,3; 3) | Median | schlechteste Zelle | innerhalb 0,3 Punkte | innerhalb 1,0 Punkt |
|---|---|---|---|---|---|---|---|
| Test-M | (0,3; 1): 3,88 | 4,20 | 4,59 | 5,00 | (3; 1): 20,53 | 1 von 30 | 11 von 30 |
| Test-M, Gegenprobe | (0,3; 1): 3,92 | 4,28 | 4,90 | 5,01 | (3; 1): 20,53 | 1 von 30 | 12 von 30 |
| Test-U | (0,3; 1): 3,91 | 4,40 | 4,96 | 5,40 | (3; 1): 20,17 | 1 von 30 | 4 von 30 |
| Test-U, Gegenprobe | (0,3; 1): 3,98 | 4,28 | 5,16 | 5,48 | (3; 1): 20,43 | 1 von 30 | 5 von 30 |

**Tabelle 2: feines Raster und Auflösung** (bestes Feld auf den Testinstanzen selbst gewählt, also optimistisch; Auflösung = Standardabweichung eines Mittels aus 300 Läufen über 100 Wiederholungen mit neuen Zufalls-Seeds).

| Testmenge | bestes Feld | Median | schlechtestes Feld | innerhalb 0,3 Punkte | innerhalb 1,0 Punkt | Auflösung Standard | Auflösung Pilot-Wert |
|---|---|---|---|---|---|---|---|
| Test-M | (0,39; 1): 3,56 | 4,94 | 57,8 | 2 von 144 | 29 von 144 | 0,19 | 0,16 |
| Test-U | (0,231; 0,5): 3,66 | 5,43 | 68,2 | 3 von 144 | 19 von 144 | 0,20 | 0,19 |

**Tabelle 3: Strategien bei gleichem Budget** (Testlücke in %, Mittel ± Standardabweichung über die Wiederholungen; einheitlich konfiguriert auf Test-U, gemischt auf Test-M; frische Testläufe für jede Strategie; „Test minus Auswahl“ = Siegerfluch).

| Konfigurationsinstanzen | Strategie | Wiederholungen | Kandidaten | verbrauchte Läufe: Mittel (kleinster bis größter) | Testlücke | 90. Perzentil | Auswahllücke | Test minus Auswahl |
|---|---|---|---|---|---|---|---|---|
| einheitlich (U), m = 5 | Gitter g × g | 50 | 196 | 980 (980 bis 980) | 4,81 ± 0,65 | 5,64 | 1,32 | +3,48 |
| einheitlich (U), m = 5 | Zufallssuche | 50 | 200 | 1000 (1000 bis 1000) | 4,86 ± 0,58 | 5,58 | 1,31 | +3,55 |
| einheitlich (U), m = 5 | Racing | 50 | 166 | 768 (638 bis 830) | 4,94 ± 0,58 | 5,70 | 1,38 | +3,57 |
| einheitlich (U), m = 5 | Standard (0,3; 3) | 50 | – | – | 5,13 ± 0,19 | 5,35 | – | – |
| einheitlich (U), m = 5 | Pilot-Wert (1; 2) | 50 | – | – | 4,24 ± 0,21 | 4,52 | – | – |
| einheitlich (U), m = 20 | Gitter g × g | 50 | 49 | 980 (980 bis 980) | 4,59 ± 0,62 | 5,43 | 3,04 | +1,55 |
| einheitlich (U), m = 20 | Zufallssuche | 50 | 50 | 1000 (1000 bis 1000) | 4,65 ± 0,64 | 5,65 | 2,74 | +1,91 |
| einheitlich (U), m = 20 | Racing | 50 | 100 | 983 (941 bis 1000) | 4,66 ± 0,63 | 5,54 | 2,46 | +2,20 |
| einheitlich (U), m = 20 | Standard (0,3; 3) | 50 | – | – | 5,13 ± 0,19 | 5,35 | – | – |
| einheitlich (U), m = 20 | Pilot-Wert (1; 2) | 50 | – | – | 4,24 ± 0,21 | 4,52 | – | – |
| einheitlich (U), m = 50 | Gitter g × g | 50 | 16 | 800 (800 bis 800) | 4,97 ± 0,35 | 5,40 | 4,00 | +0,96 |
| einheitlich (U), m = 50 | Zufallssuche | 50 | 20 | 1000 (1000 bis 1000) | 4,50 ± 0,47 | 4,98 | 3,64 | +0,86 |
| einheitlich (U), m = 50 | Racing | 50 | 40 | 951 (556 bis 1000) | 4,30 ± 0,51 | 4,92 | 3,32 | +0,98 |
| einheitlich (U), m = 50 | Standard (0,3; 3) | 50 | – | – | 5,13 ± 0,19 | 5,35 | – | – |
| einheitlich (U), m = 50 | Pilot-Wert (1; 2) | 50 | – | – | 4,24 ± 0,21 | 4,52 | – | – |
| gemischt (M), m = 5 | Gitter g × g | 50 | 196 | 980 (980 bis 980) | 4,61 ± 0,44 | 5,13 | 1,33 | +3,28 |
| gemischt (M), m = 5 | Zufallssuche | 50 | 200 | 1000 (1000 bis 1000) | 4,62 ± 0,44 | 5,16 | 1,35 | +3,27 |
| gemischt (M), m = 5 | Racing | 50 | 166 | 755 (638 bis 830) | 4,52 ± 0,44 | 5,09 | 1,37 | +3,15 |
| gemischt (M), m = 5 | Zufallssuche, 5 Läufe je Kandidat | 50 | 40 | 1000 (1000 bis 1000) | 4,36 ± 0,35 | 4,79 | 2,89 | +1,47 |
| gemischt (M), m = 5 | Zufallssuche, 25 Läufe je Kandidat | 50 | 8 | 1000 (1000 bis 1000) | 4,48 ± 0,39 | 5,07 | 3,70 | +0,78 |
| gemischt (M), m = 5 | Standard (0,3; 3) | 50 | – | – | 4,66 ± 0,18 | 4,91 | – | – |
| gemischt (M), m = 5 | Pilot-Wert (1; 2) | 50 | – | – | 4,17 ± 0,16 | 4,38 | – | – |
| gemischt (M), m = 20 | Gitter g × g | 50 | 49 | 980 (980 bis 980) | 4,36 ± 0,47 | 5,14 | 2,99 | +1,36 |
| gemischt (M), m = 20 | Zufallssuche | 50 | 50 | 1000 (1000 bis 1000) | 4,37 ± 0,45 | 4,98 | 2,96 | +1,41 |
| gemischt (M), m = 20 | Racing | 50 | 100 | 976 (912 bis 1000) | 4,39 ± 0,49 | 5,13 | 2,57 | +1,82 |
| gemischt (M), m = 20 | Standard (0,3; 3) | 50 | – | – | 4,66 ± 0,18 | 4,91 | – | – |
| gemischt (M), m = 20 | Pilot-Wert (1; 2) | 50 | – | – | 4,17 ± 0,16 | 4,38 | – | – |
| gemischt (M), m = 50 | Gitter g × g | 50 | 16 | 800 (800 bis 800) | 4,63 ± 0,36 | 5,21 | 3,85 | +0,78 |
| gemischt (M), m = 50 | Zufallssuche | 50 | 20 | 1000 (1000 bis 1000) | 4,29 ± 0,38 | 4,81 | 3,67 | +0,62 |
| gemischt (M), m = 50 | Racing | 50 | 40 | 980 (888 bis 1000) | 4,25 ± 0,35 | 4,69 | 3,32 | +0,93 |
| gemischt (M), m = 50 | Standard (0,3; 3) | 50 | – | – | 4,66 ± 0,18 | 4,91 | – | – |
| gemischt (M), m = 50 | Pilot-Wert (1; 2) | 50 | – | – | 4,17 ± 0,16 | 4,38 | – | – |
| gemischt (M), m = 3 | grobes Gitter, mehrere Läufe | 100 | 30 | 990 (990 bis 990) | 4,32 ± 0,48 | 5,00 | 3,29 | +1,03 |
| gemischt (M), m = 3 | Zufallssuche | 100 | 333 | 999 (999 bis 999) | 4,69 ± 0,44 | 5,16 | 0,81 | +3,88 |
| gemischt (M), m = 3 | Zufallssuche in der Box | 100 | 333 | 999 (999 bis 999) | 4,76 ± 0,34 | 5,17 | 0,75 | +4,01 |
| gemischt (M), m = 3 | Racing | 100 | 166 | 498 (498 bis 498) | 4,76 ± 0,42 | 5,24 | 0,97 | +3,79 |
| gemischt (M), m = 3 | Standard (0,3; 3) | 100 | – | – | 4,68 ± 0,19 | 4,91 | – | – |
| gemischt (M), m = 3 | Pilot-Wert (1; 2) | 100 | – | – | 4,21 ± 0,16 | 4,45 | – | – |
| gemischt (M), m = 6 | grobes Gitter, mehrere Läufe | 100 | 30 | 900 (900 bis 900) | 4,30 ± 0,43 | 4,96 | 3,36 | +0,94 |
| gemischt (M), m = 6 | Zufallssuche | 100 | 166 | 996 (996 bis 996) | 4,53 ± 0,43 | 5,16 | 1,78 | +2,75 |
| gemischt (M), m = 6 | Zufallssuche in der Box | 100 | 166 | 996 (996 bis 996) | 4,56 ± 0,41 | 5,14 | 1,78 | +2,78 |
| gemischt (M), m = 6 | Racing | 100 | 166 | 868 (711 bis 996) | 4,58 ± 0,44 | 5,16 | 1,82 | +2,76 |
| gemischt (M), m = 6 | Standard (0,3; 3) | 100 | – | – | 4,68 ± 0,19 | 4,91 | – | – |
| gemischt (M), m = 6 | Pilot-Wert (1; 2) | 100 | – | – | 4,21 ± 0,16 | 4,45 | – | – |
| gemischt (M), m = 12 | grobes Gitter, mehrere Läufe | 100 | 30 | 720 (720 bis 720) | 4,37 ± 0,45 | 5,03 | 3,34 | +1,04 |
| gemischt (M), m = 12 | Zufallssuche | 100 | 83 | 996 (996 bis 996) | 4,41 ± 0,42 | 5,01 | 2,60 | +1,81 |
| gemischt (M), m = 12 | Zufallssuche in der Box | 100 | 83 | 996 (996 bis 996) | 4,54 ± 0,44 | 5,07 | 2,62 | +1,92 |
| gemischt (M), m = 12 | Racing | 100 | 166 | 968 (890 bis 1000) | 4,55 ± 0,48 | 5,16 | 1,88 | +2,67 |
| gemischt (M), m = 12 | Standard (0,3; 3) | 100 | – | – | 4,68 ± 0,19 | 4,91 | – | – |
| gemischt (M), m = 12 | Pilot-Wert (1; 2) | 100 | – | – | 4,21 ± 0,16 | 4,45 | – | – |

**Tabelle 4: gepaarte Vergleiche nach der Regel** (A minus B in Prozentpunkten der Testlücke; 95-%-Bootstrap-Intervalle über die Wiederholungen und über die Testinstanzen; „schlägt“: Differenz höchstens −0,10 und beide Intervalle unter 0; ohne Korrektur für Mehrfachtests).

| Konfigurationsinstanzen | A | B | A minus B | 95 % über Wiederholungen | 95 % über Testinstanzen | A besser in | Urteil |
|---|---|---|---|---|---|---|---|
| einheitlich (U), m = 5 | Gitter g × g | Zufallssuche | −0,05 | [−0,31; +0,23] | [−0,12; +0,02] | 25 von 50 | kein Unterschied festgestellt |
| einheitlich (U), m = 5 | Gitter g × g | Racing | −0,14 | [−0,40; +0,13] | [−0,21; −0,07] | 29 von 50 | kein Unterschied festgestellt |
| einheitlich (U), m = 5 | Zufallssuche | Racing | −0,09 | [−0,31; +0,13] | [−0,18; +0,00] | 26 von 50 | kein Unterschied festgestellt |
| einheitlich (U), m = 5 | Gitter g × g | Standard (0,3; 3) | −0,32 | [−0,51; −0,14] | [−0,41; −0,22] | 32 von 50 | A schlägt B |
| einheitlich (U), m = 5 | Zufallssuche | Standard (0,3; 3) | −0,27 | [−0,45; −0,10] | [−0,35; −0,17] | 29 von 50 | A schlägt B |
| einheitlich (U), m = 5 | Racing | Standard (0,3; 3) | −0,18 | [−0,35; −0,01] | [−0,28; −0,07] | 29 von 50 | A schlägt B |
| einheitlich (U), m = 5 | Gitter g × g | Pilot-Wert (1; 2) | +0,57 | [+0,37; +0,77] | [+0,44; +0,69] | 12 von 50 | B schlägt A |
| einheitlich (U), m = 5 | Zufallssuche | Pilot-Wert (1; 2) | +0,62 | [+0,44; +0,79] | [+0,47; +0,76] | 9 von 50 | B schlägt A |
| einheitlich (U), m = 5 | Racing | Pilot-Wert (1; 2) | +0,70 | [+0,55; +0,86] | [+0,55; +0,85] | 5 von 50 | B schlägt A |
| einheitlich (U), m = 20 | Gitter g × g | Zufallssuche | −0,06 | [−0,28; +0,15] | [−0,14; +0,02] | 25 von 50 | kein Unterschied festgestellt |
| einheitlich (U), m = 20 | Gitter g × g | Racing | −0,07 | [−0,31; +0,18] | [−0,15; +0,01] | 26 von 50 | kein Unterschied festgestellt |
| einheitlich (U), m = 20 | Zufallssuche | Racing | −0,01 | [−0,23; +0,22] | [−0,09; +0,07] | 26 von 50 | kein Unterschied festgestellt |
| einheitlich (U), m = 20 | Gitter g × g | Standard (0,3; 3) | −0,54 | [−0,71; −0,36] | [−0,68; −0,38] | 39 von 50 | A schlägt B |
| einheitlich (U), m = 20 | Zufallssuche | Standard (0,3; 3) | −0,47 | [−0,64; −0,31] | [−0,61; −0,33] | 38 von 50 | A schlägt B |
| einheitlich (U), m = 20 | Racing | Standard (0,3; 3) | −0,47 | [−0,65; −0,30] | [−0,57; −0,35] | 37 von 50 | A schlägt B |
| einheitlich (U), m = 20 | Gitter g × g | Pilot-Wert (1; 2) | +0,35 | [+0,18; +0,53] | [+0,28; +0,41] | 20 von 50 | B schlägt A |
| einheitlich (U), m = 20 | Zufallssuche | Pilot-Wert (1; 2) | +0,41 | [+0,23; +0,60] | [+0,30; +0,50] | 16 von 50 | B schlägt A |
| einheitlich (U), m = 20 | Racing | Pilot-Wert (1; 2) | +0,42 | [+0,22; +0,62] | [+0,31; +0,53] | 16 von 50 | B schlägt A |
| einheitlich (U), m = 50 | Gitter g × g | Zufallssuche | +0,47 | [+0,32; +0,62] | [+0,37; +0,56] | 9 von 50 | B schlägt A |
| einheitlich (U), m = 50 | Gitter g × g | Racing | +0,66 | [+0,49; +0,85] | [+0,58; +0,75] | 7 von 50 | B schlägt A |
| einheitlich (U), m = 50 | Zufallssuche | Racing | +0,19 | [+0,02; +0,37] | [+0,12; +0,27] | 17 von 50 | B schlägt A |
| einheitlich (U), m = 50 | Gitter g × g | Standard (0,3; 3) | −0,16 | [−0,26; −0,06] | [−0,28; −0,01] | 32 von 50 | A schlägt B |
| einheitlich (U), m = 50 | Zufallssuche | Standard (0,3; 3) | −0,63 | [−0,77; −0,49] | [−0,76; −0,49] | 43 von 50 | A schlägt B |
| einheitlich (U), m = 50 | Racing | Standard (0,3; 3) | −0,82 | [−0,99; −0,67] | [−0,97; −0,66] | 47 von 50 | A schlägt B |
| einheitlich (U), m = 50 | Gitter g × g | Pilot-Wert (1; 2) | +0,73 | [+0,63; +0,84] | [+0,63; +0,83] | 2 von 50 | B schlägt A |
| einheitlich (U), m = 50 | Zufallssuche | Pilot-Wert (1; 2) | +0,26 | [+0,12; +0,40] | [+0,15; +0,36] | 16 von 50 | B schlägt A |
| einheitlich (U), m = 50 | Racing | Pilot-Wert (1; 2) | +0,06 | [−0,09; +0,22] | [−0,02; +0,15] | 24 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 5 | Gitter g × g | Zufallssuche | −0,00 | [−0,18; +0,17] | [−0,07; +0,06] | 26 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 5 | Gitter g × g | Racing | +0,09 | [−0,08; +0,26] | [+0,04; +0,15] | 22 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 5 | Zufallssuche | Racing | +0,09 | [−0,08; +0,28] | [+0,03; +0,16] | 22 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 5 | Gitter g × g | Standard (0,3; 3) | −0,05 | [−0,17; +0,09] | [−0,15; +0,02] | 25 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 5 | Zufallssuche | Standard (0,3; 3) | −0,04 | [−0,18; +0,09] | [−0,12; −0,01] | 26 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 5 | Racing | Standard (0,3; 3) | −0,14 | [−0,27; −0,00] | [−0,24; −0,08] | 31 von 50 | A schlägt B |
| gemischt (M), m = 5 | Gitter g × g | Pilot-Wert (1; 2) | +0,44 | [+0,31; +0,58] | [+0,23; +0,59] | 10 von 50 | B schlägt A |
| gemischt (M), m = 5 | Zufallssuche | Pilot-Wert (1; 2) | +0,44 | [+0,30; +0,59] | [+0,23; +0,59] | 11 von 50 | B schlägt A |
| gemischt (M), m = 5 | Racing | Pilot-Wert (1; 2) | +0,35 | [+0,22; +0,48] | [+0,15; +0,48] | 15 von 50 | B schlägt A |
| gemischt (M), m = 20 | Gitter g × g | Zufallssuche | −0,02 | [−0,19; +0,15] | [−0,08; +0,05] | 26 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 20 | Gitter g × g | Racing | −0,03 | [−0,24; +0,15] | [−0,11; +0,04] | 25 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 20 | Zufallssuche | Racing | −0,02 | [−0,20; +0,16] | [−0,08; +0,04] | 27 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 20 | Gitter g × g | Standard (0,3; 3) | −0,30 | [−0,44; −0,17] | [−0,42; −0,22] | 36 von 50 | A schlägt B |
| gemischt (M), m = 20 | Zufallssuche | Standard (0,3; 3) | −0,29 | [−0,42; −0,15] | [−0,43; −0,18] | 36 von 50 | A schlägt B |
| gemischt (M), m = 20 | Racing | Standard (0,3; 3) | −0,27 | [−0,42; −0,12] | [−0,41; −0,17] | 33 von 50 | A schlägt B |
| gemischt (M), m = 20 | Gitter g × g | Pilot-Wert (1; 2) | +0,18 | [+0,06; +0,31] | [+0,01; +0,30] | 24 von 50 | B schlägt A |
| gemischt (M), m = 20 | Zufallssuche | Pilot-Wert (1; 2) | +0,20 | [+0,07; +0,34] | [+0,05; +0,27] | 22 von 50 | B schlägt A |
| gemischt (M), m = 20 | Racing | Pilot-Wert (1; 2) | +0,22 | [+0,09; +0,36] | [+0,05; +0,31] | 22 von 50 | B schlägt A |
| gemischt (M), m = 50 | Gitter g × g | Zufallssuche | +0,34 | [+0,20; +0,48] | [+0,19; +0,48] | 10 von 50 | B schlägt A |
| gemischt (M), m = 50 | Gitter g × g | Racing | +0,38 | [+0,23; +0,53] | [+0,24; +0,53] | 11 von 50 | B schlägt A |
| gemischt (M), m = 50 | Zufallssuche | Racing | +0,04 | [−0,09; +0,17] | [−0,02; +0,11] | 23 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 50 | Gitter g × g | Standard (0,3; 3) | −0,03 | [−0,14; +0,08] | [−0,11; −0,01] | 30 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 50 | Zufallssuche | Standard (0,3; 3) | −0,37 | [−0,48; −0,27] | [−0,55; −0,23] | 40 von 50 | A schlägt B |
| gemischt (M), m = 50 | Racing | Standard (0,3; 3) | −0,42 | [−0,52; −0,30] | [−0,59; −0,28] | 42 von 50 | A schlägt B |
| gemischt (M), m = 50 | Gitter g × g | Pilot-Wert (1; 2) | +0,45 | [+0,35; +0,56] | [+0,22; +0,62] | 6 von 50 | B schlägt A |
| gemischt (M), m = 50 | Zufallssuche | Pilot-Wert (1; 2) | +0,11 | [−0,00; +0,23] | [−0,03; +0,18] | 21 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 50 | Racing | Pilot-Wert (1; 2) | +0,07 | [−0,02; +0,17] | [−0,07; +0,14] | 20 von 50 | kein Unterschied festgestellt |
| gemischt (M), m = 3 | grobes Gitter, mehrere Läufe | Zufallssuche | −0,37 | [−0,49; −0,25] | [−0,48; −0,26] | 72 von 100 | A schlägt B |
| gemischt (M), m = 3 | grobes Gitter, mehrere Läufe | Zufallssuche in der Box | −0,44 | [−0,55; −0,32] | [−0,56; −0,31] | 79 von 100 | A schlägt B |
| gemischt (M), m = 3 | grobes Gitter, mehrere Läufe | Racing | −0,44 | [−0,56; −0,32] | [−0,56; −0,32] | 74 von 100 | A schlägt B |
| gemischt (M), m = 3 | Zufallssuche | Zufallssuche in der Box | −0,07 | [−0,18; +0,04] | [−0,12; −0,02] | 51 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 3 | Zufallssuche | Racing | −0,07 | [−0,18; +0,04] | [−0,12; −0,02] | 56 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 3 | Zufallssuche in der Box | Racing | −0,00 | [−0,10; +0,10] | [−0,05; +0,05] | 47 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 3 | grobes Gitter, mehrere Läufe | Standard (0,3; 3) | −0,36 | [−0,46; −0,27] | [−0,48; −0,24] | 75 von 100 | A schlägt B |
| gemischt (M), m = 3 | Zufallssuche | Standard (0,3; 3) | +0,01 | [−0,08; +0,10] | [−0,04; +0,06] | 45 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 3 | Zufallssuche in der Box | Standard (0,3; 3) | +0,08 | [+0,00; +0,16] | [+0,02; +0,14] | 40 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 3 | Racing | Standard (0,3; 3) | +0,08 | [−0,00; +0,16] | [+0,03; +0,13] | 40 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 3 | grobes Gitter, mehrere Läufe | Pilot-Wert (1; 2) | +0,12 | [+0,02; +0,21] | [+0,01; +0,22] | 47 von 100 | B schlägt A |
| gemischt (M), m = 3 | Zufallssuche | Pilot-Wert (1; 2) | +0,49 | [+0,39; +0,57] | [+0,28; +0,69] | 21 von 100 | B schlägt A |
| gemischt (M), m = 3 | Zufallssuche in der Box | Pilot-Wert (1; 2) | +0,56 | [+0,48; +0,63] | [+0,34; +0,77] | 9 von 100 | B schlägt A |
| gemischt (M), m = 3 | Racing | Pilot-Wert (1; 2) | +0,56 | [+0,47; +0,64] | [+0,34; +0,77] | 12 von 100 | B schlägt A |
| gemischt (M), m = 6 | grobes Gitter, mehrere Läufe | Zufallssuche | −0,23 | [−0,34; −0,13] | [−0,30; −0,18] | 68 von 100 | A schlägt B |
| gemischt (M), m = 6 | grobes Gitter, mehrere Läufe | Zufallssuche in der Box | −0,27 | [−0,38; −0,16] | [−0,35; −0,19] | 69 von 100 | A schlägt B |
| gemischt (M), m = 6 | grobes Gitter, mehrere Läufe | Racing | −0,28 | [−0,40; −0,16] | [−0,36; −0,21] | 64 von 100 | A schlägt B |
| gemischt (M), m = 6 | Zufallssuche | Zufallssuche in der Box | −0,03 | [−0,15; +0,08] | [−0,09; +0,02] | 52 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 6 | Zufallssuche | Racing | −0,05 | [−0,16; +0,07] | [−0,10; −0,00] | 57 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 6 | Zufallssuche in der Box | Racing | −0,02 | [−0,13; +0,10] | [−0,06; +0,03] | 54 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 6 | grobes Gitter, mehrere Läufe | Standard (0,3; 3) | −0,38 | [−0,48; −0,29] | [−0,51; −0,26] | 76 von 100 | A schlägt B |
| gemischt (M), m = 6 | Zufallssuche | Standard (0,3; 3) | −0,15 | [−0,25; −0,06] | [−0,24; −0,05] | 55 von 100 | A schlägt B |
| gemischt (M), m = 6 | Zufallssuche in der Box | Standard (0,3; 3) | −0,12 | [−0,21; −0,02] | [−0,19; −0,04] | 61 von 100 | A schlägt B |
| gemischt (M), m = 6 | Racing | Standard (0,3; 3) | −0,10 | [−0,19; −0,01] | [−0,18; −0,02] | 58 von 100 | A schlägt B |
| gemischt (M), m = 6 | grobes Gitter, mehrere Läufe | Pilot-Wert (1; 2) | +0,09 | [+0,00; +0,18] | [−0,02; +0,20] | 50 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 6 | Zufallssuche | Pilot-Wert (1; 2) | +0,32 | [+0,24; +0,41] | [+0,19; +0,46] | 24 von 100 | B schlägt A |
| gemischt (M), m = 6 | Zufallssuche in der Box | Pilot-Wert (1; 2) | +0,36 | [+0,27; +0,44] | [+0,20; +0,51] | 26 von 100 | B schlägt A |
| gemischt (M), m = 6 | Racing | Pilot-Wert (1; 2) | +0,38 | [+0,28; +0,47] | [+0,22; +0,53] | 25 von 100 | B schlägt A |
| gemischt (M), m = 12 | grobes Gitter, mehrere Läufe | Zufallssuche | −0,04 | [−0,16; +0,07] | [−0,09; +0,01] | 53 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 12 | grobes Gitter, mehrere Läufe | Zufallssuche in der Box | −0,17 | [−0,30; −0,05] | [−0,22; −0,13] | 60 von 100 | A schlägt B |
| gemischt (M), m = 12 | grobes Gitter, mehrere Läufe | Racing | −0,18 | [−0,29; −0,07] | [−0,21; −0,13] | 68 von 100 | A schlägt B |
| gemischt (M), m = 12 | Zufallssuche | Zufallssuche in der Box | −0,13 | [−0,24; −0,01] | [−0,19; −0,08] | 56 von 100 | A schlägt B |
| gemischt (M), m = 12 | Zufallssuche | Racing | −0,13 | [−0,24; −0,02] | [−0,18; −0,08] | 57 von 100 | A schlägt B |
| gemischt (M), m = 12 | Zufallssuche in der Box | Racing | −0,00 | [−0,15; +0,13] | [−0,04; +0,04] | 50 von 100 | kein Unterschied festgestellt |
| gemischt (M), m = 12 | grobes Gitter, mehrere Läufe | Standard (0,3; 3) | −0,31 | [−0,40; −0,21] | [−0,40; −0,21] | 74 von 100 | A schlägt B |
| gemischt (M), m = 12 | Zufallssuche | Standard (0,3; 3) | −0,27 | [−0,35; −0,18] | [−0,37; −0,16] | 79 von 100 | A schlägt B |
| gemischt (M), m = 12 | Zufallssuche in der Box | Standard (0,3; 3) | −0,14 | [−0,23; −0,05] | [−0,21; −0,06] | 60 von 100 | A schlägt B |
| gemischt (M), m = 12 | Racing | Standard (0,3; 3) | −0,13 | [−0,23; −0,03] | [−0,21; −0,05] | 58 von 100 | A schlägt B |
| gemischt (M), m = 12 | grobes Gitter, mehrere Läufe | Pilot-Wert (1; 2) | +0,17 | [+0,09; +0,25] | [+0,02; +0,31] | 34 von 100 | B schlägt A |
| gemischt (M), m = 12 | Zufallssuche | Pilot-Wert (1; 2) | +0,21 | [+0,13; +0,30] | [+0,08; +0,34] | 37 von 100 | B schlägt A |
| gemischt (M), m = 12 | Zufallssuche in der Box | Pilot-Wert (1; 2) | +0,34 | [+0,25; +0,43] | [+0,18; +0,49] | 26 von 100 | B schlägt A |
| gemischt (M), m = 12 | Racing | Pilot-Wert (1; 2) | +0,34 | [+0,24; +0,45] | [+0,19; +0,49] | 26 von 100 | B schlägt A |

**Tabelle 5: Zählung über die sechs Bedingungen** (m = 5, 20, 50; einheitlich und gemischt; je 50 Wiederholungen; eigene Testmenge).

| A | B | A schlägt B in | B schlägt A in |
|---|---|---|---|
| Gitter g × g | Standard (0,3; 3) | 4 von 6 | 0 von 6 |
| Zufallssuche | Standard (0,3; 3) | 5 von 6 | 0 von 6 |
| Racing | Standard (0,3; 3) | 6 von 6 | 0 von 6 |
| Racing | Zufallssuche | 1 von 6 | 0 von 6 |
| Racing | Gitter g × g | 2 von 6 | 0 von 6 |
| Zufallssuche | Gitter g × g | 2 von 6 | 0 von 6 |
| Gitter g × g | Pilot-Wert (1; 2) | 0 von 6 | 6 von 6 |
| Zufallssuche | Pilot-Wert (1; 2) | 0 von 6 | 5 von 6 |
| Racing | Pilot-Wert (1; 2) | 0 von 6 | 4 von 6 |

**Tabelle 6: grobes Gitter gegen Zufallssuche und Racing, Gegenprobe in Hälften** (Test-M; Differenz grobes Gitter minus Gegner; Intervall über die Wiederholungen; die beiden Hälften haben keine Wiederholung gemeinsam).

| m | Gegner | alle 100 Wiederholungen | Wiederholungen 1 bis 50 | Wiederholungen 51 bis 100 | Urteil nach der Regel (alle 100) |
|---|---|---|---|---|---|
| m = 3 | Zufallssuche | −0,37 [−0,49; −0,25], besser in 72 von 100 | −0,37 [−0,55; −0,21] | −0,36 [−0,53; −0,19] | grobes Gitter schlägt Zufallssuche |
| m = 3 | Racing | −0,44 [−0,56; −0,32], besser in 74 von 100 | −0,37 [−0,54; −0,19] | −0,51 [−0,69; −0,34] | grobes Gitter schlägt Racing |
| m = 3 | Zufallssuche in der Box | −0,44 [−0,55; −0,32], besser in 79 von 100 | −0,48 [−0,63; −0,33] | −0,40 [−0,57; −0,22] | grobes Gitter schlägt Zufallssuche in der Box |
| m = 6 | Zufallssuche | −0,23 [−0,34; −0,13], besser in 68 von 100 | −0,26 [−0,40; −0,12] | −0,20 [−0,35; −0,05] | grobes Gitter schlägt Zufallssuche |
| m = 6 | Racing | −0,28 [−0,40; −0,16], besser in 64 von 100 | −0,36 [−0,51; −0,22] | −0,21 [−0,40; −0,01] | grobes Gitter schlägt Racing |
| m = 6 | Zufallssuche in der Box | −0,27 [−0,38; −0,16], besser in 69 von 100 | −0,24 [−0,37; −0,10] | −0,30 [−0,46; −0,12] | grobes Gitter schlägt Zufallssuche in der Box |
| m = 12 | Zufallssuche | −0,04 [−0,16; +0,07], besser in 53 von 100 | −0,09 [−0,24; +0,04] | +0,01 [−0,17; +0,18] | kein Unterschied festgestellt |
| m = 12 | Racing | −0,18 [−0,29; −0,07], besser in 68 von 100 | −0,20 [−0,35; −0,05] | −0,15 [−0,32; +0,01] | grobes Gitter schlägt Racing |
| m = 12 | Zufallssuche in der Box | −0,17 [−0,30; −0,05], besser in 60 von 100 | −0,23 [−0,40; −0,06] | −0,11 [−0,28; +0,07] | grobes Gitter schlägt Zufallssuche in der Box |

**Tabelle 7: Auswahlrauschen** (Zufallssuche, 5 gemischte Konfigurationsinstanzen, je 1 000 Läufe, 50 Wiederholungen, Test-M; Differenz gegen die Fassung mit einem Lauf). Das Urteil der letzten Spalte wiederholt sich nicht: in zwei unabhängigen Wiederholungen mit neuen Zufalls-Seeds war die Regel in der einen für keine der beiden Fassungen, in der anderen nur für 25 Läufe erfüllt.

| Kandidaten | Läufe je Kandidat und Instanz | Auswahllücke | Testlücke | Test minus Auswahl | Differenz der Testlücke | Urteil |
|---|---|---|---|---|---|---|
| 200 | 1 | 1,35 | 4,62 ± 0,44 | +3,27 | – | – |
| 40 | 5 | 2,89 | 4,36 ± 0,35 | +1,47 | −0,26 [−0,41; −0,11] | mehr Läufe schlägt ein Lauf |
| 8 | 25 | 3,70 | 4,48 ± 0,39 | +0,78 | −0,14 [−0,29; +0,01] | kein Unterschied festgestellt |

**Tabelle 8: Vielfalt der Konfigurationsinstanzen** (Testlücke gemischt konfiguriert minus einheitlich konfiguriert, gleiche Testmenge, 50 Wiederholungen; Intervall über die Wiederholungen).

| Strategie | m | Testmenge | gemischt minus einheitlich | 95 % über Wiederholungen | Intervall enthält 0 |
|---|---|---|---|---|---|
| Gitter g × g | 5 | Test-U | +0,18 | [−0,04; +0,39] | ja |
| Gitter g × g | 5 | Test-M | +0,05 | [−0,09; +0,21] | ja |
| Gitter g × g | 20 | Test-U | −0,01 | [−0,25; +0,21] | ja |
| Gitter g × g | 20 | Test-M | −0,08 | [−0,28; +0,12] | ja |
| Gitter g × g | 50 | Test-U | +0,02 | [−0,16; +0,19] | ja |
| Gitter g × g | 50 | Test-M | −0,16 | [−0,32; +0,01] | ja |
| Zufallssuche | 5 | Test-U | +0,12 | [−0,12; +0,37] | ja |
| Zufallssuche | 5 | Test-M | −0,02 | [−0,21; +0,16] | ja |
| Zufallssuche | 20 | Test-U | −0,04 | [−0,25; +0,17] | ja |
| Zufallssuche | 20 | Test-M | −0,07 | [−0,23; +0,09] | ja |
| Zufallssuche | 50 | Test-U | −0,02 | [−0,24; +0,19] | ja |
| Zufallssuche | 50 | Test-M | −0,03 | [−0,18; +0,11] | ja |
| Racing | 5 | Test-U | −0,09 | [−0,33; +0,16] | ja |
| Racing | 5 | Test-M | −0,11 | [−0,27; +0,06] | ja |
| Racing | 20 | Test-U | −0,01 | [−0,24; +0,23] | ja |
| Racing | 20 | Test-M | −0,00 | [−0,18; +0,17] | ja |
| Racing | 50 | Test-U | +0,12 | [−0,07; +0,32] | ja |
| Racing | 50 | Test-M | −0,00 | [−0,16; +0,16] | ja |

<!-- MESSWERTE:ENDE -->

### Handbeispiele (exakt, keine Messung)

| Größe | Wert | Test |
|---|---|---|
| Budget | 1 000 Läufe × 3 000 Auswertungen = 3 000 000 Auswertungen je Strategie und Wiederholung | `test_configure.py::test_budget_in_auswertungen` |
| Spielmodell, 2 Kandidaten × 1 Lauf | Auswahlwert 61/16, wahrer Wert des Gewählten 135/32, ohne Auswahl 9/2 | `test_spielmodell.py::test_zwei_kandidaten_ein_lauf_von_hand` |
| Spielmodell, Budget 12 (K × r: wahrer Wert / Auswahlwert / Siegerfluch) | 12 × 1: 3,302 / 2,403 / 0,899; 6 × 2: 3,447 / 2,998 / 0,449; 4 × 3: 3,652 / 3,363 / 0,288; 3 × 4: 3,847 / 3,626 / 0,221; 2 × 6: 4,125 / 3,984 / 0,141; 1 × 12: 4,500 / 4,500 / 0 | `test_spielmodell.py::test_tabelle_fuer_budget_12`, `test_formel_gleich_aufzaehlung` |
| Racing-Schritt, 5 Instanzen | Rangsummen 8, 14, 8, 20; Friedman-Statistik 297/25 = 11,88; p = 0,0078; Conover: Zähler 52, Nenner 12, Schwelle 4,536; B und D scheiden aus | `test_racing.py::test_handbeispiel_fuenf_instanzen` |
| Racing-Schritt, 3 Instanzen | Rangsummen 5, 8, 5, 12; Statistik 33/5 = 6,6; p = 0,0858: kein Nachtest, keiner scheidet aus | `test_racing.py::test_handbeispiel_drei_instanzen_kein_nachtest` |
| Racing-Schritt, 4 Instanzen | Rangsummen 7, 11, 6, 16; Statistik 93/10; B und D scheiden aus | `test_racing.py::test_handbeispiel_vier_instanzen` |
| Zahl der 2-opt-Züge | n(n − 3)/2, jeder gleich wahrscheinlich | `test_algorithm.py::test_zug_aus_ziehung_ist_gleichverteilt_ueber_alle_n_mal_n_minus_3_halbe_zuege` |
| Auswertungen je Lauf | genau 3 000 (1 Starttour, 2 999 Züge), mit unabhängigem Zähler geprüft | `test_algorithm.py::test_ein_echter_zaehler_ergibt_genau_das_budget`, `test_zaehltest_von_hand_budget_4` |

### Zahl → Test

| Zahlen | Test in `tests/test_claims.py` | Art |
|---|---|---|
| alle Zahlen der beiden erzeugten Blöcke (Befunde, Tabellen 1 bis 8) | `test_readme_bloecke_stimmen_mit_den_daten` | exakt gegen die eingefrorene Messreihe |
| Zählungen „schlägt in k von 6“, Standard, Pilot-Wert | `test_strategien_gegen_standard`, `test_strategien_gegen_pilot`, `test_racing_gegen_zufall`, `test_gitter_bei_vielen_instanzen` | exakt gegen die Datei, dazu Bänder für die Differenzen |
| grobes Gitter gegen Zufallssuche, Racing, Box | `test_grobes_gitter_gegen_zufall`, `test_grobes_gitter_gegen_racing`, `test_box_allein` | Urteil exakt, Differenzen als Band, beide Hälften der Wiederholungen |
| Siegerfluch, mehr Läufe je Kandidat | `test_siegerfluch`, `test_mehr_laeufe_je_kandidat` | Band |
| Zahl und Vielfalt der Konfigurationsinstanzen | `test_zahl_der_konfigurationsinstanzen`, `test_vielfalt` | Band und Zählung |
| Landschaft, Auflösung | `test_landschaft`, `test_aufloesung` | Band, Lage der besten Zelle exakt |
| Kurzfassung, Korrekturtabelle, Methodentabelle, Testzahl | `test_prosa_zahlen_stehen_in_der_readme`, `test_methodentabelle`, `test_testzahl_der_readme` | exakt |
| Stichprobe der Messreihe neu gerechnet | `tests/test_study.py::test_stichprobe_neu_gerechnet_liegt_im_band`, `test_zwei_zellen_der_landschaft_neu_gerechnet_im_band` | Band 0,05 Punkte |

Nicht im Test, sondern **Messung dieser README**: die Rechenzeit der Messreihe (rund 37 Minuten) und die Live-Rechenzeiten (ein Annealing-Lauf 0,01 bis 0,1 Sekunden; eine neue Wiederholung mit rund 1 300 Läufen 1,3 bis 1,6 Sekunden; je fünf Messungen auf dem belasteten Baurechner). Die eingefrorenen Zahlen sind auf dieser Plattform gerechnet; ein Neu-Rechnen auf einer anderen Plattform kann einzelne Annahmeentscheidungen an der letzten Binärstelle kippen, deshalb prüfen die Tests die Stichprobe als Band.

## Ehrliche Grenzen

- **Eine Aufgabe, ein Verfahren, zwei Parameter.** Alles gilt für dieses Annealing an Rundtouren mit 20 bis 40 Orten und 3 000 Auswertungen je Lauf. Andere Lauflängen, Größen, Parameterzahlen und Verfahren sind nicht gemessen.
- **Aussagen über die Wahl des Einstellverfahrens sind nicht gesichert.** Die Urteile beruhen auf 50 bzw. 100 Wiederholungen, einer festen Regel ohne Korrektur für Mehrfachtests (Tabelle 4 hat 96 Vergleiche) und festen Testinstanzen. Eine Gegenprobe mit zweitem Satz Zufalls-Seeds gibt es für die Landschaft (Tabelle 1) und als Hälften für das grobe Gitter (Tabelle 6), **nicht** für die sechs Bedingungen mit 50 Wiederholungen in den Daten der Demo; zwei unabhängige Wiederholungen der ganzen Messung mit neuen Zufalls-Seeds (nicht Teil der Daten) zeigen, dass solche Zählungen schwanken: Racing schlägt die Zufallssuche dort in 0 von 6, und die Teilung des Budgets, die Vielfalt und die Reihenfolge der drei Strategien wiederholen sich nicht in jeder Einzelheit. „Racing schlägt die Zufallssuche in 1 von 6“ ist eine Zählung dieser Messreihe, kein Rang.
- **Racing ist eine Einrunden-Fassung.** Mehrere Runden mit neu gezogenen Kandidaten (irace) oder ein Ersatzmodell (SMAC, Gauß-Prozess wie in `bayes-opt-demo`) sind kein Gegner. Die Conover-Schwelle ist eine Handformel und nicht gegen eine unabhängige Referenz geprüft.
- **Das grobe Gitter kennt einen vernünftigen Bereich.** Seine 30 Zellen stammen aus der Planung (vor jeder Strategie festgelegt). Die Zufallssuche in derselben Box schlägt die im ganzen Suchraum in 0 von 3 Bedingungen, die Box allein erklärt den Vorsprung also nicht. **Warum** das Gitter bei wenigen Instanzen vorn liegt (weniger Kandidaten mit mehr Läufen), ist eine Deutung, nicht gemessen.
- **Die beste Zelle liegt am Rand** des groben Rasters (c = 1); im feinen Raster liegt das beste Feld auf Test-U am Rand des Suchraums (c = 0,5). Die beste Stelle ist vermutlich nicht gefunden.
- **Der Pilot-Wert ist Vorwissen.** Er schlägt die Suchen in 15 von 18 Vergleichen, wurde aber mit dem 1,8-fachen Budget an anderen Instanzen gewählt. Das zeigt eine Richtung (ein guter fester Wert ist schwer zu schlagen), keinen Vorrang bei gleichem Budget.
- **Zahl der Konfigurationsinstanzen.** m = 3 bis 50 liegt bei oder unter dem Richtwert von Eggensperger u. a. (etwa 50 bei homogenen, mindestens 300 bei heterogenen Mengen); Auswahlrauschen wird in diesem Bereich erwartet, die Zahlen sind keine Praxisregel. Die Wiederholungen ziehen aus einem Pool von 90 Instanzen je Familie und überlappen deshalb.
- **Vielfalt:** kein Einfluss festgestellt heißt nicht „kein Einfluss“; die Auflösung liegt bei etwa ±0,2 Punkten.
- **Browser:** Die Oberfläche ist mit AppTest und einmal im Browser geprüft (siehe Tests); Plotly-Diagramme sind nicht anklickbar gedacht.

## 🚧 Bewusst nicht enthalten, nicht gemessen

- **Zählweise mit Nachbarlisten:** Ob die Landschaft der Einstellungen dann dieselbe Form hat, ist nicht gemessen (in der Planung wählte eine Fassung mit Nachbarlisten andere Einstellungen am Gitterrand).
- **m ≥ 34 für das grobe Gitter:** Es passt mit 30 Zellen nicht mehr in 1 000 Läufe; ein gröberes Gitter ist nicht gemessen.
- **Andere Lauflängen** (1 000 oder 10 000 Auswertungen) und Instanzen mit mehr als 40 Orten; die Testfamilie „Straßennetz“ der gemeinsamen Basis.
- **„Wenige Kandidaten, viele Läufe“ in voller Breite:** nur m = 5 gemischt mit 5 und 25 Läufen je Kandidat; andere m, Kandidaten aus einem Gitter und ein Vergleich gegen Racing fehlen.
- **Neue Läufe auf denselben Konfigurationsinstanzen** (Trennung von Auswahlrauschen und Überanpassung an die Instanzen) sind nicht gerechnet; der Siegerfluch hier mischt beides und heißt deshalb nicht „Überanpassung“.
- **Frische Konfigurationsinstanzen je Wiederholung** (statt Pool), ein Intervall über die **Wahl** der Testinstanzen (zweite Testmenge) und eine Korrektur für Mehrfachtests.
- **Kreuztest des groben Gitters auf Test-U** und das grobe Gitter mit einheitlichen Konfigurationsinstanzen.
- **irace, SMAC, Bayessche Optimierung** als Gegner; ein sequentielles Einengen der guten Zone.
- **PDF-Export** und ein Umschalter der Zählweise (den hat nur `nachbarschaft-landschaft-demo`).
- **Mutationstests** gibt es nicht.

## Quellen (mit Lesestand)

- Birattari, Stützle, Paquete, Varrentrapp (2002): A Racing Algorithm for Configuring Metaheuristics. GECCO 2002, S. 11–18. **Gelesen.** Daraus: das F-Race-Prinzip (Friedman-Test mit Blockbildung nach Instanz, Vergleiche mit dem Besten).
- López-Ibáñez, Dubois-Lacoste, Pérez Cáceres, Birattari, Stützle (2016): The irace package. Operations Research Perspectives 3:43–58. **Nicht gelesen** (nur Suchtreffer); hier nicht nachgebaut, nur als Verweis.
- Hutter, Hoos, Leyton-Brown (2011): Sequential Model-Based Optimization for General Algorithm Configuration. LION 5, LNCS 6683:507–523. **Kurzfassung und Einleitung gelesen**; hier nicht nachgebaut.
- Eggensperger, Lindauer, Hutter: Pitfalls and Best Practices in Algorithm Configuration. arXiv 1705.06058. **Kurzfassung und Auszug gelesen.** Daraus der Richtwert zur Zahl der Konfigurationsinstanzen.

Alle Zahlen und Formeln dieser README sind eigene Rechnung in diesem Modell, wo keine Quelle genannt ist.

## Tests

202 Tests, Laufzeit 43 bis 100 Sekunden mit `-n 4` (zwei Läufe auf dem Baurechner, der langsamere unter Last; Messung dieser README). Keine Mutationstests.

- **Kopie-Test der Basis** (`test_basis_kopie.py`): `esl_basis.py` gegen die Prüfwerte der Referenzfassung, SplitMix64 gegen veröffentlichte Prüfwerte.
- **Kern von Hand** (`test_algorithm.py`): Mini-Instanz (Rechteck mit 6 Orten), Zugbewertung, **Zähltest** (Handzählung bei Budget 4 und ein unabhängiger Zähler der Aufrufe: genau 3 000), Stapelfassung gleich Einzelfassung, Skalierung, Randfälle.
- **Orakel** (`test_oracle_annealing.py`): Held-Karp an 9 bis 12 Orten (kein Lauf unter dem Optimum, Trefferquote als Band, Bezugslänge trifft das Optimum), 2-opt-Abstieg endet im lokalen Optimum. Das Annealing selbst ist eine Heuristik und nicht gegen ein Optimum prüfbar.
- **Racing** (`test_racing.py`): Handbeispiel in Brüchen, Friedman gegen `scipy.stats.friedmanchisquare` mit und ohne Gleichstände; **Conover: kein Orakel**, nur Handformel und Eigenschaften.
- **Spielmodell** (`test_spielmodell.py`): Brüche von Hand, Formel gegen vollständige Aufzählung und gegen eine Monte-Carlo-Rechnung im Band.
- **Einstellverfahren** (`test_configure.py`): Budgetrechnung von Hand, Strategien mit erfundenen Lücken, Budget nie überschritten, gleiche Zahl frischer Testläufe mit eigenen Zufalls-Seeds für jede Strategie, Auswahl gegen die Ordnungsstatistik (−2,043 Standardabweichungen bei 30 Kandidaten), Bootstrap gegen `scipy.stats.bootstrap` im Band, Regel an handgesetzten Differenzen.
- **Messreihe** (`test_study.py`): Vollständigkeit, Budget, keine negative Lücke, Stichprobe neu gerechnet im Band.
- **Claims** (`test_claims.py`): jede Zahl dieser README, siehe Tabelle „Zahl → Test“.
- **Verdikte, Presets, Randfälle** (`test_verdicts.py`, `test_presets.py`, `test_edge_cases.py`): jede Zahl und Schwelle der Verdikt-Texte an handgesetzten Werten; je Preset die erwartete Verdikt-Zeile in `test_app.py`.
- **Oberfläche** (`test_app.py`, `test_layout.py`, `test_footer.py`, `test_runtime_imports.py`, `test_modul_frisch.py`): AppTest über jeden Knopf, jede Option und jedes Preset; Adresszeile; Schnellstart in der Seitenleiste; Laufzeit-Importe.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App (vier Experimente, ein Expander zum Auswahlrauschen) |
| `esl_basis.py` | gemeinsame Basis der Reihe (Kopie, unverändert): Instanzgenerator, Zählregeln |
| `esl_rng.py` | SplitMix64 (Kopie der Vorlage) |
| `esl_instances.py` | Instanzen, Skala, Testmengen, Pool der Konfigurationsinstanzen |
| `esl_annealing.py` | Annealing: Einzelfassung mit Zähler, Stapelfassung in numpy (dieselben Läufe) |
| `esl_reference.py` | beste bekannte Tour (iterierte Lokalsuche) |
| `esl_racing.py` | Friedman-Test, Conover-Nachtest, Racing-Schritt, Handbeispiel |
| `esl_spielmodell.py` | Siegerfluch im Spielmodell, exakt in Brüchen |
| `esl_configure.py` | Budgetformeln, Strategien als Generatoren, Auswerter, Bootstrap, Vergleichsregel |
| `esl_study.py` | Bedingungen der Messreihe, Rechnen, Zusammenfassen, Lesen |
| `esl_evaluation.py` | Kennzahlen und Verdikte (reine Funktionen) |
| `esl_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `esl_constants.py`, `esl_presets.py`, `esl_layout.py` | Auswahlen und Presets, Permalink, fester Kopf |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `data/esl_studie.json` | eingefrorene Messreihe (Quelle und Stand im Feld `meta`) |
| `data/esl_referenz.json` | beste bekannte Länge je Instanz |
| `tools/esl_make_studie.py` | rechnet die Messreihe in Teilen, `--zusammen`, `--check` |
| `tools/esl_make_referenz.py` | rechnet die Bezugslängen, `--check` |
| `tools/esl_befunde.py` | erzeugt die Tabellenblöcke dieser README aus den Daten, `--check` |
| `tests/` | siehe Abschnitt Tests; `tests/data/basis_eingefroren.json` sind die Prüfwerte der Basis |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit (streamlit, numpy, scipy, plotly) und Tests |
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Lauf |

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
