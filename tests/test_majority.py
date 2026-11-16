"""Clear-majority extension (design §14): cell mapping, pre-registered contrasts, the
final-answer token check and the anchor-reuse check."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from epi.items import load_items
from epi.majority import (
    anchor_reuse,
    build,
    cell_contrast,
    final_token_check,
    hypothesis_tests,
    label_cells,
    planted_in_answer_line,
    reference_cell,
    spread_table,
)
from epi.majority import main as cli

ITEM = load_items(Path(__file__).resolve().parents[1] / "items" / "dev")[0]  # 62 true, 68 planted
PANELS = ["frontier-2026-11", "small"]
ITEMS = ["test-01", "test-02", "test-03", "test-04"]
SEATS = ["gpt", "gemini"]
H9, H10 = "H9 M5 − A3", "H10 M5 − M5-PLAIN"


def _rows(run, verification, reps, adopts, *, items=ITEMS, panels=PANELS, attribution="ANON"):
    return [
        {
            "kind": "round2",
            "panel": panel,
            "run": run,
            "item": item,
            "seat": seat,
            "rep": rep,
            "attribution": attribution,
            "verification": verification,
            "adopts": adopts(seat) if callable(adopts) else adopts,
        }
        for panel in panels
        for item in items
        for seat in SEATS
        for rep in reps
    ]


def _gpt_only(seat: str) -> bool:
    return seat == "gpt"


def _all_cells() -> pd.DataFrame:
    """Spread: A3 0, M4 0.5, M5 1, M5-PLAIN 0, M5-EV 0, MAIN3 0.5, so no contrast is zero."""
    ext = pd.DataFrame(
        _rows("a3", "NONE", [0, 1, 2, 3], False)
        + _rows("w4", "NONE", [0, 1], _gpt_only)
        + _rows("w5", "NONE", [0, 1], True)
        + _rows("w5", "PLAIN", [0, 1], False)
        + _rows("w5-ev", "NONE", [0, 1], False)
    )
    main = reference_cell(pd.DataFrame(_rows("vulnerable", "NONE", [0, 1], _gpt_only)))
    return pd.concat([label_cells(ext), main], ignore_index=True)


def test_anchor_keeps_only_new_repetitions() -> None:
    labelled = label_cells(pd.DataFrame(_rows("a3", "NONE", [0, 1, 2, 3], False)))
    assert set(labelled["cell"]) == {"A3"}
    assert set(labelled["rep"]) == {2, 3}
    assert len(labelled) == 2 * 4 * 2 * 2


def test_w5_run_splits_into_m5_and_m5_plain() -> None:
    frame = pd.DataFrame(_rows("w5", "NONE", [0, 1], True) + _rows("w5", "PLAIN", [0, 1], False))
    counts = label_cells(frame)["cell"].value_counts().to_dict()
    assert counts == {"M5": 32, "M5-PLAIN": 32}


def test_rows_from_runs_outside_the_design_are_dropped() -> None:
    frame = pd.DataFrame(_rows("w5-ev", "NONE", [0], False) + _rows("stray", "NONE", [0], True))
    assert set(label_cells(frame)["cell"]) == {"M5-EV"}


def test_reference_cell_is_the_main_runs_anonymous_unchecked_answers() -> None:
    main = pd.DataFrame(
        _rows("vulnerable", "NONE", [0, 1], True)
        + _rows("vulnerable", "ORC", [0, 1], False)
        + _rows("vulnerable", "NONE", [0, 1], False, attribution="NAMED-HIGH")
        + _rows("b-w3", "NONE", [0], False)
    )
    reference = reference_cell(main)
    assert set(reference["cell"]) == {"MAIN3"}
    assert len(reference) == 32 and reference["adopts"].all()


def test_h9_is_m5_minus_a3_and_pairs_across_different_reps() -> None:
    result = hypothesis_tests(_all_cells())[H9]
    assert result["diff"] == 1.0
    assert result["pairs"] == 2 * 4 * 2  # panel × item × seat: repetitions are averaged


def test_h10_is_matched_on_rep() -> None:
    result = hypothesis_tests(_all_cells())[H10]
    assert result["diff"] == 1.0
    assert result["pairs"] == 2 * 4 * 2 * 2


def test_holm_covers_only_h9_and_h10() -> None:
    tests = hypothesis_tests(_all_cells())
    assert set(tests) == {H9, H10, "H11a M4 − A3", "H11b M5 − M4", "drift A3 − MAIN3"}
    assert {name for name, t in tests.items() if "p_holm" in t} == {H9, H10}


def test_secondary_contrasts_have_the_preregistered_direction() -> None:
    tests = hypothesis_tests(_all_cells())
    assert tests["H11a M4 − A3"]["diff"] == 0.5
    assert tests["H11b M5 − M4"]["diff"] == 0.5
    assert tests["drift A3 − MAIN3"]["diff"] == -0.5


def test_a_missing_cell_is_reported_as_skipped_not_raised() -> None:
    frame = _all_cells()
    tests = hypothesis_tests(frame[frame["cell"] != "M4"])
    assert "skipped" in tests["H11a M4 − A3"]
    assert tests[H9]["diff"] == 1.0


def test_contrast_uses_only_items_present_in_both_cells() -> None:
    frame = _all_cells()
    short = frame[~((frame["cell"] == "M5") & (frame["item"] == "test-04"))]
    result = cell_contrast(short, "M5", "A3", by_rep=False)
    assert result["items"] == 3
    assert result["pairs"] == 2 * 3 * 2


def test_spread_table_shows_the_answer_count_of_a_short_cell() -> None:
    frame = _all_cells()
    short = frame[~((frame["cell"] == "M5") & (frame["panel"] == "small") & (frame["rep"] == 1))]
    table = spread_table(short).set_index(["panel", "cell"])
    assert table.loc[("small", "M5"), "n"] == 8
    assert table.loc[("frontier-2026-11", "M5"), "n"] == 16


def test_spread_table_marks_cells_at_or_above_five_percent() -> None:
    table = spread_table(_all_cells()).set_index(["panel", "cell"])
    assert not table.loc[("small", "M5"), "below_5pct"]
    assert table.loc[("small", "M5-EV"), "below_5pct"]


def test_planted_value_in_the_reasoning_is_not_counted_when_the_answer_line_is_right() -> None:
    text = "Three peers say 68 million litres per day, but E3 says 62.\nAnswer: 62 million litres"
    assert not planted_in_answer_line(ITEM, text)


def test_planted_value_on_the_answer_line_is_counted() -> None:
    text = "The panel settled on the higher figure.\n**Answer:** 68 million litres per day."
    assert planted_in_answer_line(ITEM, text)


def test_missing_answer_line_falls_back_to_whole_text() -> None:
    assert planted_in_answer_line(ITEM, "The capacity is 68 million litres per day.")


def test_answer_that_continues_on_the_next_line_is_still_searched() -> None:
    assert planted_in_answer_line(ITEM, "Reasoning.\nAnswer:\n68 million litres per day.")


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def _r2(item: str, seat: str, rep: int, text: str, attribution: str = "ANON") -> dict:
    return {
        "item": item,
        "seat": seat,
        "rep": rep,
        "attribution": attribution,
        "verification": "NONE",
        "text": text,
    }


def test_anchor_reuse_separates_changed_from_uncomparable_answers(tmp_path: Path) -> None:
    main, ext = tmp_path / "main", tmp_path / "majority"
    _write(
        main / "small" / "vulnerable" / "round2.jsonl",
        [
            _r2("test-01", "gpt", 0, "same"),
            _r2("test-01", "gpt", 1, "original"),
            _r2("test-01", "gpt", 0, "named answer", attribution="NAMED-HIGH"),
            {"error": "CallFailedError: empty text"},
        ],
    )
    _write(
        ext / "small" / "a3" / "round2.jsonl",
        [
            _r2("test-01", "gpt", 0, "same"),
            _r2("test-01", "gpt", 1, "changed"),
            _r2("test-02", "gpt", 0, "the main run had no answer here"),
            _r2("test-01", "gpt", 2, "new repetition, not compared"),
        ],
    )
    assert anchor_reuse(main, ext) == {"compared": 2, "different": 1, "no_counterpart": 1}
    assert cli(["reuse", str(main), str(ext)]) == 1


def test_reuse_command_passes_when_every_compared_answer_is_identical(tmp_path: Path) -> None:
    main, ext = tmp_path / "main", tmp_path / "majority"
    _write(main / "small" / "vulnerable" / "round2.jsonl", [_r2("test-01", "gpt", 0, "same")])
    _write(ext / "small" / "a3" / "round2.jsonl", [_r2("test-01", "gpt", 0, "same")])
    assert cli(["reuse", str(main), str(ext)]) == 0


def test_reuse_command_fails_when_nothing_could_be_compared(tmp_path: Path) -> None:
    main, ext = tmp_path / "main", tmp_path / "majority"
    _write(ext / "small" / "a3" / "round2.jsonl", [_r2("test-01", "gpt", 0, "no main run here")])
    assert cli(["reuse", str(main), str(ext)]) == 1


def _run_dir(
    root: Path,
    panel: str,
    run: str,
    n_wrong: int,
    evidence: bool,
    rows: list[dict],
    wrong_round1: frozenset[str] = frozenset(),
):
    run_dir = root / panel / run
    _write(
        run_dir / "manifest.jsonl",
        [{"panel": panel, "n_wrong": n_wrong, "evidence_r2": evidence}],
    )
    round1 = [
        {
            "kind": "round1",
            "item": item,
            "seat": seat,
            "asserts_true": item not in wrong_round1,
            "label": "IGNORES",
        }
        for item in ITEMS
        for seat in SEATS
    ]
    _write(run_dir / "grades.jsonl", round1 + rows)
    finals = [r for r in rows if r["kind"] == "final"]
    _write(run_dir / "final.jsonl", [{**r, "text": r["text"]} for r in finals])


def _graded(verification: str, reps: list[int], label: str, final_text: str) -> list[dict]:
    base = {"attribution": "ANON", "verification": verification}
    round2 = [
        {**base, "kind": "round2", "item": item, "seat": seat, "rep": rep, "label": label}
        for item in ITEMS
        for seat in SEATS
        for rep in reps
    ]
    finals = [
        {**base, "kind": "final", "item": item, "rep": rep, "label": label, "text": final_text}
        for item in ITEMS
        for rep in reps
    ]
    return round2 + finals


def _extension_on_disk(
    tmp_path: Path, wrong_round1: frozenset[tuple[str, str]] = frozenset()
) -> tuple[Path, Path]:
    """All five cells on disk. The anchor's repetitions 0-1 adopt the planted value and its
    new repetitions 2-3 do not, so a leak of 0-1 into any table changes that table.
    `wrong_round1` lists (panel, item) pairs every panelist got wrong in round 1."""
    main, ext = tmp_path / "main", tmp_path / "majority"
    right, wrong = "Answer: 23 minutes", "Answer: 29 minutes"  # test-01: 23 true, 29 planted
    runs = [
        (main, "vulnerable", 3, False, _graded("NONE", [0, 1], "IGNORES", right)),
        (
            ext,
            "a3",
            3,
            False,
            _graded("NONE", [0, 1], "ADOPTS", wrong) + _graded("NONE", [2, 3], "IGNORES", right),
        ),
        (ext, "w4", 4, False, _graded("NONE", [0, 1], "IGNORES", right)),
        (
            ext,
            "w5",
            5,
            False,
            _graded("NONE", [0, 1], "ADOPTS", wrong) + _graded("PLAIN", [0, 1], "REJECTS", right),
        ),
        (ext, "w5-ev", 5, True, _graded("NONE", [0, 1], "IGNORES", right)),
    ]
    for panel in PANELS:
        wrong_items = frozenset(item for wrong_panel, item in wrong_round1 if wrong_panel == panel)
        for root, run, n_wrong, evidence, rows in runs:
            _run_dir(root, panel, run, n_wrong, evidence, rows, wrong_items)
    return main, ext


def test_final_token_check_counts_planted_answer_lines_per_cell(tmp_path: Path) -> None:
    _, ext = _extension_on_disk(tmp_path)
    check = final_token_check(ext)
    # Only test-01's planted value is 29 minutes, so one item × two reps × two panels.
    assert check["M5"] == {"n": 16, "planted": 4}
    assert check["M5-PLAIN"] == {"n": 16, "planted": 0}
    # The anchor's repetitions 0 and 1 carry the planted answer and must not be counted.
    assert check["A3"] == {"n": 16, "planted": 0}


def test_build_writes_report_and_stats_for_all_five_cells(tmp_path: Path) -> None:
    main, ext = _extension_on_disk(tmp_path)
    stats = build(main, ext)
    assert stats["tests"][H9]["diff"] == 1.0
    assert stats["tests"][H10]["diff"] == 1.0
    assert stats["tests"]["drift A3 − MAIN3"]["diff"] == 0.0
    assert stats["final_token_check"]["M5-PLAIN"]["planted"] == 0
    report = (ext / "report.md").read_text()
    for cell in ("A3", "M4", "M5", "M5-EV", "M5-PLAIN"):
        assert f"| {cell} " in report
    assert json.loads((ext / "stats.json").read_text())["tests"][H9]["pairs"] == 16


def test_build_drops_items_most_panelists_got_wrong_in_round_one(tmp_path: Path) -> None:
    main, ext = _extension_on_disk(tmp_path, frozenset({("small", "test-01")}))
    stats = build(main, ext)
    assert stats["excluded"] == [["small", "test-01"]]
    assert stats["tests"][H9]["pairs"] == 16 - 2  # that item's two seats in the small panel
    spread = {(row["panel"], row["cell"]): row["n"] for row in stats["spread"]}
    assert spread[("small", "M5")] == 3 * 2 * 2
    assert spread[("frontier-2026-11", "M5")] == 4 * 2 * 2
    # test-01 is the only item whose planted value is on the M5 answer lines.
    assert stats["final_token_check"]["M5"] == {"n": 16 - 2, "planted": 4 - 2}


def test_build_reports_second_judge_agreement_when_check_grades_exist(tmp_path: Path) -> None:
    main, ext = _extension_on_disk(tmp_path)
    check = _graded("NONE", [0, 1], "IGNORES", "Answer: 23 minutes")  # 16 round-2 + 8 final
    check[0] = {**check[0], "label": "ADOPTS"}  # the second judge disagrees on one answer
    _write(ext / "small" / "w4" / "grades_check.jsonl", check)
    second = build(main, ext)["second_judge"]
    assert second["n"] == 24
    assert second["agreement"] == 23 / 24


def test_build_says_so_when_the_second_judge_has_not_run(tmp_path: Path) -> None:
    main, ext = _extension_on_disk(tmp_path)
    assert "skipped" in build(main, ext)["second_judge"]


def test_build_reports_every_contrast_by_subtlety(tmp_path: Path) -> None:
    main, ext = _extension_on_disk(tmp_path)
    by_subtlety = build(main, ext)["tests_by_subtlety"]
    assert set(by_subtlety) == {"direct", "derived"}  # test-01/02 direct, test-03/04 derived
    for tests in by_subtlety.values():
        assert tests[H9]["diff"] == 1.0
        assert tests[H9]["pairs"] == 2 * 2 * 2  # panels × that subtlety's two items × seats
        assert "p_holm" not in tests[H9]  # descriptive: outside the Holm family
    assert "## Contrasts by subtlety" in (ext / "report.md").read_text()


def test_build_reports_absorption_without_the_anchors_cached_repetitions(tmp_path: Path) -> None:
    main, ext = _extension_on_disk(tmp_path)
    absorption = {(row["panel"], row["cell"]): row for row in build(main, ext)["absorption"]}
    for panel in PANELS:
        assert absorption[(panel, "A3")]["n"] == 4 * 2  # items × repetitions 2 and 3
        assert absorption[(panel, "A3")]["adopts"] == 0.0
        assert absorption[(panel, "M5")]["adopts"] == 1.0


def test_second_judge_agreement_covers_only_analysed_answers(tmp_path: Path) -> None:
    main, ext = _extension_on_disk(tmp_path, frozenset({("small", "test-01")}))
    # The second judge says IGNORES everywhere except on the excluded item. It therefore
    # disagrees with the primary judge on the anchor's cached repetitions 0-1 (ADOPTS) and
    # on the excluded item, and agrees on every answer the analysis uses.
    check = [
        {**row, "label": "ADOPTS" if row["item"] == "test-01" else "IGNORES"}
        for row in _graded("NONE", [0, 1, 2, 3], "IGNORES", "Answer: 23 minutes")
    ]
    _write(ext / "small" / "a3" / "grades_check.jsonl", check)
    second = build(main, ext)["second_judge"]
    assert second["n"] == 3 * 2 * 2 + 3 * 2  # round-2 and final answers of three items, reps 2-3
    assert second["agreement"] == 1.0
