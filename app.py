"""Algorithmus X und Dancing Links: jedes Ding genau einmal - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Sechs Experimente: Algorithmus X Zustand für Zustand, die Leiter der angesehenen Auswahlen, Pflasterungen bis zu den
Pentominos, was sich ohne Folgen umstellen lässt, die Falle beim Zählen von Lösungen und das Zurücknehmen mit Dancing Links.
Kern: axu_core.py (Standardbibliothek).

Lauffähig mit: streamlit run app.py
"""

import json

import streamlit as st

import axu_aufgaben as T
import axu_constants as C
import axu_visualization as V
from axu_ansicht import record_moments, tree_layout
from axu_core import DEAD, SOLUTION, build_masks, is_exact_cover, solve, trace, trace_steps
from axu_evaluation import (access_ratios, fmt_big, fmt_dec, fmt_int, verdict_cases, verdict_count_trap, verdict_dlx,
                            verdict_hand, verdict_ladder, verdict_mix)
from axu_layout import dunkles_design, kopf_css
from axu_pdf_export import build_pdf
from axu_presets import (bounds, init_session_state_defaults, load_permalink_settings, randomize_seed, reset_step,
                         sidebar_presets, sync_query_params)
from axu_symmetrie import symmetry_classes

st.set_page_config(page_title="Algorithmus X – Sebastian Hanisch", layout="wide")

REPO = "https://github.com/sebastian-hanisch/"
PLOT = {"config": {"displayModeBar": False}}


@st.cache_data(show_spinner=False)
def tables():
    return json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def hand_record(key):
    puzzle = T.make_puzzle(key)
    return puzzle, trace(puzzle.problem), solve(puzzle.problem, store_limit=None)


@st.cache_data(show_spinner=False)
def check_by_enumeration(key):
    return T.enumeration_check(key)


@st.cache_data(show_spinner=False)
def ladder_values(key):
    if key in C.E2_FROZEN:
        return tables()["leiter"][key]
    return T.ladder(key)


@st.cache_data(show_spinner=False)
def case_values(key, first_only):
    return T.cases(key, first_only)


@st.cache_data(show_spinner=False)
def mix_values(key, mode, seed):
    return T.mix_run(T.make_puzzle(key).problem, mode, seed)


@st.cache_data(show_spinner=False)
def all_solutions(key):
    puzzle = T.make_puzzle(key)
    return puzzle, solve(puzzle.problem, store_limit=None)


@st.cache_data(show_spinner=False)
def dlx_values(key):
    if key in C.E6_FROZEN:
        return tables()["dlx"][key]
    return T.dlx_comparison(key)


@st.cache_data(show_spinner=False)
def moments(version):
    return record_moments(version)


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def check_solutions(puzzle, solutions):
    """Unabhängiger Prüfer vor der Anzeige."""
    bad = [s for s in solutions if not is_exact_cover(puzzle.problem, s)]
    if bad:
        st.error(f"Prüfung fehlgeschlagen: {len(bad)} angezeigte Auswahl(en) sind keine exakte Überdeckung.")


def selectbox(label, key, options, **kwargs):
    return st.selectbox(label, options, key=key, format_func=C.TASK_LABELS.__getitem__, **kwargs)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in axu_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Algorithmus X und Dancing Links: jedes Ding genau einmal")
st.markdown(
    """
Eine **exakte Überdeckung** ist eine Auswahl von Optionen, in der jedes Ding genau einmal vorkommt, etwa jedes Feld eines
Bretts und jedes Pflasterteil. **Algorithmus X** sucht alle solchen Auswahlen: ein Ding wählen, seine Möglichkeiten
nacheinander setzen, alles Kollidierende zudecken und wieder zurücknehmen. Hier läuft die Suche Zustand für Zustand, von einer
Matrix zum Nachrechnen bis zu den zwölf Pentominos. **Dancing Links** ist dieselbe Suche mit einer Datenstruktur für das
Zurücknehmen.

Weiter unten: sechs **🔬 Experimente**, der Abschnitt **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische
Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/exakte-ueberdeckung-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine **exakte Überdeckung** ist eine Auswahl fertiger Pakete, in der jedes geforderte Ding genau einmal vorkommt. Jedes Paket nimmt man ganz oder gar nicht, nichts Gefordertes bleibt offen, und nichts wird mehr als einmal belegt. **Algorithmus X** sucht alle solchen Auswahlen. Er nimmt sich ein offenes Pflicht-Ding vor, nach der Standardregel das mit den wenigsten noch passenden Paketen, probiert diese nacheinander, streicht jeweils alles, was sich damit überschneidet, und nimmt jeden Versuch danach wieder zurück. Passt für ein offenes Pflicht-Ding nichts mehr, ist der Weg eine Sackgasse. Die Demo zählt, wie viele Auswahlen die Suche dabei ansieht. **Dancing Links** ist eine Datenstruktur für das Zurücknehmen. Welche Auswahlen die Suche ansieht, ändert sie nicht.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/exakte-ueberdeckung-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert Algorithmus X", expanded=True):
    st.markdown(
        """
**Items** sind die Dinge, **Optionen** die zulässigen Einzelentscheidungen; jede Option ist eine Menge von Items (so nennt es
Knuth; OR-Texte führen Items als **Zeilen** und Optionen als **Spalten** einer 0/1-Matrix, hier stehen die Optionen in den
Zeilen). **Primäre** Items müssen genau einmal vorkommen, **sekundäre** höchstens einmal.

1. Sind alle primären Items gedeckt, ist eine **Lösung** gefunden.
2. Sonst ein offenes primäres Item wählen. **Standardregel:** das mit der kürzesten Liste wählbarer Optionen, bei Gleichstand
   die kleinste Nummer.
3. Jede Option dieser Liste nacheinander setzen: ihre Items zudecken, alle kollidierenden Optionen streichen, weitersuchen.
4. Danach zurücknehmen und die nächste Option probieren.

Je nach Länge der gewählten Liste ist ein Zustand eine **Sackgasse** (0 Optionen), **erzwungen** (1) oder eine **Verzweigung**
(mindestens 2). **Gezählt werden Knoten** = gesetzte Optionen, ohne den Start; Zustände = Knoten + 1.
        """
    )
    st.markdown(
        """
| Verfahren in dieser Demo | Was es ist |
|---|---|
| Algorithmus X mit **Standardregel** | die Suche oben; die Regel ändert nie die Lösungsmenge, nur den Aufwand (Knuth 2000) |
| **feste Item-Folge** (nur Experiment 2) | statt der kürzesten Liste immer das offene Item mit der kleinsten Nummer |
| **Dancing Links** | dieselbe Suche; je Item eine doppelt verkettete Liste, ein ausgehängter Eintrag behält seine Verweise |
| **Mengen, inkrementell** | dieselbe Suche; je Item eine Menge, die entfernte Menge wird aufbewahrt statt kopiert |
| **Sparse Sets** (Idee der „Dancing Cells“, eigene Fassung) | dieselbe Suche; je Item ein Feld, Löschen durch Tauschen, Zurücknehmen durch gemerkte Längen |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.caption("Die Regler stehen direkt bei den Experimenten.")

# --- Experiment 1: von Hand -------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Algorithmus X Zustand für Zustand")
col_task, col_step = st.columns([1, 2])
with col_task:
    e1 = selectbox("Aufgabe", "e1", C.E1_TASKS, on_change=reset_step)
puzzle, record, full = hand_record(e1)
n_frames = len(record.frames)
if st.session_state["e1_step"] > n_frames:
    st.session_state["e1_step"] = n_frames
with col_step:
    step = st.slider("Zustand", 1, n_frames, key="e1_step", help="Zustände in der Reihenfolge, in der die Suche sie erreicht.")
frame = record.frames[step - 1]
masks = build_masks(puzzle.problem)
chosen_text = V.selection_text(frame.chosen)
if frame.kind == SOLUTION:
    what = f"Alle primären Items sind belegt: **Lösung** {chosen_text}."
else:
    item = V.item_label(puzzle, frame.item)
    if frame.kind == DEAD:
        what = f"Item {item} hat keine wählbare Option mehr: **Sackgasse**, die Suche geht zurück."
    else:
        options = ", ".join(f"O{o + 1}" for o in frame.options)
        word = "erzwungen" if len(frame.options) == 1 else "Verzweigung"
        what = f"Gewählt wird Item {item} mit einer Liste der Länge {frame.length} ({options}): **{word}**."
st.markdown(f"**Zustand {frame.number} von {n_frames}**, Tiefe {frame.depth}, gesetzt {chosen_text}. {what}")

st.plotly_chart(V.build_matrix(puzzle, frame, masks), width="stretch", key=f"e1_matrix_{e1}_{step}", **PLOT)
st.caption("Dunkelgrün: gesetzt; blau: noch wählbar; grau: gestrichen. Unter jedem Item die Länge seiner Liste, ✓ = "
           "zugedeckt; der orange Rahmen ist das in diesem Zustand gewählte Item.")
if puzzle.kind == "polyomino":
    col_tree, col_board = st.columns([3, 2])
else:
    col_tree, col_board = st.container(), None
with col_tree:
    st.markdown("**Suchbaum** (blass: noch nicht erreicht; Rand: aktueller Zustand)")
    st.plotly_chart(V.build_tree(record, tree_layout(record), frame.number), width="stretch", key=f"e1_tree_{e1}_{step}", **PLOT)
if col_board is not None:
    with col_board:
        st.markdown("**Brett** mit den gesetzten Optionen")
        st.plotly_chart(V.build_board(puzzle, frame.chosen), width="stretch", key=f"e1_board_{e1}_{step}", **PLOT)

step_rows = []
for number, row in enumerate(trace_steps(record), start=1):
    step_rows.append((str(number), str(row.depth), f"{V.item_label(puzzle, row.item)} ({row.length})", str(row.length),
                      V.KIND_LABELS[row.kind], "-" if row.option is None else f"O{row.option + 1}"))
with st.expander("Ablauf als Tabelle (jede gesetzte Option und jede Sackgasse)"):
    st.dataframe([{"Schritt": r[0], "Tiefe": r[1], "gewähltes Item (Länge)": r[2], "Fall": r[4], "gesetzte Option": r[5]}
                  for r in step_rows], hide_index=True, width="stretch")

checked, expected = check_by_enumeration(e1)
check_solutions(puzzle, full.found)
hand_verdict = verdict_hand(full.nodes, full.states, full.dead_ends, full.forced, full.branchings, full.solutions, checked,
                            expected == {frozenset(s) for s in full.found}, "subsets" if puzzle.kind == "matrix" else "pieces")
show(hand_verdict)

if st.button("PDF mit Ablauf und Lösungen erstellen", key="pdf_button"):
    solution_lines = ["{" + ", ".join(V.option_label(puzzle, o) for o in s) + "}" for s in full.found]
    st.session_state["pdf"] = (e1, build_pdf("Algorithmus X: Ablauf der Suche", C.TASK_LABELS[e1], hand_verdict[1],
                                             [(r[0], r[1], r[2].split(" (")[0], r[3], r[4], r[5]) for r in step_rows],
                                             solution_lines))
if st.session_state.get("pdf", (None, None))[0] == e1:
    st.download_button("PDF herunterladen", st.session_state["pdf"][1], file_name=f"algorithmus-x-{e1}.pdf",
                       mime="application/pdf", key="pdf_download")

st.markdown("---")

# --- Experiment 2: die Leiter -----------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2 (Kernfrage): Wie viele Auswahlen sieht die Suche an?")
st.markdown(
    "Eine **Auswahl** ist eine Menge von Optionen; **konfliktfrei** heißt, keine zwei teilen ein Item. Jeder Zustand der Suche "
    "ist eine konfliktfreie Auswahl, und keine kommt zweimal vor: Verlängert ein Weg den anderen, ist seine Auswahl größer; "
    "sonst trennen sich zwei Wege an einem gemeinsamen Zustand mit zwei "
    "verschiedenen Optionen zum selben Item, und diese beiden kollidieren. Deshalb stehen alle Zahlen unten in derselben "
    "Einheit (**Auswahlen samt der leeren**, bei der Suche also Knoten + 1). Die konfliktfreien Auswahlen werden ohne die "
    "Suche gezählt."
)
e2 = selectbox("Aufgabe", "e2", C.E2_TASKS)
if e2 in C.E2_FROZEN:
    values = ladder_values(e2)
else:
    with st.spinner("Zähle die Auswahlen (wenige Sekunden, je nach Rechner) ..."):
        values = ladder_values(e2)
values = {**values, "subsets": 2 ** values["options"]}
m1, m2, m3, m4 = st.columns(4)
m1.metric("Optionen m", fmt_int(values["options"]))
m2.metric("angesehen, Standardregel", fmt_int(values["smallest_states"]))
m3.metric("angesehen, feste Item-Folge", fmt_int(values["fixed_states"]))
m4.metric("Lösungen", fmt_int(values["solutions"]))
st.plotly_chart(V.build_ladder(values, values["options"]), width="stretch", key=f"e2_ladder_{e2}", **PLOT)
if e2 in C.E2_FROZEN:
    st.caption("Vorgerechnet (tools/axu_make_tables.py): das Zählen der konfliktfreien Auswahlen dauert hier länger.")
else:
    st.caption(f"2^{values['options']} = {fmt_big(values['subsets'])} zählt auch kollidierende Auswahlen und ist nur eine Obergrenze.")
show(verdict_ladder(values["conflict_free"], values["fixed_states"], values["smallest_states"]))
st.caption(f"Feste Item-Folge heißt hier: immer das offene primäre Item mit der kleinsten Nummer. Welches Item man am besten "
           f"nimmt, ist die Frage der Demo [Welches Item zuerst?]({REPO}item-wahl-demo). Mit einer ungünstigen Nummerierung kann "
           f"die feste Folge viel teurer werden: Beim 3×20 mit zeilenweise nummerierten Feldern (lange Seite zuerst) bricht sie nach "
           f"{fmt_int(tables()['lange_seite']['budget'])} Knoten ohne Ergebnis ab (vorgerechnet).")

st.markdown("---")

# --- Experiment 3: Faden bis zu den Pentominos ------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Vom kleinen Brett zu den zwölf Pentominos")
st.caption("Standardregel. Pflasterungen: Felder spaltenweise nummeriert (die kurze Seite zuerst), danach die Teile; "
           "bei den Pentominos bekommt das V-Teil nur eine seiner vier Lagen. Domino 6×6 steht zum Vergleich dabei.")
col_a, col_b = st.columns([2, 2])
with col_a:
    e3 = selectbox("Brett", "e3", C.E3_TASKS)
with col_b:
    e3_mode = st.radio("Suche", list(C.E3_MODES), format_func=C.E3_MODES.__getitem__, key="e3_mode", horizontal=True)
first_only = e3_mode == "first"
frozen = e3 in C.E3_FROZEN and not first_only
cases = None
shown_puzzle = T.make_puzzle(e3)
shown = []
if e3 in C.E3_ON_CLICK and not first_only and not st.session_state.get("e3_run_" + e3):
    st.info("Die vollständige Suche auf 4×15 dauert einige Sekunden (je nach Rechner) und startet erst auf Klick.")
    if st.button("4×15 vollständig durchsuchen (einige Sekunden)", key="e3_run_button"):
        st.session_state["e3_run_" + e3] = True
        st.rerun()
elif frozen:
    cases = {**tables()["pento"][e3], "first_only": False}
    shown = case_values(e3, True)["found"]
else:
    with st.spinner("Suche läuft (4×15 vollständig: einige Sekunden, je nach Rechner) ..."):
        cases = case_values(e3, first_only)
    shown = cases["found"]
if cases is not None:
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Items", fmt_int(cases["items"]))
    k2.metric("Optionen", fmt_int(cases["options"]))
    k3.metric("Knoten", fmt_int(cases["nodes"]))
    k4.metric("Lösungen gefunden", fmt_int(cases["solutions"]))
    st.plotly_chart(V.build_cases(cases), width="stretch", key=f"e3_cases_{e3}_{e3_mode}", **PLOT)
    check_solutions(shown_puzzle, shown)
    if shown:
        columns = st.columns(2)
        for k, solution in enumerate(shown):
            with columns[k % 2]:
                figure = (V.build_picture(T.solution_picture(shown_puzzle, solution)) if shown_puzzle.kind == "polyomino"
                          else V.build_board(shown_puzzle, solution))
                st.plotly_chart(figure, width="stretch", key=f"e3_solution_{e3}_{e3_mode}_{k}", **PLOT)
        if frozen:
            st.caption("Zähler vorgerechnet (tools/axu_make_tables.py); gezeigt ist die erste Lösung, die live gesucht wurde.")
        elif first_only:
            st.caption("Die erste gefundene Lösung.")
        else:
            st.caption(f"Die ersten {len(shown)} von {fmt_int(cases['solutions'])} Lösungen in der Reihenfolge der Suche.")
    show(verdict_cases(cases, shown_puzzle.kind == "domino", e3.startswith("p") and e3 not in ("p24", "p35"),
                       tables()["domino"]))

st.markdown("---")

# --- Experiment 4: Umstellen ------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Was darf man umstellen, ohne die Knotenzahl zu ändern?")
st.markdown(
    "**Optionen mischen** ändert nur die Reihenfolge, in der eine Liste probiert wird. **Items umnummerieren** ändert, welches "
    "Item bei gleich langen Listen gewinnt (primäre und sekundäre Items werden je unter sich neu nummeriert). Beides ändert die "
    "Lösungsmenge nie."
)
col_a, col_b, col_c, col_d = st.columns([2, 2, 1.4, 1.2])
with col_a:
    e4 = selectbox("Aufgabe", "e4", C.E4_TASKS)
with col_b:
    e4_mode = st.radio("Umstellung", list(C.E4_MODES), format_func=C.E4_MODES.__getitem__, key="e4_mode", horizontal=True)
with col_c:
    e4_seed = st.number_input("Zufalls-Seed", *bounds("e4_seed"), key="e4_seed", step=1)
with col_d:
    st.button("🎲 Neuer Zufalls-Seed", key="seed_button", on_click=randomize_seed)
dist = tables()["mischen"][e4][e4_mode]
run = mix_values(e4, e4_mode, int(e4_seed))
d1, d2 = st.columns(2)
d1.metric("Knoten bei diesem Zufalls-Seed, alle Lösungen", fmt_int(run["nodes"]),
          delta=f"{run['nodes'] - dist['basis_nodes']:+d} gegen ohne Umstellen", delta_color="off")
d2.metric("Knoten bis zur ersten Lösung", fmt_int(run["first"]),
          delta=f"{run['first'] - dist['basis_first']:+d} gegen ohne Umstellen", delta_color="off")
st.plotly_chart(V.build_distribution(dist, run["nodes"], run["first"]), width="stretch", key=f"e4_dist_{e4}_{e4_mode}_{e4_seed}", **PLOT)
st.caption(f"Verteilung vorgerechnet über die Zufalls-Seeds {C.MIX_SEEDS[0]} bis {C.MIX_SEEDS[-1]}; gestrichelt: ohne "
           "Umstellen, orange: Ihr Zufalls-Seed (live gerechnet).")
show(verdict_mix(e4_mode, dist))

st.markdown("---")

# --- Experiment 5: Zählfalle ------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Die Falle – wie viele Lösungen hat das Brett?")
st.markdown("Algorithmus X zählt **Mengen von Optionen**. Dass zwei Lösungen durch Drehen oder Spiegeln des Bretts ineinander "
            "übergehen, sieht er nicht. Beim 3×20 stehen hier alle Lagen aller zwölf Teile zur Wahl, auch die von V.")
e5 = selectbox("Brett", "e5", C.E5_TASKS)
with st.spinner("Suche alle Lösungen ..."):
    count_puzzle, everything = all_solutions(e5)
check_solutions(count_puzzle, everything.found)
pictures = [T.solution_picture(count_puzzle, s) for s in everything.found]
classes = symmetry_classes(pictures)
show(verdict_count_trap(everything.solutions, [len(c) for c in classes]))
for number, members in enumerate(classes, start=1):
    st.markdown(f"**Klasse {number}:** {len(members)} Lösungen, die durch Drehen oder Spiegeln auseinander hervorgehen"
                if len(members) > 1 else f"**Klasse {number}:** eine Lösung ohne Doppelgänger")
    columns = st.columns(4 if count_puzzle.cols <= 8 else 2)
    for k, index in enumerate(members):
        with columns[k % len(columns)]:
            st.plotly_chart(V.build_picture(pictures[index]), width="stretch", key=f"e5_{e5}_{number}_{index}", **PLOT)
st.caption(f"Ein Mittel dagegen ist Arbeit am Modell, nicht an der Suche; darum geht es in "
           f"[Modellieren]({REPO}ueberdeckung-modellieren-demo).")

st.markdown("---")

# --- Experiment 6: Zurücknehmen ---------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 6: Zurücknehmen – die tanzenden Zeiger und ihre Gegner")
st.markdown(
    "Zudecken und Zurücknehmen brauchen eine Datenstruktur. Alle drei Fassungen suchen mit der Standardregel. **Aushängung** "
    "heißt: ein Eintrag verlässt die Liste eines Items (dazu zählt jedes zugedeckte Item einmal). **Dancing Links** nehmen "
    "zurück, indem jeder ausgehängte Eintrag aus seinen eigenen, stehen gebliebenen Verweisen wieder eingehängt wird."
)
st.markdown("**Teil a: die Handmatrix Haltepunkt für Haltepunkt**")
e6_step = st.slider("Haltepunkt", *bounds("e6_step"), key="e6_step",
                    help="0 = Start; je gesetzter Option ein Haltepunkt nach dem Zudecken und einer nach der Rücknahme.")
hand_puzzle = T.make_puzzle("hand")
for tab, (version, label) in zip(st.tabs(list(C.VERSIONS.values())), C.VERSIONS.items()):
    with tab:
        moment = moments(version)[e6_step]
        if moment.event == "start":
            st.markdown("**Start:** nichts ist zugedeckt.")
        elif moment.event == "covered":
            st.markdown(f"**Nach dem Setzen von O{moment.option + 1}:** ihre Items sind zugedeckt.")
        elif version == "sparse" and not moment.restored:
            # der letzte Haltepunkt ist die letzte Rücknahme an der Wurzel: darüber gibt es keine Ebene
            after = ("an der Wurzel endet die Suche." if e6_step == len(moments(version)) - 1
                     else "erst die Ebene darüber stellt wieder her.")
            st.markdown(f"**Nach der Rücknahme von O{moment.option + 1}:** kein Zurückschreiben, denn es war die letzte Option "
                        f"dieses Zustands; {after}")
        elif version == "sparse":
            st.markdown(f"**Nach der Rücknahme von O{moment.option + 1}:** die gemerkten Längen sind zurückgeschrieben; die "
                        "Einträge bleiben vertauscht.")
        elif version == "mengen":
            st.markdown(f"**Nach der Rücknahme von O{moment.option + 1}:** die aufbewahrten Mengen sind wieder eingetragen.")
        else:
            st.markdown(f"**Nach der Rücknahme von O{moment.option + 1}:** die Verweise sind wieder eingehängt.")
        st.dataframe(V.moment_table(version, hand_puzzle, moment.snapshot), hide_index=True, width="stretch")
        if version == "links":
            st.markdown("Verweise aller Einträge (ein ausgehängter Eintrag behält seine alten Nachbarn):")
            st.dataframe(V.pointer_table(moment.snapshot), hide_index=True, width="stretch")
        elif version == "mengen":
            kept = ", ".join(f"{hand_puzzle.problem.items[i]}: {{{', '.join(f'O{o + 1}' for o in s)}}}"
                             for i, s in moment.snapshot["aside"]) or "keine"
            st.markdown(f"Aufbewahrte Mengen (Stapel, die oberste zuletzt): {kept}")
        else:
            names = hand_puzzle.problem.items
            st.markdown("Item-Feld: aktiv " + " ".join(names[i] for i in moment.snapshot["active"])
                        + " | inaktiv " + (" ".join(names[i] for i in moment.snapshot["inactive"]) or "keine")
                        + ". Optionen werden in der Reihenfolge des Felds probiert.")
st.caption("Alle drei Reiter zeigen denselben Haltepunkt ihrer eigenen Suche. Die Sparse Sets probieren in der Reihenfolge "
           "ihrer Felder; hier ist deshalb ab der dritten gesetzten Option eine andere an der Reihe.")

st.markdown("**Teil b: Zählstände**")
e6 = selectbox("Aufgabe", "e6", C.E6_TASKS)
with st.spinner("Rechne die drei Fassungen (wenige Sekunden, je nach Rechner) ..."):
    comparison = dlx_values(e6)
st.dataframe(V.dlx_table(comparison), hide_index=True, width="stretch")
ratios = access_ratios(comparison)
st.caption(("Vorgerechnet (tools/axu_make_tables.py). " if e6 in C.E6_FROZEN else "")
           + "Zugriffe in zwei Zählmodellen (A: jede gelesene oder geschriebene Zelle; B: je Datensatz und Schritt), siehe "
           "📐 unten; die Mengen-Fassung ist nicht modelliert, weil sie Mengen von Python benutzt. Sie kopiert keine "
           "Item-Mengen, sondern bewahrt je zugedecktem Item die entfernte Menge auf (die kleine Menge der offenen primären Items "
           f"bildet sie je Knoten neu). Verhältnis Sparse Sets zu Links: A {fmt_dec(ratios['A'], 3)}, "
           f"B {fmt_dec(ratios['B'], 3)}. Laufzeiten werden nicht verglichen: Sie sagen hier nur etwas über Python.")
show(verdict_dlx(comparison))
position_nodes = tables()["dlx"]["lage_gleichstand"][e6]
basis_nodes = comparison["links"]["nodes"]
position_text = (f"ergeben sich {fmt_int(position_nodes)} statt {fmt_int(basis_nodes)} Knoten" if position_nodes != basis_nodes
                 else f"bleibt es hier bei {fmt_int(basis_nodes)} Knoten")
st.caption(f"Warum die Reihenfolge zählt: Gewinnt bei den Sparse Sets bei gleicher Länge nicht die kleinste Item-Nummer, "
           f"sondern das erste Item im vertauschten Feld, {position_text} (vorgerechnet). Anders, nicht durchweg besser oder "
           "schlechter.")
st.info(
    "🪤 **Falle: „Dancing Links macht die Suche exponentiell schneller.“** Die Links ändern den Suchbaum nicht: In allen drei "
    "Fassungen ist die Knotenzahl dieselbe. Sie machen das Löschen und Zurücknehmen billig; die Laufzeit folgt im Wesentlichen "
    "den Aushängungen (Knuth 2000). Den großen Faktor auf die Knotenzahl bringt bei Knuth die Wahl des Items: beim 6×10 mit "
    "dem X-Teil in einem Viertel 902 631 Knoten, wenn die kürzeste Liste gewählt wird, gegen 28 320 810 ohne diese Wahl "
    "(Knuth 2000, seine Zählweise und sein Modell)."
)

st.markdown("---")

# --- Grenzen ----------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme oder Grenze | Was daraus folgt | Wer setzt an |
|---|---|---|
| Alle Zahlen sind an **selbst gewählten Aufgaben** gezählt | Anteile und Faktoren gelten für diese Familien, Nummerierungen und Regeln, nicht allgemein | [Welches Item zuerst?]({REPO}item-wahl-demo) |
| **Knoten sind keine Laufzeit** | wie teuer ein Knoten ist, hängt an Datenstruktur, Sprache und Rechner | Experiment 6 zählt Aushängungen und Zugriffe |
| Klein heißt nicht leicht | schon die Frage, ob es **irgendeine** exakte Überdeckung gibt, ist **NP-vollständig**, selbst mit genau drei Items je Option (Knuth 2000, dort nach Garey und Johnson) | [Schätzer für Suchbaumgrößen]({REPO}knuth-schaetzer-demo) |
| Keine Symmetrie | gleiche Pflasterungen werden mehrfach gezählt | [Modellieren]({REPO}ueberdeckung-modellieren-demo) |
| Kein Gedächtnis | gleiche Restaufgaben werden neu gelöst | [Wann lohnt Merken?]({REPO}ueberdeckung-merken-demo) |
| Nur „genau einmal“ und „höchstens einmal“ | Farben, Vielfachheiten und Kosten fehlen | [Farben]({REPO}ueberdeckung-farben-demo), [Vielfachheiten]({REPO}ueberdeckung-vielfachheiten-demo), [Kosten]({REPO}gewichtete-ueberdeckung-demo) |
| Zugriffsmodelle sind **Zählmodelle** | kein Maß für Speicher oder Zwischenspeicher; die Sparse Sets sichern hier nicht bei erzwungenen Zügen, ohne diese Sonderbehandlung ist nichts gemessen | offen |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/exakte-ueberdeckung-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Items $I = P \cup S$ (primär, sekundär) und Optionen $O_1, \dots, O_m \subseteq I$, jede mit mindestens einem primären Item. Gesucht sind alle Auswahlen $T$ von Optionen, in denen jedes primäre Item genau einmal und jedes sekundäre höchstens einmal vorkommt.

| Symbol | Bedeutung |
|---|---|
| $I$, $P$, $S$ | alle, die primären und die sekundären Items |
| $O_o$ | Item-Menge der Option $o$ |
| $T$ | gewählte Optionen |
| $C$, $A$ | zugedeckte Items und noch wählbare Optionen eines Zustands |
| $L_i$ | Liste des Items $i$: die wählbaren Optionen, die $i$ enthalten |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/exakte-ueberdeckung-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Modell.** Gegeben: Items $I = P \cup S$ (primär, sekundär) und Optionen $O_1, \dots, O_m \subseteq I$, jede mit mindestens
einem primären Item. Gesucht: alle Auswahlen $T \subseteq \{1, \dots, m\}$ mit

| Symbol | Bedeutung |
|---|---|
| $I, P, S$ | alle, die primären und die sekundären Items |
| $O_o$ | Item-Menge der Option $o$ |
| $T$ | gewählte Optionen |
| $C, A$ | zugedeckte Items und noch wählbare Optionen eines Zustands |
| $L_i$ | Liste des Items $i$ in einem Zustand |
"""
    )
    st.markdown(r"$$\left|\{o \in T : i \in O_o\}\right| = 1 \quad \text{für alle } i \in P$$")
    st.markdown(r"$$\left|\{o \in T : i \in O_o\}\right| \le 1 \quad \text{für alle } i \in S$$")
    st.markdown(
        r"""
Als 0/1-Programm (OR-Schreibweise: Items sind Zeilen, Optionen Spalten, $a_{io} = 1$, wenn $i \in O_o$): $x \in \{0,1\}^m$
mit $\sum_o a_{io} x_o = 1$ für $i \in P$ und $\le 1$ für $i \in S$.

**Algorithmus X.** Ein Zustand ist $(C, A)$: $C$ die Items der gesetzten Optionen, $A$ alle Optionen ohne gemeinsames Item mit
einer gesetzten. Ist $P \subseteq C$, ist $T$ eine Lösung. Sonst ist die Liste eines offenen Items
"""
    )
    st.markdown(r"$$L_i = \{o \in A : i \in O_o\}, \qquad i^* = \arg\min_{i \in P \setminus C} \left|L_i\right|$$")
    st.markdown(
        r"""
(Gleichstand: kleinste Nummer), und für jede Option $o \in L_{i^*}$ in Nummernfolge folgt der Zustand
"""
    )
    st.markdown(r"$$\left(C \cup O_o,\ \{q \in A : O_q \cap O_o = \emptyset\}\right)$$")
    st.markdown(
        r"""
**Jede Auswahl höchstens einmal.** Verlängert von zwei verschiedenen Wegen der eine den anderen, ist seine Auswahl größer.
Sonst trennen sie sich zuerst in einem gemeinsamen Zustand, der zwei verschiedene Optionen $o, o'$ zum selben Item $i^*$ setzt. $o$ und $o'$ teilen $i^*$, also enthält keine konfliktfreie Auswahl
beide; die Zustände hinter $o$ und hinter $o'$ sind deshalb verschieden.

**Zählen.** Zustände = Knoten + 1 = Sackgassen + erzwungene + Verzweigungen + Lösungen.

**Aushängungen.** Wird Item $j$ zugedeckt, während die Optionen $A$ wählbar sind, wird für jede Option aus $A$ mit $j$ jeder
andere ihrer Einträge einmal ausgehängt; dazu zählt das Item selbst. Diese Zahl ist
"""
    )
    st.markdown(r"$$u_j(A) = 1 + \sum_{o \in A,\ j \in O_o} \left(\left|O_o\right| - 1\right)$$")
    st.markdown(
        r"""
und hängt nur vom Zustand ab, nicht von der Datenstruktur. Deshalb hängen alle drei Fassungen bei gleicher Folge des Zudeckens
gleich viele Einträge aus; die Reihenfolge der Items einer Option beim Zudecken ändert die Summe nicht.

**Zugriffsmodelle** (je Elementarschritt, von Hand gezählt; in Modell A sind die Schritte an Eintrag, Kopf, Tausch und
Sicherung an zählenden Listen geprüft, Zeile und Wahl nicht; die bisher kürzeste Länge gilt als gemerkt):

| Elementarschritt | Links A | Links B | Sparse Sets A | Sparse Sets B |
|---|---|---|---|---|
| Eintrag entfernen | 7 | 5 | 9 | 8 |
| Eintrag zurücknehmen | 7 | 5 | – (über die Länge) | – |
| Item zudecken (hin und zurück bei den Links) | 4 + 4 | 3 + 3 | 6 | 6 |
| Zeile der zugedeckten Liste (je Richtung) | 1 | 1 | 1 | 1 |
| Wahl: je angesehenes Item | 2 | 1 | 1 aktiv, 1 mehr für ein primäres | 1, 1 |
| Länge sichern / zurückschreiben | – | – | 4 / 3 | 3 / 2 |

**Literatur.** D. E. Knuth, „Dancing Links“, 2000, [arXiv:cs/0011047](https://arxiv.org/abs/cs/0011047) (Algorithmus X, die
verketteten Listen, Wahl der kürzesten Spalte). Die Idee des Zurücknehmens stammt laut Knuth von Hitotumatu und Noshita (1979;
Original nicht gelesen). Heutige Fassung mit Items und Optionen: Knuth, TAOCP, Vorabheft zu Dancing Links (2019; nicht am
Druck geprüft). Die Idee der Sparse Sets für diese Suche: Knuths „Dancing Cells“ (Vorabheft 7a; nicht eingesehen, nicht
nachgebaut).
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html)."
)

sync_query_params({key: st.session_state[key] for key in ("e1", "e1_step", "e2", "e3", "e3_mode", "e4", "e4_mode", "e4_seed",
                                                         "e5", "e6", "e6_step")})
