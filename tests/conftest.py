"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import esl_instances as I  # noqa: E402


@pytest.fixture
def mini():
    """6 Orte auf einem Rechteck 0..8 × 0..3: (0,0), (4,0), (8,0), (8,3), (4,3), (0,3).

    Handrechnung: die Tour in dieser Reihenfolge ist der Rand des Rechtecks und hat die Länge 4 + 4 + 3 + 4 + 4 + 3 = 22 (kürzeste Tour).
    Nächste-Nachbar-Tour ab Ort 0: 0 → 5 (3) → 4 (4) → 1 (3) → 2 (4) → 3 (3) → zurück zu 0 (√73); Skala = (17 + √73)/6."""
    return I.aus_punkten([(0, 0), (4, 0), (8, 0), (8, 3), (4, 3), (0, 3)])


def held_karp(d) -> float:
    """Exakte kürzeste Rundtour (dynamische Programmierung über Teilmengen), nur für kleine n: das Orakel der Tests."""
    n = len(d)
    beste = {(1, 0): 0.0}
    for groesse in range(2, n + 1):
        neu = {}
        for (menge, ende), wert in beste.items():
            for k in range(1, n):
                if menge >> k & 1:
                    continue
                key = (menge | 1 << k, k)
                kandidat = wert + d[ende][k]
                if kandidat < neu.get(key, float("inf")):
                    neu[key] = kandidat
        beste = neu
    return min(wert + d[ende][0] for (menge, ende), wert in beste.items())
