# Algorithmus X und Dancing Links: jedes Ding genau einmal – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-algorithmus-x-demo.streamlit.app/)**

Konzept-Demo der Reihe „Exakte Überdeckung und Dancing Links“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“, der Einstieg in diese Reihe. Die weiteren Demos setzen an je einer Stelle derselben Suche an, zum Beispiel an der Wahl des Items ([item-wahl-demo](https://github.com/sebastian-hanisch/item-wahl-demo)) oder am Modell ([ueberdeckung-modellieren-demo](https://github.com/sebastian-hanisch/ueberdeckung-modellieren-demo)).

Gesucht sind Auswahlen, in denen **jedes Ding genau einmal** vorkommt (**exakte Überdeckung**; nicht die statistische Überdeckungswahrscheinlichkeit). Das Beispiel wächst von einer Matrix mit sechs Items und sieben Optionen, die sich von Hand nachrechnen lässt, über zwei kleine Pflasterungen (2×4 und 3×5) bis zu den zwölf Pentominos; dazu Dominos und n Damen.

## Warum dieses Problem

Pflasterungen, Damenstellungen oder Sudokus lassen sich als exakte Überdeckung schreiben. Algorithmus X durchsucht sie mit einer einfachen Regel, und an ihm lässt sich zählen, wie viele Auswahlen eine Suche ansieht und woran das liegt.

**Kernfrage:** Wie viele Auswahlen sieht die Suche an, und wovon hängt ab, ob sie klein bleibt?

**Kurz gesagt:** Algorithmus X sieht jede konfliktfreie Auswahl höchstens einmal; beim 6×6-Domino-Brett sieht er 25 695 von 2 989 126 727 an (Auswahlen samt der leeren, Standardregel). Bei kleinen Aufgaben ist der Anteil viel größer, beim Domino 2×3 sind es 40,9 %. Der große Sprung kommt davon, über ein Item zu verzweigen: Schon mit fester Item-Folge (immer das offene Item mit der kleinsten Nummer) sind es 33 094. Die Wahl der kürzesten Liste bringt auf den 18 Aufgaben von Experiment 2 gegenüber dieser festen Folge noch das 1,00- bis 2,16-Fache (nichts bei Domino 2×3, Domino 3×4 und 4 Damen, am meisten bei 10 Damen). Mit einer ungünstigen Folge wird es viel mehr: Beim Pentomino 3×20 mit zeilenweise nummerierten Feldern (lange Seite zuerst) bricht die feste Folge nach 20 000 000 Knoten ohne Ergebnis ab. Klein heißt nicht leicht: Schon die Frage, ob es überhaupt eine exakte Überdeckung gibt, ist NP-vollständig, selbst mit genau drei Items je Option (Knuth 2000, dort nach Garey und Johnson).

## Modell

* **Items** und **Optionen** (so nennt es Knuth; OR-Texte führen Items als Zeilen und Optionen als Spalten einer 0/1-Matrix). Jede Option ist eine Menge von Items. **Primäre** Items müssen in einer Lösung genau einmal vorkommen, **sekundäre** höchstens einmal; jede Option enthält mindestens ein primäres Item.
* **Algorithmus X:** Sind alle primären Items gedeckt, ist eine Lösung gefunden. Sonst ein offenes primäres Item wählen, jede Option seiner Liste nacheinander setzen, ihre Items zudecken, alle kollidierenden Optionen streichen, weitersuchen und zurücknehmen.
* **Standardregel:** das offene primäre Item mit der kürzesten Liste, bei Gleichstand die kleinste Item-Nummer; Optionen in Nummernfolge; eine leere Liste beendet den Zweig. Die Regel ändert nie die Lösungsmenge, nur den Aufwand (Knuth 2000).
* **Zähleinheit Knoten** = gesetzte Optionen, ohne die Wurzel (Knuth zählt die Wurzel mit). **Zustände** = Knoten + 1 = Sackgassen (Länge 0) + erzwungene (Länge 1) + Verzweigungen (Länge ab 2) + Lösungen.
* **Angesehene Auswahlen** (Experiment 2) sind die Zustände, also samt der leeren Auswahl.
* **Nummerierung:** Pflasterungen: Felder spaltenweise (bei den Rechtecken hier die kurze Seite zuerst), danach die Teile, bei den Pentominos alphabetisch (F, I, L, N, P, T, U, V, W, X, Y, Z). Optionen je Teil: Lagen in sortierter Folge, dann Ankerzeile, dann Ankerspalte. Pentomino mit „V in einer Lage“: Das V-Teil bekommt nur eine seiner vier Lagen; auf den vier nicht quadratischen Rechtecken (3×20 bis 6×10) bricht das die vier Brettsymmetrien. Domino: je Feld erst der Stein nach unten, dann der nach rechts. n Damen: erst die Reihen, dann die Spalten (primär), die Diagonalen sekundär.

Formeln und die Zählung der Aushängungen stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Baustein | Was er tut |
|---|---|
| Algorithmus X auf Bitmasken | die Suche; je Option die Menge der kollidierenden Optionen vorberechnet, Zurücknehmen = alten Zustand weiterverwenden |
| Zählen der konfliktfreien Auswahlen | eigener Weg ohne die Suche: Items in fester Folge; das kleinste nicht gesperrte Item bleibt frei oder wird von einer Option belegt, deren kleinstes Item es ist; gemerkt je Menge gesperrter Items |
| Gegenprobe in Experiment 1 | alle 128 Teilmengen (Handmatrix) bzw. alle Auswahlen mit je einer Legung pro Teil (2×4: 768, 3×5: 3 072) |
| Dancing Links | dieselbe Suche; je Item eine doppelt verkettete Liste. Ein ausgehängter Eintrag behält seine Verweise und wird allein daraus wieder eingehängt |
| Mengen, inkrementell | dieselbe Suche; je Item eine Menge, die entfernte Menge wird aufbewahrt, nicht kopiert |
| Sparse Sets | dieselbe Suche; je Item ein Feld mit gültiger Länge, Löschen durch Tauschen mit dem letzten, Zurücknehmen durch zurückgeschriebene Längen. Gesichert wird nur bei Verzweigungen (mindestens zwei Optionen). Eigene Fassung der Idee, die Knuth im Vorabheft 7A (Fassung vom Dezember 2024) als „Dancing Cells“ behandelt, ein Name, den nach Knuth Christine Solnon vorgeschlagen hat; sein Programm ist nicht nachgebaut |
| Zwei Zählmodelle für Speicherzugriffe | Modell A: jede gelesene oder geschriebene Zelle zählt 1; Modell B: je Datensatz und Elementarschritt zählt Lesen bzw. Schreiben 1. Die Konstanten stehen im 📐-Expander; in Modell A sind die Schritte an Eintrag, Kopf, Tausch und Sicherung an zählenden Listen gegen die Funktionen geprüft, Zeile und Wahl von Hand gezählt (die bisher kürzeste Länge gilt als gemerkt). Mengen sind nicht modelliert |

**Schwere Läufe sind vorgerechnet** (`axu_tabellen.json`, Erzeuger `tools/axu_make_tables.py` mit `--check`) und in der App so gekennzeichnet: die Leiter für 9 und 10 Damen und das 3×20, die Zähler für 5×12 und 6×10 (die für 4×15 liegen zur Prüfung dabei, die App rechnet sie auf Klick), der Abbruch bei zeilenweiser Nummerierung, die Domino-Untersuchung, die Verteilungen in Experiment 4 und die Fassungen am 3×20. Alle Werte sind ganzzahlige Zählungen, ohne Zeiten.

## Befunde (gemessen, keine Behauptungen)

| Frage | Befund | Test |
|---|---|---|
| Sieht die Suche eine Auswahl doppelt? | Nein. Verlängert ein Weg den anderen, ist seine Auswahl größer; sonst trennen sich zwei Wege an einem gemeinsamen Zustand mit zwei Optionen zum selben Item, die sich ausschließen (Argument); geprüft an 100 Zufallsaufgaben und fünf Aufgaben der App | `test_oracle_algorithmus_x.py` |
| Wie viel sieht sie an? | siehe Leiter unten | `test_claims.py` |
| Woher kommt der Sprung? | Auf allen 18 Aufgaben von Experiment 2 ist der Schritt von „konfliktfrei“ zur festen Folge größer als der von der festen Folge zur kürzesten Liste | `test_claims.py` |

### Die Leiter in einer Zähleinheit (Auswahlen samt der leeren)

| Aufgabe | Optionen m | konfliktfrei | feste Item-Folge | Standardregel | Lösungen |
|---|---|---|---|---|---|
| Handmatrix | 7 | 20 | 9 | 7 | 2 |
| 2×4 mit drei Teilen | 28 | 129 | 22 | 18 | 4 |
| 3×5 mit L, T, Y | 44 | 93 | 18 | 16 | 4 |
| Domino 2×3 | 7 | 22 | 9 | 9 | 3 |
| Domino 3×4 | 17 | 823 | 41 | 41 | 11 |
| Domino 4×4 | 24 | 10 012 | 146 | 133 | 36 |
| Domino 4×6 | 38 | 1 453 535 | 1 179 | 1 061 | 281 |
| Domino 6×6 | 60 | 2 989 126 727 | 33 094 | 25 695 | 6 728 |
| 6 Damen | 36 | 2 635 | 153 | 111 | 4 |
| 8 Damen | 64 | 118 969 | 2 057 | 1 199 | 92 |
| 9 Damen | 81 | 915 442 | 8 394 | 4 663 | 352 |
| 10 Damen | 100 | 7 535 369 | 35 539 | 16 448 | 724 |
| Pentomino 3×20, V in einer Lage | 1 182 | 14 756 386 006 736 | 39 047 | 21 803 | 2 |

* Der Anteil der konfliktfreien Auswahlen, den die Standardregel ansieht, fällt in dieser Tabelle beim Domino von 40,9 % (2×3) auf 0,00086 % (6×6); bei den n Damen fällt er von 19,5 % (n = 4, nur in der App) auf 0,22 % (n = 10); beim 3×20 sind es rund 1,5·10⁻⁷ %.
* Bei den n Damen ist die feste Folge hier reihenweises Backtracking; 153, 2 057 und 35 539 Zustände (n = 6, 8, 10) nennt auch die README der [knuth-schaetzer-demo](https://github.com/sebastian-hanisch/knuth-schaetzer-demo) (anderer Code).

### Die drei Fälle hängen an der Aufgabe (Standardregel, Anteile an allen Zuständen)

| Aufgabe | Zustände | Sackgasse | erzwungen | Verzweigung | Lösungen |
|---|---|---|---|---|---|
| Domino 6×6 | 25 695 | 0 % | 47,6 % | 26,2 % | 6 728 |
| 8 Damen | 1 199 | 21,2 % | 50,9 % | 20,3 % | 92 |
| 10 Damen | 16 448 | 24,4 % | 49,8 % | 21,4 % | 724 |
| Pentomino 3×20 | 21 803 | 70,6 % | 9,7 % | 19,7 % | 2 |
| Pentomino 4×15 | 380 446 | 68,4 % | 10,6 % | 20,9 % | 368 |
| Pentomino 5×12 | 871 976 | 66,6 % | 11,6 % | 21,7 % | 1 010 |
| Pentomino 6×10 | 1 625 067 | 65,6 % | 12,0 % | 22,3 % | 2 339 |

(Pentominos mit V in einer Lage.) Die erste Lösung steht auf den vier Rechtecken nach 2 214 (3×20), 4 892 (4×15), 6 473 (5×12) und 6 904 (6×10) Knoten fest.

* **Volle Domino-Rechtecke:** Auf 85 Brettern (beide Ausrichtungen, Seiten a und b mit 2 ≤ a ≤ 6, a ≤ b, a·b gerade und höchstens 48) gibt es unter der Standardregel **mit der spaltenweisen Nummerierung dieser Demo keine Sackgasse**. Das hängt an der Nummerierung: Mit zufällig umnummerierten Feldern (die 100 Läufe aus Experiment 4) hat das 6×6 in 86 von 100 Läufen Sackgassen, bis zu 429. Gemessen, nicht bewiesen; mit fester Folge nicht untersucht. Sackgassen zeigt die Demo deshalb an Damen und Pentominos.
* **Kleine Bretter zum Nachrechnen:** Das 2×4 mit Monomino, L-Tromino und L-Tetromino hat 28 Optionen und braucht 17 Knoten. Beim 3×5 sind von den 220 Dreierauswahlen der Pentominos 7 lösbar; L, T, Y braucht darunter die wenigsten Knoten (15) und hat die wenigsten Optionen (44, ebenso viele wie L, N, V).
* **Die Handmatrix** (A bis F; O1 = {A,B}, O2 = {A,C}, O3 = {A,D}, O4 = {A,E}, O5 = {B,C}, O6 = {D,F}, O7 = {E,F}): 6 Knoten, 7 Zustände (1 Sackgasse, 2 erzwungen, 2 Verzweigungen, 2 Lösungen {O3,O5,O7} und {O4,O5,O6}); von 128 Teilmengen sind 20 konfliktfrei. Mit fester Item-Folge: 8 Knoten (2 Sackgassen, 4 erzwungen, 1 Verzweigung).

### Was darf man umstellen? (je 100 Läufe, Zufalls-Seeds 2100 bis 2199, SplitMix64)

| Aufgabe | Optionen mischen: Knoten (alle Lösungen) | bis zur ersten Lösung | Items umnummerieren: Knoten (alle Lösungen) |
|---|---|---|---|
| Domino 6×6 (25 694) | 100 von 100 gleich | immer 18 | 25 536 bis 27 540, 100 von 100 anders |
| 8 Damen (1 198) | 100 von 100 gleich | 8 bis 60, Median 12 (ohne Mischen 64) | 913 bis 1 156, 100 von 100 anders, alle unter 1 198 |
| Pentomino 3×20 (21 802) | 100 von 100 gleich | 1 469 bis 17 457, Median 9 295 (ohne Mischen 2 214) | 20 134 bis 24 337, 100 von 100 anders |

* Beim vollständigen Durchsuchen ändert die Folge der Optionen die Knotenzahl nicht (das gewählte Item und seine Liste als Menge hängen nur vom Zustand ab). Für die erste Lösung kann sie zählen (beim Domino 6×6 blieb es in allen 100 Läufen bei 18 Knoten).
* Die Item-Nummern wirken über den Gleichstand: **„Die Aufgabe braucht N Knoten“ ist ohne Item-Folge keine Eigenschaft der Aufgabe.** Mit der Standardregel wirkt sie bei der Handmatrix nicht (alle 720 Folgen: 6 Knoten; alle 5 040 Optionsfolgen: 6 Knoten, erste Lösung nach 3 oder 4). Beim 2×4 und 3×5 änderte keiner der 100 Läufe die Knotenzahl.
* Dass bei 8 Damen alle 100 Umnummerierungen unter 1 198 liegen, ist ein Hinweis, dass die Standardfolge (Reihen, dann Spalten) hier nicht optimiert ist; mehr folgt daraus nicht.

### Wie viele Lösungen hat das Brett?

Algorithmus X zählt Mengen von Optionen. Beim 2×4 und beim 3×5 meldet er **4 Lösungen für eine Pflasterung** (Drehen und Spiegeln des Rechtecks). Beim 3×20 mit allen Lagen aller Teile sind es **8 Lösungen, 2 bis auf Drehen und Spiegeln**; mit V in einer Lage findet er 2. Jede Lösungszahl braucht deshalb den Zusatz „alle“ oder „bis auf Symmetrie“.

### Zurücknehmen: Dancing Links gegen faire Gegner (vollständige Suche, Standardregel)

| Aufgabe | Knoten | Aushängungen (alle drei) | Sicherungswerte Sparse Sets (gesamt / höchstens gleichzeitig) | Zugriffe Sparse ÷ Links, Modell A / B |
|---|---|---|---|---|
| Handmatrix | 6 | 22 | 16 / 16 | 0,883 / 1,099 |
| 8 Damen | 1 198 | 21 121 | 15 758 / 370 | 0,971 / 1,179 |
| 10 Damen | 16 447 | 308 947 | 271 320 / 688 | 1,015 / 1,231 |
| Domino 6×6 | 25 694 | 95 296 | 89 250 / 646 | 0,942 / 1,181 |
| Pentomino 3×20 | 21 802 | 7 682 880 | 306 376 / 880 | 0,665 / 0,821 |

* **Gleich viele Aushängungen.** Wird Item j zugedeckt, wird für jede noch wählbare Option mit j jeder andere ihrer Einträge einmal entfernt; dazu zählt das Item selbst. Die Zahl hängt nur vom Zustand ab, nicht von der Datenstruktur (Beweis im 📐-Expander, dazu alle drei Fassungen auf 300 Zufallsaufgaben und sechs Aufgaben der App gegen eine Rechnung allein aus Mengen).
* **Was die Links trennt:** Zurücknehmen allein aus dem ausgehängten Eintrag, ohne Sicherungsprotokoll, und die Listen stehen danach in genau der alten Reihenfolge. Auch die Mengen-Fassung kopiert für die Rücknahme keine Item-Mengen (je zugedecktem Item bewahrt sie die entfernte Menge auf; die kleine Menge der offenen primären Items bildet sie je Knoten neu); die Sparse Sets schreiben Längen und stellen die Mengen wieder her, aber nicht ihre Reihenfolge.
* **Welche Fassung weniger Zellen anfasst, hängt am Zählmodell und an der Aufgabe:** Bei Handmatrix, 8 Damen und Domino 6×6 kippt die Antwort zwischen Modell A und B; bei 10 Damen liegen in beiden die Links vorn, beim 3×20 in beiden die Sparse Sets.
* **Die Reihenfolge hat Folgen.** Gewinnt bei den Sparse Sets bei gleicher Länge das erste Item im vertauschten Feld statt der kleinsten Nummer, ergeben sich 6 (Handmatrix), 1 102 statt 1 198 (8 Damen), 14 865 statt 16 447 (10 Damen), 26 577 statt 25 694 (Domino 6×6) und 21 789 statt 21 802 Knoten (3×20): anders, nicht durchweg besser oder schlechter. Probieren die Sparse Sets die Optionen in Feldfolge, steht die erste Lösung nach 36 statt 64 (8 Damen), 91 statt 29 (10 Damen) und 1 848 statt 2 214 Knoten (3×20) fest.
* **Falle „Dancing Links macht die Suche exponentiell schneller“:** Die Links ändern den Suchbaum nicht. Den großen Faktor auf die Knotenzahl bringt bei Knuth die Wahl der kürzesten Liste: beim 6×10 mit dem X-Teil in einem Viertel 902 631 Knoten gegen 28 320 810 ohne diese Wahl (Knuth 2000, seine Zählweise und sein Modell, hier nicht nachgemessen).

### Gegenproben gegen veröffentlichte Zahlen

* Dominopflasterungen 2×2, 4×4, 6×6: 2, 36, 6 728 (OEIS A004003); n Damen für n = 1 bis 11 (OEIS A000170).
* Pentomino 3×20: 2 Pflasterungen bis auf Symmetrie, 8 insgesamt (Knuth, TAOCP, Vorabheft 5C zu Dancing Links, Fassung vom September 2019: 8 Lösungen, 2 mit dem V-Teil in fester Lage).
* Knuth 2000, n Damen mit seiner „Orgelpfeifen“-Folge (Reihen und Spalten abwechselnd von der Mitte aus): **die Knotenzahlen samt Wurzel stimmen** (13, 93, 1 049 und 211 716 für n = 4, 6, 8, 12). Seine **Update-Zahlen** werden nicht erreicht: Ohne die vier Eckdiagonalen zählt diese Fassung 181, 1 471, 16 488 und 3 554 759 statt 183, 1 497, 16 680 und 3 594 752; mit ihnen 195, 1 548, 16 968 und 3 601 634. Die Ursache ist offen.

## Ehrliche Grenzen

* Alle Zahlen sind an selbst gewählten Aufgaben gezählt. Anteile und Faktoren gelten für diese Familien, diese Nummerierungen und diese Wahlregeln; ein allgemeiner Satz über „die kürzeste Liste“ folgt daraus nicht.
* Knoten sind keine Laufzeit. Die Demo vergleicht keine Sekunden: Sie wären nur eine Aussage über CPython.
* Die Zugriffsmodelle sind Zählmodelle, keine Messung von Speicher oder Zwischenspeicher. Die Sparse Sets sichern bei erzwungenen Zügen nicht; ohne diese Sonderbehandlung ist nichts gemessen. Der Gang durch die Einträge einer Option und das Abschreiben der Optionsliste je Verzweigung sind in beiden Modellen nicht gezählt.
* 4×15 bis 6×10 sind nur mit der Standardregel gezählt; konfliktfreie Auswahlen sind dort nicht bestimmt. Die Zahl der konfliktfreien Auswahlen des 3×20 stammt aus nur einem Rechenweg (dem Zählen mit Merken); er ist an 300 Zufallsaufgaben und an der Handmatrix gegen alle Teilmengen geprüft.
* Dass die kleinen Aufgaben leicht sind, ist kein Gegenbeleg zur NP-Vollständigkeit.

## Befunde und Korrekturen gegenüber früheren Rechnungen

* **„Dancing Links fasst weniger an“ stimmt gegen faire Gegner nicht.** Eine frühere Rechnung verglich die Aushängungen mit den angefassten Einträgen einer Fassung, die die Restmatrix je Knoten neu aufbaut: verschiedene Zähleinheiten gegen einen schwachen Gegner. Gegen die inkrementellen Mengen und die Sparse Sets sind es gleich viele Aushängungen.
* **Der Wert „Gleichstand nach Lage“ am 3×20 hängt auch an der Folge der Items innerhalb einer Option.** Eine frühere Rechnung ordnete die Items einer Pentomino-Option nach Zeile und Spalte der Lage und kam auf 21 928 Knoten (erste Lösung mit Feldfolge nach 4 734); hier sind die Items nach Nummer sortiert: 21 789 und 1 848. Beide Werte sind mit der jeweiligen Folge nachgerechnet (`test_claims.py`). Knoten, Aushängungen und Sicherungswerte bei Gleichstand nach Nummer ändern sich dadurch nicht.
* **Median bis zur ersten Lösung** beim Mischen der Optionen am 3×20: 9 295 (Mittel der beiden mittleren von 100 Werten); eine frühere Rechnung nannte den oberen mittleren Wert 9 564.

## Code-Struktur des Kerns

Der Rechenkern ist klein, braucht nur die Standardbibliothek und lässt sich in andere Projekte kopieren (ein Test prüft die Importe von `axu_core`, `axu_instanzen`, `axu_leiter`, `axu_symmetrie`, `axu_rng` und `axu_links`). Items und Optionen sind ab 0 nummeriert, die ersten `n_primary` Items sind primär.

**`axu_core.py`** (Algorithmus X auf Bitmasken):

* **Problem:** `Problem(items, n_primary, options)` (Item-Namen, Zahl der primären, je Option ein Tupel von Item-Nummern; mindestens ein primäres Item je Option, sonst `ValueError`); `make_problem(primary_names, secondary_names, option_names)`; unabhängiger Prüfer `is_exact_cover(problem, selection)`.
* **Masken und Zustand:** `build_masks(problem) -> Masks(lists, conflicts, covers, primary, all_options)`; `State(active, covered)`; `root_state`, `is_solved`, `open_items`, `list_length`, `candidates(masks, state, item)` (Nummernfolge), `apply_option(masks, state, option) -> State` (der alte Zustand bleibt, Zurücknehmen = ihn weiterverwenden), `bits(mask)`.
* **Wahlregel:** eine Funktion `(masks, state, allowed) -> (item, length)` mit `allowed != 0`; mitgeliefert `choose_smallest` (Standardregel) und `choose_first` (feste Folge), unter den Namen `"smallest"` und `"first"` in `RULES`. Eigene Regeln werden als Funktion übergeben.
* **Wählbare Items:** `choose_item(masks, state, rule, branch_mask)` wendet die Regel auf die offenen primären Items aus `branch_mask` an; ist keines offen, auf alle offenen primären (sonst gingen Lösungen verloren). Items außerhalb werden vorher nicht auf Leere geprüft. In `solve` und `trace` heißt der Parameter `branch_items` (Liste von Nummern, `None` = alle).
* **Fälle:** `classify(length)` → `DEAD`, `FORCED`, `BRANCH`; `SOLUTION` für den Lösungszustand.
* **Suche und Knotenbudget:** `solve(problem, rule="smallest", branch_items=None, node_budget=None, first_only=False, store_limit=0)`. `node_budget`: höchstens so viele Knoten, danach `aborted=True` (alle Zahlen dann Untergrenzen). `store_limit`: so viele Lösungen aufheben, `None` = alle.
* **Zählergebnis:** `Result(nodes, solutions, dead_ends, forced, branchings, max_depth, aborted, first_solution_nodes, found)`, dazu `states` (= Knoten + 1) und `share(kind)`. `Counter` und `Stop` benutzen auch die anderen Fassungen der Suche.
* **Aufzeichnung für die Schritt-Ansicht:** `trace(problem, rule, branch_items, max_frames=2000) -> Trace(frames, truncated)`; je Zustand ein `Frame(number, parent, via, chosen, state, item, length, kind, options)`; `trace_steps(trace)` liefert die Zeilen zum Nachrechnen (`Step(depth, item, length, kind, option)`).

**Weitere Kern-Module:**

* `axu_instanzen.py` (Instanzenbauer): `Puzzle(problem, kind, rows, cols, cells, pieces)` mit `option_cells` und `option_piece`; `handmatrix()`, `polyomino(rows, cols, shapes, one_lage=(), numbering="columns"|"rows")`, `pentomino(rows, cols, fix_v=True, numbering=…)`, `domino(rows, cols, removed=())`, `queens(n)`; Bausteine `parse_shape`, `orientations`, `placements`; Umstellen `shuffled_options(problem, rng)`, `renumber_items(problem, order)`, `shuffled_items(problem, rng)`.
* `axu_leiter.py`: `count_conflict_free(problem, memo_limit=None)`, `count_all_subsets(problem)`.
* `axu_symmetrie.py`: `picture(rows, cols, labelled_cells)`, `board_images`, `canonical`, `symmetry_classes(pictures)` (4 Symmetrien beim Rechteck, 8 beim Quadrat).
* `axu_links.py`: `LinksMatrix(problem)` mit `cover(i)`, `uncover(i)`, `choose()`, `lists()`, Zählern `removed`, `rows`, `headers`, `lengths_read`, `updates`; `search(matrix, first_only, node_budget, observer) -> Result`.
* `axu_rng.py`: SplitMix64 (aus der Vorlage übernommen; `shuffle`, `below`).

Die App-Schicht (`axu_aufgaben.py`, `axu_evaluation.py`, `axu_visualization.py`, `axu_ansicht.py`, `axu_constants.py`, `axu_presets.py`) gehört nicht zum Kern.

## Tests

304 Tests, Laufzeit seriell etwa zwei bis drei Minuten:

* **Handrechnung je Einheit** an der Handmatrix: Kern (`test_core.py`), Aufgabenbauer, Leiter und Symmetrie (`test_instanzen.py`), die drei Fassungen und die Zugriffskonstanten an zählenden Listen (`test_dlx.py`).
* **Orakel** (`test_oracle_algorithmus_x.py`): Lösungen und konfliktfreie Auswahlen gegen alle Teilmengen; Knoten, Fälle und Aushängungen gegen eine zweite Suche auf Python-Mengen (300 Zufallsaufgaben mit sekundären Items); jede angesehene Auswahl konfliktfrei und nur einmal; Pflasterungen gegen das Kreuzprodukt der Legungen; Domino gegen eine Spaltenprofil-Rechnung; OEIS- und Knuth-Zahlen.
* **Eigenschaften** (`test_eigenschaften_algorithmus_x.py`): Mischen ändert weder Knoten noch Lösungen, Umnummerieren nicht die Lösungen, eine zusätzliche Option entfernt keine Lösung, gleicher Zufalls-Seed in zwei Prozessen.
* **Randfälle, Verdikte, Presets, Layout, AppTest** (jede Aufgabe jedes Experiments, jeder Zustand und Haltepunkt, jedes Preset).
* **Claims** (`test_claims.py`): die Zahlen dieses README. Die Leiter wird live nachgerechnet, außer 10 Damen (vorgerechnet; geprüft mit `tools/axu_make_tables.py --check`); ebenso nur mit `--check` geprüft: der Abbruch nach 20 000 000 Knoten, 5×12 und 6×10 und die vollständigen 100-Läufe-Verteilungen (im Test: Stichproben).

Alle vorgerechneten Werte prüft `python tools/axu_make_tables.py --check` (einige Minuten).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit sechs Experimenten |
| `axu_core.py` | Kern: Algorithmus X, Wahlregeln, Zählergebnis, Aufzeichnung |
| `axu_instanzen.py` | Aufgabenbauer und Umstellen |
| `axu_leiter.py` | konfliktfreie Auswahlen zählen |
| `axu_symmetrie.py` | Gleichheit von Pflasterungen durch Drehen und Spiegeln |
| `axu_links.py` | Dancing Links |
| `axu_mengen.py` | inkrementell geführte Mengen |
| `axu_sparse.py` | Sparse Sets |
| `axu_zugriffe.py` | die beiden Zählmodelle |
| `axu_rng.py` | SplitMix64 |
| `axu_aufgaben.py` | Aufgaben der App und die Läufe für App und Tabellen |
| `axu_ansicht.py` | Haltepunkte der drei Fassungen, Baum-Koordinaten |
| `axu_evaluation.py` | Verdikte als reine Funktionen, Zahlformate |
| `axu_visualization.py` | Plotly-Abbildungen und Tabellen |
| `axu_pdf_export.py` | PDF zu Experiment 1 |
| `axu_constants.py` | Aufgaben, Grenzen, Farben, Presets |
| `axu_presets.py` | Permalink, Presets, Zufalls-Seed |
| `axu_layout.py` | fester Kopf |
| `axu_tabellen.json` | vorgerechnete Zählungen |
| `tools/axu_make_tables.py` | Erzeuger der Tabellen mit `--check` |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; dazu pytest |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

* Ein Regler für die Wahlregel: Welches Item man nimmt, ist die Frage von [item-wahl-demo](https://github.com/sebastian-hanisch/item-wahl-demo). Hier gibt es nur die Standardregel und die feste Item-Folge als Vergleichsspalte.
* Symmetriebrechung und das Streichen unbrauchbarer Lagen ([ueberdeckung-modellieren-demo](https://github.com/sebastian-hanisch/ueberdeckung-modellieren-demo)), Merken gleicher Restaufgaben ([ueberdeckung-merken-demo](https://github.com/sebastian-hanisch/ueberdeckung-merken-demo)), Farben, Vielfachheiten und Kosten.
* Ein Schätzer für Suchbaumgrößen ([knuth-schaetzer-demo](https://github.com/sebastian-hanisch/knuth-schaetzer-demo)).
* Eine Fassung, die die Restmatrix je Knoten kopiert oder neu aufbaut: Ihre Zähleinheit lässt sich nicht mit Aushängungen verrechnen.
* Zugriffsmodelle für die Mengen und die Bitmasken (Bitmasken rechnen in Maschinenwörtern, einer eigenen Einheit), Knuths Zählung in Speicherzugriffen, Sparse Sets ohne Sonderbehandlung erzwungener Züge.
* Statt eines Wahlfelds für die Fassung zeigt Experiment 6 alle drei Fassungen als Reiter, jede gleich ausführlich.

## Lokal ausführen

Entwickelt und getestet mit Python 3.14; die CI läuft mit Python 3.12.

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

Gebaut mit Streamlit, Plotly, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html).
