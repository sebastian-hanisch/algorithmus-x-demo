"""Erzeugt die eingefrorenen Tabellen `axu_tabellen.json` (alles Zählungen, ohne Zeiten, auf jeder Plattform gleich).

    python tools/axu_make_tables.py                 # alle Teile rechnen und schreiben (einige Minuten)
    python tools/axu_make_tables.py --check         # alle Teile neu rechnen und mit der Datei vergleichen
    python tools/axu_make_tables.py --check --teil domino --teil dlx   # nur einzelne Teile

Teile: leiter, pento, lange_seite, domino, mischen, dlx."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import axu_aufgaben as T  # noqa: E402
import axu_constants as C  # noqa: E402


def teil_leiter() -> dict:
    return {key: T.ladder(key) for key in C.E2_FROZEN}


def teil_pento() -> dict:
    """Vollständige Suche mit Standardregel auf den Rechtecken, die die App nicht (oder nur auf Klick) live rechnet."""
    out = {}
    for key in C.E3_ON_CLICK + C.E3_FROZEN:
        result = T.cases(key)
        result.pop("found")
        out[key] = result
    return out


def teil_lange_seite() -> dict:
    return T.long_side_run()


def teil_domino() -> dict:
    return T.domino_survey()


def teil_mischen() -> dict:
    return {key: {mode: T.mix_distribution(key, mode) for mode in C.E4_MODES} for key in C.E4_TASKS}


def teil_dlx() -> dict:
    out = {key: T.dlx_comparison(key) for key in C.E6_FROZEN}
    out["lage_gleichstand"] = {key: T.sparse_position_tie(key) for key in C.E6_TASKS}
    return out


TEILE = {"leiter": teil_leiter, "pento": teil_pento, "lange_seite": teil_lange_seite, "domino": teil_domino,
         "mischen": teil_mischen, "dlx": teil_dlx}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Eingefrorene Tabellen erzeugen oder prüfen")
    parser.add_argument("--check", action="store_true", help="neu rechnen und mit der Datei vergleichen, nichts schreiben")
    parser.add_argument("--teil", action="append", choices=list(TEILE), help="nur diese Teile")
    args = parser.parse_args(argv)
    teile = args.teil or list(TEILE)
    stored = json.loads(C.TABLES_PATH.read_text(encoding="utf-8")) if C.TABLES_PATH.exists() else {}
    wrong = []
    for name in teile:
        start = time.time()
        value = json.loads(json.dumps(TEILE[name]()))   # dieselbe Form wie nach dem Lesen aus JSON
        verdict = ""
        if args.check:
            same = stored.get(name) == value
            verdict = "stimmt" if same else "WEICHT AB"
            if not same:
                wrong.append(name)
        else:
            stored[name] = value
        print(f"{name:12s} {time.time() - start:7.1f} s  {verdict}", flush=True)
    if args.check:
        print(f"GESAMT: {len(teile)} Teile geprüft, {len(wrong)} Abweichungen" + (f": {', '.join(wrong)}" if wrong else ""))
        return 1 if wrong else 0
    ordered = {name: stored[name] for name in TEILE if name in stored}
    C.TABLES_PATH.write_text(json.dumps(ordered, ensure_ascii=False, separators=(",", ":"), sort_keys=False) + "\n",
                             encoding="utf-8", newline="\n")
    print(f"geschrieben: {C.TABLES_PATH.name} ({C.TABLES_PATH.stat().st_size} Bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
