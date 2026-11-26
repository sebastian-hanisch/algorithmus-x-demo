"""Plotly-Abbildungen und Tabellen der Anzeige. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht
am Diagramm hängen bleiben. Gleichartige Dinge (Bretter, Matrizen, die drei Fassungen) werden gleich gezeichnet."""

from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import axu_constants as C
import axu_instanzen as I
from axu_core import BRANCH, DEAD, FORCED, SOLUTION, Frame, Trace, bits, list_length
from axu_evaluation import fmt_big, fmt_int

KIND_LABELS = {DEAD: "Sackgasse", FORCED: "erzwungen", BRANCH: "Verzweigung", SOLUTION: "Lösung"}


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height, legend=False):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      showlegend=legend, legend=dict(orientation="h", y=-0.1))
    return lock_axes(fig)


# ------------------------------------------------------------------------------------------------------------- Beschriften

def item_label(puzzle: I.Puzzle, i: int) -> str:
    name = puzzle.problem.items[i]
    if puzzle.kind in ("polyomino", "domino") and i < len(puzzle.cells):
        r, c = puzzle.cells[i]
        return f"{r + 1}/{c + 1}"
    if puzzle.kind == "polyomino":
        return name.replace("Teil ", "")
    return name


def option_label(puzzle: I.Puzzle, o: int) -> str:
    """„O5 {B, C}“ bzw. bei Pflasterungen „O5 L: 1/1 2/1 1/2“."""
    problem = puzzle.problem
    if puzzle.kind == "polyomino":
        cells = " ".join(item_label(puzzle, i) for i in problem.options[o][:-1])
        return f"O{o + 1} {puzzle.option_piece(o)}: {cells}"
    if puzzle.kind == "queens":
        r, c = puzzle.option_cells(o)[0]
        return f"O{o + 1} Dame {r + 1}/{c + 1}"
    return f"O{o + 1} {{{', '.join(item_label(puzzle, i) for i in problem.options[o])}}}"


def selection_text(options) -> str:
    return "{" + ", ".join(f"O{o + 1}" for o in options) + "}" if options else "{} (nichts gesetzt)"


# ----------------------------------------------------------------------------------------------------------------- Matrix

def build_matrix(puzzle: I.Puzzle, frame: Frame, masks):
    """Die 0/1-Matrix (Zeilen = Optionen, Spalten = Items) im Zustand `frame`: gesetzte, wählbare und gestrichene Optionen;
    in der Kopfzeile die Listenlänge je offenem Item, ein Haken je zugedecktem."""
    problem = puzzle.problem
    chosen = set(frame.chosen)
    active = set(bits(frame.state.active))
    z, text = [], []
    for o, option in enumerate(problem.options):
        value = 3 if o in chosen else 2 if o in active else 1
        z.append([value if i in option else 0 for i in range(problem.n_items)])
        text.append(["1" if i in option else "" for i in range(problem.n_items)])
    headers = []
    for i in range(problem.n_items):
        covered = frame.state.covered >> i & 1
        mark = "✓" if covered else str(list_length(masks, frame.state, i))
        headers.append(f"{item_label(puzzle, i)}<br>{mark}")
    labels = [("▶ " if o in chosen else "") + option_label(puzzle, o) for o in range(problem.n_options)]
    colors = [C.COLOR_EMPTY, C.COLOR_REMOVED, C.COLOR_ACTIVE, C.COLOR_CHOSEN]
    scale = []
    for k, color in enumerate(colors):
        scale += [[k / 4, color], [(k + 1) / 4, color]]
    fig = go.Figure(go.Heatmap(z=z, x=list(range(problem.n_items)), y=list(range(problem.n_options)), text=text,
                               texttemplate="%{text}", colorscale=scale, zmin=-0.5, zmax=3.5, showscale=False, xgap=2, ygap=2,
                               hoverinfo="skip"))
    fig.update_xaxes(tickmode="array", tickvals=list(range(problem.n_items)), ticktext=headers, side="top")
    fig.update_yaxes(tickmode="array", tickvals=list(range(problem.n_options)), ticktext=labels, autorange="reversed")
    if frame.item is not None:
        fig.add_shape(type="rect", x0=frame.item - 0.5, x1=frame.item + 0.5, y0=-0.5, y1=problem.n_options - 0.5,
                      line=dict(color=C.COLOR_ITEM, width=3))
    height = 70 + max(24 * problem.n_options, 150) if problem.n_options <= 12 else 70 + 17 * problem.n_options
    _base(fig, height)
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=5))
    return fig


# ----------------------------------------------------------------------------------------------------------------- Bretter

def _board_figure(rows: int, cols: int, rectangles, texts, height=None):
    """`rectangles`: (Zeile0, Spalte0, Zeile1, Spalte1, Farbe); `texts`: (Zeile, Spalte, Text)."""
    # Formen und Beschriftungen gesammelt setzen: add_shape je Zelle prüft jedes Mal die ganze Liste neu (Sekunden je Brett).
    shapes = [dict(type="rect", x0=c, x1=c + 1, y0=r, y1=r + 1, fillcolor=C.COLOR_EMPTY,
                   line=dict(color="rgba(128,128,128,0.5)", width=1), layer="below") for r in range(rows) for c in range(cols)]
    shapes += [dict(type="rect", x0=c0 + 0.06, x1=c1 + 0.94, y0=r0 + 0.06, y1=r1 + 0.94, fillcolor=color,
                    line=dict(color="rgba(40,40,40,0.55)", width=1)) for r0, c0, r1, c1, color in rectangles]
    annotations = [dict(x=c + 0.5, y=r + 0.5, text=label, showarrow=False, font=dict(color="#111", size=13))
                   for r, c, label in texts]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, cols], y=[0, rows], mode="markers", marker=dict(opacity=0), hoverinfo="skip"))
    fig.update_layout(shapes=shapes, annotations=annotations)
    fig.update_xaxes(visible=False, constrain="domain")
    fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x", constrain="domain")
    _base(fig, height or min(320, 34 * rows + 24))
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4))
    return fig


def build_picture(grid, height=None):
    """Ein Pflasterbild (Tupel von Zeilen mit Teilnamen, Punkt = frei)."""
    rectangles, texts = [], []
    for r, row in enumerate(grid):
        for c, label in enumerate(row):
            if label != ".":
                rectangles.append((r, c, r, c, C.PIECE_COLORS.get(label, "#aaaaaa")))
                texts.append((r, c, label))
    return _board_figure(len(grid), len(grid[0]), rectangles, texts, height)


def build_board(puzzle: I.Puzzle, options, height=None):
    """Das Brett mit den gesetzten Optionen (Pflasterung, Dominosteine oder Damen)."""
    rectangles, texts = [], []
    for k, o in enumerate(options):
        cells = puzzle.option_cells(o)
        if puzzle.kind == "domino":
            (r0, c0), (r1, c1) = min(cells), max(cells)
            rectangles.append((r0, c0, r1, c1, C.DOMINO_COLORS[k % len(C.DOMINO_COLORS)]))
        elif puzzle.kind == "queens":
            r, c = cells[0]
            rectangles.append((r, c, r, c, C.COLOR_CHOSEN))
            texts.append((r, c, "♛"))
        else:
            label = puzzle.option_piece(o)
            for r, c in cells:
                rectangles.append((r, c, r, c, C.PIECE_COLORS.get(label, "#aaaaaa")))
                texts.append((r, c, label))
    return _board_figure(puzzle.rows, puzzle.cols, rectangles, texts, height)


# ------------------------------------------------------------------------------------------------------------------ Baum

def build_tree(record: Trace, positions: dict, current: int):
    """Der Suchbaum: ein Punkt je Zustand, Farbe = Fall, Beschriftung = die Option, die hierher führt."""
    fig = go.Figure()
    xs, ys = [], []
    for f in record.frames:
        if f.parent is not None:
            (px, pd_), (x, d) = positions[f.parent], positions[f.number]
            xs += [px, x, None]
            ys += [pd_, d, None]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="rgba(128,128,128,0.6)", width=1), hoverinfo="skip",
                             showlegend=False))
    for kind, label in KIND_LABELS.items():
        group = [f for f in record.frames if f.kind == kind]
        if not group:
            continue
        seen = [f.number <= current for f in group]
        fig.add_trace(go.Scatter(
            x=[positions[f.number][0] for f in group], y=[positions[f.number][1] for f in group], mode="markers+text",
            name=label, text=[("Start" if f.via is None else f"O{f.via + 1}") for f in group], textposition="middle right",
            textfont=dict(size=11),
            marker=dict(size=15, color=C.KIND_COLORS[kind], opacity=[1.0 if s else 0.3 for s in seen],
                        line=dict(color="#222", width=[3 if f.number == current else 0 for f in group])),
            hovertext=[f"Zustand {f.number}: {label}, gesetzt {selection_text(f.chosen)}" for f in group], hoverinfo="text"))
    depth = max(d for _, d in positions.values())
    width = max(x for x, _ in positions.values())
    fig.update_xaxes(visible=False, range=[-0.6, width + 1.0])
    fig.update_yaxes(visible=False, range=[depth + 0.6, -0.6])
    _base(fig, 90 + 75 * max(depth, 1), legend=True)
    return fig


# ----------------------------------------------------------------------------------------------------------------- Leiter

def build_ladder(values: dict, options: int):
    """Balken in Zehnerpotenzen: Teilmengen (Obergrenze), konfliktfrei, feste Item-Folge, Standardregel, Lösungen."""
    rows = [("alle Teilmengen 2^m (Obergrenze)", values["subsets"]), ("konfliktfreie Auswahlen", values["conflict_free"]),
            ("angesehen mit fester Item-Folge", values["fixed_states"]),
            ("angesehen mit der Standardregel", values["smallest_states"]), ("Lösungen", values["solutions"])]
    draw_subsets = options <= 130
    labels, lengths, texts, colors, patterns = [], [], [], [], []
    for k, (label, number) in enumerate(rows):
        labels.append(label)
        digits = math.log10(number) if number > 0 else 0.0
        if k == 0:
            if draw_subsets:
                texts.append(f"2^{options} = {fmt_big(number)}")
                lengths.append(digits)
            else:
                texts.append(f"2^{options}: {fmt_big(number)}, nicht gezeichnet")
                lengths.append(0.0)
            colors.append("rgba(150,150,150,0.25)")
            patterns.append("/")
        else:
            texts.append(fmt_int(number))
            lengths.append(digits)
            colors.append([C.COLOR_ACTIVE, "#b07aa1", C.COLOR_CHOSEN, C.COLOR_SOLUTION][k - 1])
            patterns.append("")
    fig = go.Figure(go.Bar(y=labels, x=lengths, orientation="h", text=texts, textposition="outside", cliponaxis=False,
                           marker=dict(color=colors, pattern=dict(shape=patterns), line=dict(color="rgba(80,80,80,0.5)", width=1)),
                           hovertext=texts, hoverinfo="y+text"))
    top = max(lengths) if lengths else 1.0
    step = max(1, int(top // 8) + 1)
    fig.update_xaxes(title_text="Anzahl auf logarithmischer Achse (Zehnerpotenzen)", range=[0, max(top, 1.0) * 1.45],
                     tickmode="array", tickvals=list(range(0, int(top) + 2, step)),
                     ticktext=[f"10^{k}" for k in range(0, int(top) + 2, step)])
    fig.update_yaxes(autorange="reversed")
    return _base(fig, 300)


# ------------------------------------------------------------------------------------------------------------------ Fälle

def build_cases(cases: dict):
    """Die vier Fälle als Anteile aller Zustände."""
    numbers = {DEAD: cases["dead_ends"], FORCED: cases["forced"], BRANCH: cases["branchings"], SOLUTION: cases["solutions"]}
    total = sum(numbers.values()) or 1
    fig = go.Figure()
    for kind, number in numbers.items():
        fig.add_trace(go.Bar(y=["Zustände"], x=[100 * number / total], orientation="h", name=KIND_LABELS[kind],
                             marker=dict(color=C.KIND_COLORS[kind]), text=[fmt_int(number) if number else ""],
                             textposition="inside", hovertemplate=f"{KIND_LABELS[kind]}: {fmt_int(number)} (%{{x:.1f}} %)<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title_text="Anteil an allen Zuständen in %", range=[0, 100])
    fig.update_yaxes(visible=False)
    _base(fig, 160, legend=True)
    fig.update_layout(legend=dict(orientation="h", y=-0.6, traceorder="normal"))
    return fig


# ------------------------------------------------------------------------------------------------------------- Verteilung

def build_distribution(dist: dict, current_nodes: int, current_first: int):
    """Zwei Verteilungen über die vorgerechneten Zufalls-Seeds: vollständige Suche und bis zur ersten Lösung."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Knoten, alle Lösungen", "Knoten bis zur ersten Lösung"))
    panels = ((dist["nodes"], dist["basis_nodes"], current_nodes), (dist["first"], dist["basis_first"], current_first))
    for column, (values, basis, current) in enumerate(panels, start=1):
        low = min(values + [basis, current])
        high = max(values + [basis, current])
        if len(set(values)) <= 12:
            keys = sorted(set(values))
            width = max(0.8, (high - low) / 40)
            fig.add_trace(go.Bar(x=keys, y=[values.count(k) for k in keys], width=[width] * len(keys),
                                 marker_color=C.COLOR_ACTIVE, hovertemplate="%{x}: %{y} Läufe<extra></extra>"), row=1, col=column)
        else:
            size = max(1, (max(values) - min(values)) // 20 + 1)
            fig.add_trace(go.Histogram(x=values, xbins=dict(start=min(values), size=size), marker_color=C.COLOR_ACTIVE,
                                       hovertemplate="%{x}: %{y} Läufe<extra></extra>"), row=1, col=column)
        pad = max(2, (high - low) // 15)
        fig.update_xaxes(range=[low - pad, high + pad], row=1, col=column)
        fig.add_vline(x=basis, line=dict(color="#222", dash="dash", width=2), row=1, col=column)
        fig.add_vline(x=current, line=dict(color=C.COLOR_ITEM, width=2), row=1, col=column)
    fig.update_yaxes(title_text="Läufe", row=1, col=1)
    _base(fig, 300)
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10))
    return fig


# ---------------------------------------------------------------------------------------------- Experiment 6: Fassungen

def _options_text(options) -> str:
    return " ".join(f"O{o + 1}" for o in options) or "leer"


def moment_table(version: str, puzzle: I.Puzzle, snapshot: dict) -> pd.DataFrame:
    """Je Item eine Zeile: seine Liste in der Struktur dieser Fassung und ob das Item zugedeckt ist."""
    problem = puzzle.problem
    rows = []
    for i in range(problem.n_items):
        row = {"Item": problem.items[i]}
        if version == "links":
            row["Liste (von oben nach unten)"] = _options_text(snapshot["lists"][i])
            row["Kopf"] = "in der Kopfzeile" if i in snapshot["open"] else "ausgehängt (zugedeckt)"
        elif version == "mengen":
            if i in snapshot["lists"]:
                row["Menge (ohne eigene Reihenfolge)"] = _options_text(snapshot["lists"][i])
                row["Stand"] = "geführt"
            else:
                row["Menge (ohne eigene Reihenfolge)"] = "—"
                row["Stand"] = "aufbewahrt (zugedeckt)"
        else:
            cells, size = snapshot["cells"][i], snapshot["size"][i]
            row["Feld ( | = Ende des gültigen Teils)"] = " ".join(
                [f"O{o + 1}" for o in cells[:size]] + ["|"] + [f"O{o + 1}" for o in cells[size:]])
            row["Länge"] = size
            row["Item-Feld"] = "aktiv" if i in snapshot["active"] else "inaktiv (zugedeckt)"
        rows.append(row)
    return pd.DataFrame(rows)


def pointer_table(snapshot: dict) -> pd.DataFrame:
    """Die Verweise aller Einträge: auch ausgehängte behalten ihre alten Nachbarn (davon lebt das Zurücknehmen)."""
    return pd.DataFrame([{"Eintrag": name, "oben": up, "unten": down, "in der Liste": "ja" if attached else "ausgehängt"}
                         for name, up, down, attached in snapshot["nodes"]])


def dlx_table(comparison: dict) -> pd.DataFrame:
    rows = []
    for version, label in C.VERSIONS.items():
        d = comparison[version]
        accesses = d["accesses"]
        order = {None: "keine (Menge)", True: "ja", False: "nein"}[d["order_restored"]]
        rows.append({
            "Fassung": label,
            "Knoten": fmt_int(d["nodes"]),
            "Aushängungen": fmt_int(d["updates"]),
            "Sicherungswerte (gesamt)": fmt_int(d["protocol_values"]),
            "höchstens gleichzeitig": fmt_int(d["protocol_peak"]),
            "Zugriffe Modell A": fmt_int(accesses["A"]) if accesses else "nicht modelliert",
            "Zugriffe Modell B": fmt_int(accesses["B"]) if accesses else "nicht modelliert",
            "alte Reihenfolge am Ende": order,
            "erste Lösung nach (Knoten)": fmt_int(d["first_nodes"]),
        })
    return pd.DataFrame(rows)
