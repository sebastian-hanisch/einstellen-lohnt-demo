"""Spielmodell zum Siegerfluch, exakt in Brüchen (erfunden, keine Messung).

Ein Kandidat ist gut (wahre Lücke 3) mit Wahrscheinlichkeit 1/4, sonst schlecht (wahre Lücke 5). Jeder Lauf zeigt den wahren Wert plus oder minus 1
(je 1/2). Jeder von K Kandidaten bekommt r Läufe; gewählt wird der mit der kleinsten Summe S, bei Gleichstand zufällig.

Formel: P(min S = s) = P(S ≥ s)^K − P(S > s)^K; wegen der Austauschbarkeit der Kandidaten ist der erwartete wahre Wert des Gewählten
Σ_s P(min S = s) · E[wahrer Wert | S = s]."""

from fractions import Fraction
from math import comb

P_GUT = Fraction(1, 4)
WAHR = {"gut": 3, "schlecht": 5}
BUDGET = 12
TEILUNGEN = ((12, 1), (6, 2), (4, 3), (3, 4), (2, 6), (1, 12))     # (K, r) mit K · r = 12


def verteilung(r: int) -> dict:
    """Gemeinsame Verteilung {(Typ, S): Wahrscheinlichkeit}; S = r · wahr + (Zahl der Plus-Läufe − Zahl der Minus-Läufe)."""
    if r < 1:
        raise ValueError("mindestens ein Lauf je Kandidat")
    d = {}
    for typ, p_typ in (("gut", P_GUT), ("schlecht", 1 - P_GUT)):
        for plus in range(r + 1):
            d[(typ, r * WAHR[typ] + 2 * plus - r)] = p_typ * Fraction(comb(r, plus), 2 ** r)
    return d


def erwartung(kandidaten: int, r: int) -> tuple:
    """(erwarteter wahrer Wert des Gewählten, erwarteter Auswahlwert S/r) als Brüche."""
    if kandidaten < 1:
        raise ValueError("mindestens ein Kandidat")
    d = verteilung(r)
    werte = sorted({s for (_, s) in d})
    p_s = {s: sum(p for (_, s2), p in d.items() if s2 == s) for s in werte}
    wahr_bei = {s: sum(p * WAHR[t] for (t, s2), p in d.items() if s2 == s) / p_s[s] for s in werte}
    e_wahr = e_auswahl = Fraction(0)
    for s in werte:
        mindestens = sum(p_s[x] for x in werte if x >= s)
        mehr = sum(p_s[x] for x in werte if x > s)
        p_min = mindestens ** kandidaten - mehr ** kandidaten
        e_wahr += p_min * wahr_bei[s]
        e_auswahl += p_min * Fraction(s, r)
    return e_wahr, e_auswahl


def tabelle(teilungen=TEILUNGEN) -> list:
    """Je Teilung des Budgets: wahrer Wert, Auswahlwert, Siegerfluch = wahr − Auswahl (alles Brüche)."""
    zeilen = []
    for k, r in teilungen:
        wahr, auswahl = erwartung(k, r)
        zeilen.append({"K": k, "r": r, "wahr": wahr, "auswahl": auswahl, "fluch": wahr - auswahl})
    return zeilen


OHNE_AUSWAHL = P_GUT * WAHR["gut"] + (1 - P_GUT) * WAHR["schlecht"]     # 9/2
