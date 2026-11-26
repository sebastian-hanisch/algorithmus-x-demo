"""Konstanten: Aufgaben der Experimente, Regler-Grenzen, Farben und Presets."""

from pathlib import Path

TABLES_PATH = Path(__file__).resolve().parent / "axu_tabellen.json"

# Aufgaben: Schlüssel -> Beschriftung. Reihenfolge = Reihenfolge in den Auswahlfeldern.
TASK_LABELS = {
    "hand": "Handmatrix",
    "p24": "2×4 mit drei Teilen",
    "p35": "3×5 mit L, T, Y",
    "dom23": "Domino 2×3",
    "dom34": "Domino 3×4",
    "dom44": "Domino 4×4",
    "dom46": "Domino 4×6",
    "dom56": "Domino 5×6",
    "dom66": "Domino 6×6",
    "dom67": "Domino 6×7",
    "q4": "4 Damen",
    "q5": "5 Damen",
    "q6": "6 Damen",
    "q7": "7 Damen",
    "q8": "8 Damen",
    "q9": "9 Damen (vorgerechnet)",
    "q10": "10 Damen",
    "p320": "Pentomino 3×20 (V in einer Lage)",
    "p320frei": "Pentomino 3×20 (alle Lagen von V)",
    "p415": "Pentomino 4×15 (V in einer Lage)",
    "p512": "Pentomino 5×12 (V in einer Lage)",
    "p610": "Pentomino 6×10 (V in einer Lage)",
}

# Experiment 1 (von Hand): nur Aufgaben mit wenigen Zuständen (7, 18 und 16 Zustände).
E1_TASKS = ("hand", "p24", "p35")
# Experiment 2 (Leiter): live gerechnet bis Domino 6×7 (162 000 Zustände mit fester Folge) und 8 Damen (konfliktfreie
# Auswahlen etwa 0,6 s); 9 und 10 Damen und das 3×20 sind vorgerechnet (10 Damen: rund eine Minute je Lauf).
E2_TASKS = ("hand", "p24", "p35", "dom23", "dom34", "dom44", "dom46", "dom56", "dom66", "dom67",
            "q4", "q5", "q6", "q7", "q8", "q9", "q10", "p320")
E2_FROZEN = ("q9", "q10", "p320")
# Experiment 3 (Faden bis zu den Pentominos): 4×15 vollständig nur auf Klick (rund 2 s und mehr auf einem langsamen Server),
# 5×12 und 6×10 vorgerechnet (872 000 und 1 625 000 Knoten).
E3_TASKS = ("p24", "p35", "dom66", "p320", "p415", "p512", "p610")
E3_ON_CLICK = ("p415",)
E3_FROZEN = ("p512", "p610")
E3_MODES = {"all": "alle Lösungen", "first": "nur die erste Lösung"}
E3_SHOWN_SOLUTIONS = 4
# Experiment 4 (Umstellen): live ein Lauf je Zufalls-Seed, dazu die vorgerechnete Verteilung über MIX_SEEDS.
E4_TASKS = ("hand", "p24", "p35", "dom66", "q8", "p320")
E4_MODES = {"options": "Optionen mischen", "items": "Items umnummerieren"}
MIX_SEEDS = tuple(range(2100, 2200))
SEED_MAX, DEFAULT_SEED = 999999, 2100
# Experiment 5 (Wie viele Lösungen?): Pflasterungen, deren Lösungen alle gezeigt werden können.
E5_TASKS = ("p24", "p35", "p320frei")
# Experiment 6 (Zurücknehmen): live bis 10 Damen und Domino 6×6; das 3×20 braucht in allen drei Fassungen zusammen
# mehrere Sekunden und ist vorgerechnet.
E6_TASKS = ("hand", "q8", "q10", "dom66", "p320")
E6_FROZEN = ("p320",)
VERSIONS = {"links": "Dancing Links", "mengen": "Mengen, inkrementell", "sparse": "Sparse Sets"}

DOMINO_SURVEY_MAX_CELLS = 48          # Experiment 3: volle Rechtecke a×b mit 2 <= a <= 6, a <= b, a·b gerade und höchstens 48
LONG_SIDE_BUDGET = 20_000_000         # Knotenbudget für die feste Folge mit zeilenweiser Nummerierung (3×20)

# Farben
COLOR_CHOSEN = "#2F6B65"
COLOR_ACTIVE = "#4c78a8"
COLOR_REMOVED = "#c9c9c9"
COLOR_EMPTY = "rgba(150,150,150,0.10)"
COLOR_ITEM = "#e4572e"
COLOR_SOLUTION = "#59a14f"
COLOR_DEAD = "#e15759"
COLOR_FORCED = "#f2b134"
COLOR_BRANCH = "#4c78a8"
KIND_COLORS = {"dead": COLOR_DEAD, "forced": COLOR_FORCED, "branch": COLOR_BRANCH, "solution": COLOR_SOLUTION}
PIECE_COLORS = {
    "F": "#4e79a7", "I": "#f28e2b", "L": "#e15759", "N": "#76b7b2", "P": "#59a14f", "T": "#edc948",
    "U": "#b07aa1", "V": "#ff9da7", "W": "#9c755f", "X": "#bab0ac", "Y": "#1f77b4", "Z": "#8cd17d",
    "1": "#b6992d", "M": "#86bcb6",
}
DOMINO_COLORS = ("#4e79a7", "#f28e2b", "#76b7b2", "#e15759", "#59a14f", "#edc948", "#b07aa1", "#ff9da7")

# Presets („Schnellstart“): jedes setzt die Aufgabe in jedem Experiment, das sie anbietet; die übrigen Experimente stehen auf
# ihrem hier genannten Wert. Werte sind Schlüssel aus den Tupeln oben.
_BASE = {"e1": "hand", "e1_step": 1, "e2": "hand", "e3": "p24", "e3_mode": "all", "e4": "hand", "e4_mode": "options",
         "e4_seed": DEFAULT_SEED, "e5": "p35", "e6": "hand", "e6_step": 0}
PRESETS = {
    "Handmatrix": dict(_BASE),
    "2×4 mit drei Teilen": {**_BASE, "e1": "p24", "e2": "p24", "e3": "p24", "e4": "p24", "e5": "p24"},
    "3×5 mit L, T, Y": {**_BASE, "e1": "p35", "e2": "p35", "e3": "p35", "e4": "p35", "e5": "p35"},
    "Domino 6×6": {**_BASE, "e2": "dom66", "e3": "dom66", "e4": "dom66", "e6": "dom66"},
    "8 Damen": {**_BASE, "e2": "q8", "e4": "q8", "e6": "q8"},
    "Pentomino 3×20": {**_BASE, "e2": "p320", "e3": "p320", "e4": "p320", "e5": "p320frei", "e6": "p320"},
}
PRESET_HELP = {
    "Handmatrix": "Sechs Items, sieben Optionen: die Aufgabe zum Nachrechnen von Hand.",
    "2×4 mit drei Teilen": "Monomino, L-Tromino und L-Tetromino auf 2×4: 28 Optionen.",
    "3×5 mit L, T, Y": "Drei Pentominos auf 3×5: 44 Optionen, die Brücke zu den zwölf Teilen.",
    "Domino 6×6": "36 Felder, 60 Steinlagen: mit spaltenweise nummerierten Feldern kommt die Suche ohne Sackgasse durch.",
    "8 Damen": "Reihen und Spalten genau einmal, Diagonalen höchstens einmal.",
    "Pentomino 3×20": "Die zwölf Pentominos auf 3×20: mehr als 1 000 Optionen, 2 oder 8 Lösungen je nach Modell.",
}
