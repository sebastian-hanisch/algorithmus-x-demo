"""Zwei Zählmodelle für Speicherzugriffe, angewendet auf die Ereigniszähler von Dancing Links und Sparse Sets.

* Modell A: jede gelesene oder geschriebene Zelle eines Felds zählt 1.
* Modell B: je Datensatz (Eintrag, Item-Kopf, Protokollpaar) und Elementarschritt zählt Lesen bzw. Schreiben 1.

Je Elementarschritt sind die Konstanten von Hand abgezählt; ein Test prüft in Modell A die Schritte an Eintrag, Kopf, Tausch
und Sicherung an zählenden Listen gegen die Funktionen in `axu_links` und `axu_sparse`. Zeile und Wahl sind nur von Hand gezählt;
bei der Wahl gilt die bisher kürzeste Länge als gemerkt. Nicht gezählt sind in beiden Modellen und Fassungen der Gang durch die Einträge einer Option
und das Abschreiben der Optionsliste je Verzweigung. Zugriffe sind keine Laufzeit; Knuths eigene Zählung in Speicherzugriffen
(„mems“) ist hier nicht nachgebaut. Die Mengen-Fassung ist nicht modelliert."""

from __future__ import annotations

MODELS = ("A", "B")

# Links: ein Eintrag aushängen bzw. einhängen (je Richtung), eine Zeile der zugedeckten Liste, ein Kopf, eine gelesene Länge.
LINKS_COSTS = {
    "A": {"unlink": 7, "relink": 7, "row_cover": 1, "row_uncover": 1, "header_unlink": 4, "header_relink": 4, "length_read": 2},
    "B": {"unlink": 5, "relink": 5, "row_cover": 1, "row_uncover": 1, "header_unlink": 3, "header_relink": 3, "length_read": 1},
}
# Sparse Sets: ein Eintrag tauschen, eine Zeile, ein Item deaktivieren, je angesehenes aktives bzw. primäres Item, je
# gesichertes bzw. zurückgeschriebenes Paar. Ein Zurücknehmen einzelner Einträge gibt es nicht.
SPARSE_COSTS = {
    "A": {"remove": 9, "row": 1, "header": 6, "choose_active": 1, "choose_primary": 1, "save": 4, "restore": 3},
    "B": {"remove": 8, "row": 1, "header": 6, "choose_active": 1, "choose_primary": 1, "save": 3, "restore": 2},
}


def links_accesses(matrix, model: str) -> int:
    """Zugriffe nach einer vollständigen Suche: jedes Zudecken wird genau einmal zurückgenommen."""
    c = LINKS_COSTS[model]
    return (matrix.removed * (c["unlink"] + c["relink"]) + matrix.rows * (c["row_cover"] + c["row_uncover"])
            + matrix.headers * (c["header_unlink"] + c["header_relink"]) + matrix.lengths_read * c["length_read"])


def sparse_accesses(matrix, model: str) -> int:
    c = SPARSE_COSTS[model]
    return (matrix.removed * c["remove"] + matrix.rows * c["row"] + matrix.headers * c["header"]
            + matrix.choose_active * c["choose_active"] + matrix.choose_primary * c["choose_primary"]
            + matrix.saved_pairs * c["save"] + matrix.restored_pairs * c["restore"])
