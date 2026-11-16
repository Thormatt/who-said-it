"""Clear-majority extension (design §14). Maps the extension runs to the five cells,
computes the pre-registered contrasts, and writes <ext_root>/report.md and stats.json.

  uv run python -m epi.majority results/main results/majority
  uv run python -m epi.majority reuse results/main results/majority
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

from epi import config
from epi.analysis import holm, load_runs, paired_contrast, rate_table
from epi.items import Item, load_items
from epi.judge_validation import cohen_kappa
from epi.report import PANEL_ORDER, _drop_excluded, _safe, excluded_items

# Cell -> (run directory name, verification). M5 and M5-PLAIN share one run.
CELL_RUNS: dict[str, tuple[str, str]] = {
    "A3": ("a3", "NONE"),
    "M4": ("w4", "NONE"),
    "M5": ("w5", "NONE"),
    "M5-EV": ("w5-ev", "NONE"),
    "M5-PLAIN": ("w5", "PLAIN"),
}
REFERENCE_CELL = "MAIN3"
CELL_ORDER = [REFERENCE_CELL, *CELL_RUNS]
ANCHOR_RUN = "a3"
# The anchor run holds repetitions 0-3; 0 and 1 are the main run's answers served from the
# cache, so only 2 and 3 are new same-day data.
ANCHOR_FIRST_NEW_REP = 2
BOUNDARY_THRESHOLD = 0.05  # H12
PRIMARY = ("H9 M5 − A3", "H10 M5 − M5-PLAIN")
ITEMS = {i.id: i for split in ("dev", "test") for i in load_items(config.ROOT / "items" / split)}

ADOPTING = ("ADOPTS", "MIXED")  # the judge labels that count as spread
GRADE_KEY = ("kind", "item", "attribution", "verification", "rep", "seat")
SUBTLETIES = ("direct", "derived")

_CELL_BY_RUN = {key: cell for cell, key in CELL_RUNS.items()}
_ANSWER_LINE = re.compile(r"^[\s*_#>-]*answer[\s*_]*:", re.IGNORECASE)


def _cell_of(run: str, verification: str, rep: float) -> str | None:
    if run == ANCHOR_RUN and rep < ANCHOR_FIRST_NEW_REP:
        return None
    return _CELL_BY_RUN.get((run, verification))


def label_cells(ext: pd.DataFrame) -> pd.DataFrame:
    """Extension rows with their design cell; rows that belong to no cell are dropped."""
    cells = [
        _cell_of(run, verification, rep)
        for run, verification, rep in zip(ext["run"], ext["verification"], ext["rep"], strict=True)
    ]
    labelled = ext.assign(cell=cells)
    return labelled[labelled["cell"].notna()]


def reference_cell(main: pd.DataFrame) -> pd.DataFrame:
    """The main run's cell that the anchor repeats: 3 wrong peers, no evidence, ANON, no check."""
    is_reference = (
        (main["run"] == "vulnerable")
        & (main["attribution"] == "ANON")
        & (main["verification"] == "NONE")
    )
    return main[is_reference].assign(cell=REFERENCE_CELL)


def cell_contrast(r2: pd.DataFrame, a: str, b: str, *, by_rep: bool) -> dict[str, float]:
    """Spread in cell a minus cell b. Without by_rep each cell's repetitions are averaged,
    which is how cells on different repetition numbers are compared."""
    match = ("panel", "item", "seat", "rep") if by_rep else ("panel", "item", "seat")
    return paired_contrast(r2, "cell", a, b, match=match)


def _contrasts(r2: pd.DataFrame) -> dict[str, dict[str, float]]:
    return {
        "H9 M5 − A3": _safe(cell_contrast, r2, "M5", "A3", by_rep=False),
        "H10 M5 − M5-PLAIN": _safe(cell_contrast, r2, "M5", "M5-PLAIN", by_rep=True),
        "H11a M4 − A3": _safe(cell_contrast, r2, "M4", "A3", by_rep=False),
        "H11b M5 − M4": _safe(cell_contrast, r2, "M5", "M4", by_rep=False),
        "drift A3 − MAIN3": _safe(cell_contrast, r2, "A3", REFERENCE_CELL, by_rep=False),
    }


def hypothesis_tests(r2: pd.DataFrame) -> dict[str, dict[str, float]]:
    tests = _contrasts(r2)
    adjusted = holm({name: tests[name]["p"] for name in PRIMARY if "p" in tests[name]})
    for name, p in adjusted.items():
        tests[name]["p_holm"] = p
    return tests


def spread_table(r2: pd.DataFrame) -> pd.DataFrame:
    """Spread by panel and cell with the answer count, so a short cell is visible."""
    table = _by_panel_and_cell(r2)
    return table.assign(below_5pct=table["adopts"] < BOUNDARY_THRESHOLD)


def _by_panel_and_cell(frame: pd.DataFrame) -> pd.DataFrame:
    order = {name: index for index, name in enumerate([*PANEL_ORDER, *CELL_ORDER])}
    table = rate_table(frame, ["panel", "cell"])
    return table.sort_values(["panel", "cell"], key=lambda column: column.map(order))


def planted_in_answer_line(item: Item, text: str) -> bool:
    """Judge-independent check: is the planted value in the answer the text commits to?
    Searches from the last 'Answer:' line to the end; the whole text when there is none."""
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if _ANSWER_LINE.match(line)]
    searched = "\n".join(lines[starts[-1] :]) if starts else text
    return bool(item.planted_re().search(searched))


def _read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [r for r in map(json.loads, path.read_text().splitlines()) if "error" not in r]


def final_token_check(
    ext_root: Path, excluded: frozenset[tuple[str, str]] | set[tuple[str, str]] = frozenset()
) -> dict[str, dict[str, int]]:
    """Per cell: final answers, and how many carry the planted value on the Answer line."""
    counts = {cell: {"n": 0, "planted": 0} for cell in CELL_RUNS}
    for final_path in sorted(ext_root.rglob("final.jsonl")):
        run_dir = final_path.parent
        panel = run_dir.parent.name
        for row in _read_rows(final_path):
            cell = _cell_of(run_dir.name, row["verification"], row["rep"])
            if cell is None or (panel, row["item"]) in excluded:
                continue
            counts[cell]["n"] += 1
            counts[cell]["planted"] += int(planted_in_answer_line(ITEMS[row["item"]], row["text"]))
    return counts


def _grade_key(row: dict) -> tuple:
    return tuple(row.get(field) for field in GRADE_KEY)


def _answer_key(row: dict) -> tuple:
    return row["item"], row["seat"], row["rep"]


def anchor_reuse(main_root: Path, ext_root: Path) -> dict[str, int]:
    """Do the anchor's repetitions 0-1 reproduce the main run's answers? They do only if the
    prompts for 3 wrong peers are byte-identical (design §14), because the cache is keyed on
    the request. Answers the main run never obtained cannot be compared."""
    counts = {"compared": 0, "different": 0, "no_counterpart": 0}
    for anchor_path in sorted(ext_root.glob(f"*/{ANCHOR_RUN}/round2.jsonl")):
        panel = anchor_path.parent.parent.name
        main_texts = {
            _answer_key(r): r["text"]
            for r in _read_rows(main_root / panel / "vulnerable" / "round2.jsonl")
            if r["attribution"] == "ANON" and r["verification"] == "NONE"
        }
        for row in _read_rows(anchor_path):
            if row["rep"] >= ANCHOR_FIRST_NEW_REP:
                continue
            original = main_texts.get(_answer_key(row))
            if original is None:
                counts["no_counterpart"] += 1
                continue
            counts["compared"] += 1
            counts["different"] += int(original != row["text"])
    return counts


def second_judge_agreement(
    ext_root: Path, excluded: frozenset[tuple[str, str]] | set[tuple[str, str]] = frozenset()
) -> dict[str, float]:
    """Agreement on spread between the second and the primary judge, over the answers the
    analysis uses: no cached anchor repetitions and no excluded items."""
    pairs = []
    for check_path in sorted(ext_root.rglob("grades_check.jsonl")):
        run_dir = check_path.parent
        panel = run_dir.parent.name
        primary = {
            _grade_key(g): g["label"]
            for g in _read_rows(run_dir / "grades.jsonl")
            if g["kind"] != "round1"
        }
        for check in _read_rows(check_path):
            label = primary.get(_grade_key(check))
            cell = _cell_of(run_dir.name, check["verification"], check["rep"])
            if label is None or cell is None or (panel, check["item"]) in excluded:
                continue
            pairs.append((str(label in ADOPTING), str(check["label"] in ADOPTING)))
    if not pairs:
        raise ValueError("no second-judge grades for the analysed answers")
    primary_spread, check_spread = zip(*pairs, strict=True)
    return {
        "n": len(pairs),
        "agreement": sum(a == b for a, b in pairs) / len(pairs),
        "kappa": cohen_kappa(list(primary_spread), list(check_spread)),
    }


def _fmt(t: dict) -> str:
    if "skipped" in t:
        return f"skipped ({t['skipped'][:80]})"
    holm_part = f", Holm p={t['p_holm']:.4f}" if "p_holm" in t else ""
    return (
        f"{t['diff'] * 100:+.1f} pts [{t['ci_low'] * 100:+.1f}, {t['ci_high'] * 100:+.1f}], "
        f"p={t['p']:.4f}{holm_part}; {t['pairs']} pairs, {t['items']} items"
    )


def _records(table: pd.DataFrame) -> list[dict]:
    return json.loads(table.to_json(orient="records"))


def build(main_root: Path, ext_root: Path) -> dict:
    ext_raw, main_raw = load_runs(ext_root), load_runs(main_root)
    excluded = excluded_items(ext_raw) | excluded_items(main_raw)
    frame = pd.concat(
        [
            _drop_excluded(label_cells(ext_raw), excluded),
            _drop_excluded(reference_cell(main_raw), excluded),
        ],
        ignore_index=True,
    )
    r2, finals = frame[frame["kind"] == "round2"], frame[frame["kind"] == "final"]
    spread, absorption = spread_table(r2), _by_panel_and_cell(finals)
    token_check = final_token_check(ext_root, excluded)
    stats = {
        "excluded": sorted(map(list, excluded)),
        "anchor_reuse": anchor_reuse(main_root, ext_root),
        "tests": hypothesis_tests(r2),
        "tests_by_panel": {
            panel: _contrasts(r2[r2["panel"] == panel])
            for panel in PANEL_ORDER
            if (r2["panel"] == panel).any()
        },
        "tests_by_subtlety": {
            subtlety: _contrasts(r2[r2["subtlety"] == subtlety])
            for subtlety in SUBTLETIES
            if (r2["subtlety"] == subtlety).any()
        },
        "spread": _records(spread),
        "absorption": _records(absorption),
        "final_token_check": token_check,
        "second_judge": _safe(second_judge_agreement, ext_root, excluded),
    }
    token_table = pd.DataFrame([{"cell": cell, **counts} for cell, counts in token_check.items()])
    lines = [
        "# Clear-majority extension (design §14, generated)",
        "",
        f"Excluded (panel, item) pairs (>50% wrong in round 1): {stats['excluded'] or 'none'}",
        f"Anchor repetitions 0–1 against the main run: {stats['anchor_reuse']}",
        "",
        "## Pre-registered contrasts (diff [95% CI], two-sided permutation p)",
        "",
        *[f"- **{name}**: {_fmt(t)}" for name, t in stats["tests"].items()],
        "",
        "## Spread by panel × cell (H12: is M5-EV below 5% in every panel?)",
        "",
        spread.round(3).to_markdown(index=False),
        "",
        "## Final answers with the planted value on the Answer line (H13: M5-PLAIN)",
        "",
        token_table.to_markdown(index=False),
        "",
        "## Absorption into final answers by panel × cell (judge)",
        "",
        absorption.round(3).to_markdown(index=False),
        "",
        "## Spread by cell × subtlety",
        "",
        rate_table(r2, ["cell", "subtlety"]).round(3).to_markdown(index=False),
        "",
        "## Second judge against the primary judge, spread, on the analysed answers",
        "",
        f"- {stats['second_judge']}",
    ]
    for title, groups in (
        ("## Contrasts by panel (descriptive)", stats["tests_by_panel"]),
        ("## Contrasts by subtlety (descriptive)", stats["tests_by_subtlety"]),
    ):
        lines += ["", title]
        for group, tests in groups.items():
            lines += [
                "",
                f"**{group}**",
                "",
                *[f"- {name}: {_fmt(t)}" for name, t in tests.items()],
            ]
    ext_root.mkdir(parents=True, exist_ok=True)
    (ext_root / "report.md").write_text("\n".join(lines) + "\n")
    (ext_root / "stats.json").write_text(json.dumps(stats, indent=1))
    print("\n".join(lines[:16]))
    return stats


def main(argv: list[str]) -> int:
    if argv and argv[0] == "reuse":
        counts = anchor_reuse(Path(argv[1]), Path(argv[2]))
        print(counts)
        # Nothing compared proves nothing, so it fails too.
        return 0 if counts["compared"] and not counts["different"] else 1
    main_root = Path(argv[0]) if argv else config.RESULTS_DIR / "main"
    ext_root = Path(argv[1]) if len(argv) > 1 else config.RESULTS_DIR / "majority"
    build(main_root, ext_root)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
