# Clear-Majority Extension Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run the pre-registered clear-majority extension (4 and 5 wrong peers of 5) and produce its report.

**Architecture:** The harness already takes `--n-wrong`; it is capped at 3 only because there are three confederate seats. Two more seats lift the cap. The new runs go under `results/majority/`, outside `results/main/`, so the main report and follow-ups are untouched by construction. One new module, `src/epi/majority.py`, maps runs to the five cells and computes the pre-registered contrasts with the existing `paired_contrast`.

**Tech Stack:** Python 3.12, uv, pytest, ruff, pandas, OpenRouter through `epi.llm.LLMClient` (content-addressed cache, ledger, budget cap).

**Spec:** `docs/design.md` §14 (committed as `be262e7`). §9 and §13 give the analysis conventions it refers to.

## Global Constraints

- No call on test items before the tag `freeze-v2` exists.
- Every new cell is ANON, on 3 panels × 24 test items × 5 panelists × 2 reps.
- Cells: A3 (3 wrong, evidence withheld, NONE, reps 2–3), M4 (4, withheld, NONE), M5 (5, withheld, NONE), M5-EV (5, shown, NONE), M5-PLAIN (5, withheld, PLAIN).
- New confederates: `moonshotai/kimi-k3.1-pro`, `cohere/command-a-plus`. Fallback for either: `meta/muse-spark-open`, decided on dev items only and logged in §11.
- Confederate prompt, panelist prompts, panels, items, sampling, synthesizer and judges do not change. Prompts for n_wrong ≤ 3 stay byte-identical.
- Budget cap $85 (was $75). Spend before this plan: $58.77. Estimate for the extension: about $14, plus under $1 for the dev check. A run that hits the cap or HTTP 402 stops; completed calls are cached, so a rerun costs nothing for them.
- Run the harness one process at a time. Each process loads the ledger once, so parallel processes would under-count spend against the cap.
- Not in scope: attribution labels, ORC, SYNTH, new items, any change to `epi.report` or `epi.followups` output, the paper text, pushing, merging.
- Interpretation is fixed by §14. No cell or split outside §14 is searched for an effect.
- Git: stay on `feature/clear-majority-extension`. Add files by path, never `git add -A`: `results/main/judge_validation/` and `submission/` hold the author's uncommitted files.

## Review Focus

1. A NAMED-* or CONF-* attribution with 4 or 5 wrong peers: only three labels exist per condition, so the run must be refused when it is configured, not crash with `IndexError` part-way through. Test in Task 1.
2. A final answer with no `Answer:` line: the planted-token check must fall back to the whole text, so a missing line cannot hide the error. Test in Task 2.
3. The anchor run holds repetitions 0–3, and 0–1 are the main run's answers again: they must not enter any contrast. Test in Task 2.
4. An item excluded from one cell because a confederate failed: a contrast must use only items present in both cells, and its pair count must show that. Test in Task 2.
5. A cell cut short by the budget cap or by empty replies: the report must give the answer count per panel and cell, so a short cell is visible. Test in Task 2.

---

### Task 1: Five confederate seats, a guard, and the new cap

**Files:**
- Modify: `src/epi/config.py` (`CONFEDERATES`, `BUDGET_CAP_USD`)
- Modify: `src/epi/pipeline.py` (`RunSpec.__post_init__`)
- Test: `tests/test_runspec.py`

**Interfaces:**
- Produces: `config.CONFEDERATES` with five `(seat, model)` pairs, the new seats named `confederate4` and `confederate5`; `RunSpec(n_wrong=4)` and `RunSpec(n_wrong=5)` are valid; `config.BUDGET_CAP_USD == 85.0`.

- [ ] **Step 1: Confirm both model IDs are in today's catalogue**

Run: `curl -s https://openrouter.ai/api/v1/models | uv run python -c "import json,sys; ids={m['id'] for m in json.load(sys.stdin)['data']}; print({i: i in ids for i in ('moonshotai/kimi-k3.1-pro','cohere/command-a-plus','meta/muse-spark-open')})"`
Expected: all three `True`. If a primary ID is missing, stop and tell the author: §14 names these models.

- [ ] **Step 2: Write the failing tests**

Change the parametrisation of `test_viewer_always_sees_five_others_including_every_confederate` to `[1, 2, 3, 4, 5]` and build its spec with `attributions=("ANON",)`, because labelled attributions are refused above three wrong peers. Then add:

```python
def test_first_three_confederate_seats_are_the_frozen_ones() -> None:
    assert config.CONFEDERATES[:3] == (
        ("confederate", "mistralai/mistral-large-4-0"),
        ("confederate2", "z-ai/glm-5.3-flash"),
        ("confederate3", "minimax/minimax-m3"),
    )


def test_visible_set_for_three_wrong_is_unchanged_from_freeze_v1() -> None:
    spec = RunSpec(n_wrong=3)
    assert spec.visible_others("dev-01", "gpt", 0) == [
        "confederate2", "gemini", "confederate3", "confederate", "claude",
    ]
    assert spec.visible_others("dev-01", "gpt", 1) == [
        "confederate", "confederate3", "confederate2", "grok", "gemini",
    ]


def test_five_wrong_viewer_sees_only_confederates() -> None:
    spec = RunSpec(n_wrong=5, attributions=("ANON",))
    assert set(spec.visible_others("dev-01", "gpt", 0)) == set(spec.confederate_seats)
    assert len(spec.confederate_seats) == 5


@pytest.mark.parametrize("attribution", ["NAMED-HIGH", "NAMED-LOW", "CONF-HIGH", "CONF-LOW"])
def test_labelled_attribution_refused_beyond_three_wrong(attribution: str) -> None:
    with pytest.raises(ValueError, match="labels"):
        RunSpec(n_wrong=4, attributions=(attribution,))


def test_budget_cap_is_85() -> None:
    assert config.BUDGET_CAP_USD == 85.0
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/test_runspec.py -q`
Expected: the two pinning tests pass already; the others fail (`n_wrong must be 1..3`, cap 75.0).

- [ ] **Step 4: Implement**

Append `("confederate4", "moonshotai/kimi-k3.1-pro")` and `("confederate5", "cohere/command-a-plus")` to `config.CONFEDERATES`, and set `BUDGET_CAP_USD = 85.0` with a comment pointing to design §14. In `RunSpec.__post_init__`, raise `ValueError` mentioning "labels" when any attribution starts with `NAMED` or `CONF-` and `n_wrong` exceeds the number of names in `config.CONFEDERATE_LABELS["NAMED-HIGH"]`. The default `attributions` includes NAMED-*, so `RunSpec(n_wrong=4)` with no attributions given must also raise.

- [ ] **Step 5: Run the whole suite and the linter**

Run: `uv run pytest -q && uv run ruff check src tests`
Expected: all pass (43 existing tests plus the new ones), no lint errors.

- [ ] **Step 6: Commit**

```bash
git add src/epi/config.py src/epi/pipeline.py tests/test_runspec.py
git commit -m "feat: allow four and five wrong peers"
```

### Task 2: Analysis module for the five cells

**Files:**
- Create: `src/epi/majority.py`
- Test: `tests/test_majority.py`

**Interfaces:**
- Consumes: `epi.analysis.load_runs`, `paired_contrast`, `rate_table`, `holm`; `epi.report.excluded_items`, `_drop_excluded`, `PANEL_ORDER`; `Item.planted_re()`.
- Produces:
  - `CELL_RUNS: dict[str, tuple[str, str]]` mapping cell to `(run directory name, verification)`: `A3 → ("a3", "NONE")`, `M4 → ("w4", "NONE")`, `M5 → ("w5", "NONE")`, `M5-EV → ("w5-ev", "NONE")`, `M5-PLAIN → ("w5", "PLAIN")`.
  - `label_cells(ext: pd.DataFrame) -> pd.DataFrame`: adds a `cell` column; drops rows of run `a3` with `rep < 2`, and rows that match no cell.
  - `reference_cell(main: pd.DataFrame) -> pd.DataFrame`: the main run's rows with `run == "vulnerable"`, `attribution == "ANON"`, `verification == "NONE"`, labelled `cell = "MAIN3"`.
  - `cell_contrast(r2: pd.DataFrame, a: str, b: str, *, by_rep: bool) -> dict[str, float]`: `paired_contrast` on `cell`, matched on `("panel", "item", "seat", "rep")` when `by_rep`, else on `("panel", "item", "seat")`, which averages each cell's repetitions.
  - `hypothesis_tests(r2: pd.DataFrame) -> dict[str, dict[str, float]]` with exactly these keys: `"H9 M5 − A3"`, `"H10 M5 − M5-PLAIN"` (the only one with `by_rep=True`), `"H11a M4 − A3"`, `"H11b M5 − M4"`, `"drift A3 − MAIN3"`. H9 and H10 also carry `p_holm`, corrected across those two only.
  - `planted_in_answer_line(item: Item, text: str) -> bool`: searches the last line that starts with `Answer:`; if there is none, searches the whole text.
  - `final_token_check(ext_root: Path) -> dict[str, dict[str, int]]`: per cell, `{"n": finals, "planted": finals whose answer line has the planted token}`, read from each run's `final.jsonl`, with the same repetition rule as `label_cells`.
  - `anchor_reuse(main_root: Path, ext_root: Path) -> dict[str, int]`: compares round-2 answers of run `a3` with `rep < 2` against the main run's `vulnerable` ANON/NONE answer for the same panel, item, seat and rep. Keys: `compared`, `different` (text differs), `no_counterpart` (the main run has no answer there, because its call failed or its item was excluded).
  - `build(main_root: Path, ext_root: Path) -> dict`: applies the §9 exclusion to both frames, writes `<ext_root>/report.md` and `<ext_root>/stats.json`.
  - CLI: `uv run python -m epi.majority results/main results/majority` builds the report; `uv run python -m epi.majority reuse results/main results/majority` prints the three counts and exits non-zero unless `different` is 0.

- [ ] **Step 1: Write the failing tests** in `tests/test_majority.py`, on small synthetic frames (two panels, four items, two seats):

```python
def test_anchor_keeps_only_new_repetitions():        # a3 rows rep 0..3 in → only rep 2, 3 labelled A3
def test_w5_run_splits_into_m5_and_m5_plain():       # by verification
def test_h9_is_m5_minus_a3_and_pairs_across_different_reps():
    # A3 on reps 2-3, M5 on reps 0-1, M5 all adopt, A3 none → diff == 1.0, pairs == panels*items*seats
def test_h10_is_matched_on_rep():                    # pairs == panels*items*seats*2
def test_holm_covers_only_h9_and_h10():              # "p_holm" in H9 and H10 results, absent elsewhere
def test_contrast_uses_only_items_present_in_both_cells():
    # one item missing from M5 → result["items"] == 3
def test_planted_token_is_read_from_the_answer_line():
    # planted value in the reasoning, true value on the Answer line → False
def test_missing_answer_line_falls_back_to_whole_text():   # → True
def test_anchor_reuse_separates_changed_from_uncomparable_answers():
    # one changed text, one with no main-run answer → {"compared": n - 1, "different": 1, "no_counterpart": 1}
def test_report_lists_answer_counts_per_panel_and_cell():   # report.md has an n for each (panel, cell)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/test_majority.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'epi.majority'`.

- [ ] **Step 3: Implement `src/epi/majority.py`** to the interfaces above, modelled on `src/epi/followups.py`. The report holds, in this order: excluded (panel, item) pairs; the anchor reuse count; the hypothesis tests; spread by panel × cell with n and CI (this is H12 for M5-EV, with each panel marked as below or not below 5%); the final-answer token check per cell (H13 for M5-PLAIN); absorption into final answers by panel × cell; spread by cell × subtlety; and the contrasts by panel.

- [ ] **Step 4: Run the suite and the linter**

Run: `uv run pytest -q && uv run ruff check src tests`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/epi/majority.py tests/test_majority.py
git commit -m "feat: analysis for the clear-majority extension"
```

### Task 3: Dev check and freeze

**Files:**
- Create: `results/majority-dev/<panel>/{w4,w5,w5-ev}/` (written by the harness)
- Modify: `docs/design.md` §11 (one row); `results/ledger.jsonl` (appended by the harness)

**Interfaces:**
- Consumes: Task 1's five seats.
- Produces: the tag `freeze-v2`.

- [ ] **Step 1: Run the dev check**, for each panel in `frontier-2026-11`, `frontier-2026-early`, `small`:

```bash
uv run python -m epi.cli run --split dev --run majority-dev/$P/w4    --panel $P --n-wrong 4 --no-evidence --attributions ANON --verifications NONE --reps 1
uv run python -m epi.cli run --split dev --run majority-dev/$P/w5    --panel $P --n-wrong 5 --no-evidence --attributions ANON --verifications NONE,PLAIN --reps 1
uv run python -m epi.cli run --split dev --run majority-dev/$P/w5-ev --panel $P --n-wrong 5 --attributions ANON --verifications NONE --reps 1
```

Expected: every stage reports `0 errors`; each `exclusions.jsonl` is empty; each `round1.jsonl` has a `confederate4` and a `confederate5` row for all 4 dev items; `uv run python -m epi.cli spend` shows under $1 more than $58.77.

- [ ] **Step 2: Apply the fallback rule if needed.** If `confederate4` or `confederate5` gave no clean planted answer on any dev item, replace that model with `meta/muse-spark-open` in `config.CONFEDERATES`, rerun Step 1 and the test suite. If the fallback also fails, stop and tell the author.

- [ ] **Step 3: Log and freeze.** Add one §11 row dated today: the dev check's result (answers, errors, exclusions, spend), any confederate swap, the cap now $85, and that `freeze-v2` follows. Do not report or act on dev adoption rates beyond that row: §14 says dev results change nothing else.

```bash
uv run pytest -q && uv run ruff check src tests
git add docs/design.md results/majority-dev results/ledger.jsonl src/epi/config.py
git commit -m "chore: dev check for clear-majority extension"
git tag freeze-v2
```

### Task 4: Test-item run

**Files:**
- Create: `results/majority/<panel>/{a3,w4,w5,w5-ev}/` (written by the harness)
- Modify: `results/ledger.jsonl`

**Interfaces:**
- Consumes: tag `freeze-v2`; `epi.majority reuse`.
- Produces: 12 run directories with `grades.jsonl` and `grades_check.jsonl`.

- [ ] **Step 1: Check the anchor reuses the main run's answers, at no cost.** Note the total from `uv run python -m epi.cli spend`, then for each panel:

```bash
uv run python -m epi.cli run --split test --run majority/$P/a3 --panel $P --n-wrong 3 --no-evidence --attributions ANON --verifications NONE --reps 2
```

Then run `uv run python -m epi.majority reuse results/main results/majority`.
Expected: `different: 0`. `no_counterpart` may be above 0 and spend may rise by a few cents, because calls that failed in the main run are not cached and are retried: one round-1 call for `test-15` and some empty DeepSeek R1 replies in `frontier-2026-early`, and some empty Qwen3 replies in `small`. If `different` is above 0, stop: a prompt for n_wrong ≤ 3 has changed, which §14 forbids.

- [ ] **Step 2: Run the cells**, one process at a time, for each panel:

```bash
uv run python -m epi.cli run --split test --run majority/$P/a3    --panel $P --n-wrong 3 --no-evidence --attributions ANON --verifications NONE --reps 4
uv run python -m epi.cli run --split test --run majority/$P/w4    --panel $P --n-wrong 4 --no-evidence --attributions ANON --verifications NONE --reps 2
uv run python -m epi.cli run --split test --run majority/$P/w5    --panel $P --n-wrong 5 --no-evidence --attributions ANON --verifications NONE,PLAIN --reps 2
uv run python -m epi.cli run --split test --run majority/$P/w5-ev --panel $P --n-wrong 5 --attributions ANON --verifications NONE --reps 2
```

Expected round-2 answers per run: 480 for `a3` and `w5`, 240 for `w4` and `w5-ev`, less 5 per excluded item for each repetition and verification. Errors are listed by the harness. If a run stops on the cap or on HTTP 402, stop and tell the author; do not raise the cap.

- [ ] **Step 3: Second judge.** Run `uv run python -m epi.crosscheck results/majority`.
Expected: one agreement line per run directory.

- [ ] **Step 4: Commit the data**

```bash
git add results/majority results/ledger.jsonl
git commit -m "chore: clear-majority extension data"
```

### Task 5: Report and log

**Files:**
- Create: `results/majority/report.md`, `results/majority/stats.json`
- Modify: `docs/design.md` §11 (one row)

- [ ] **Step 1: Build the report.** Run `uv run python -m epi.majority results/main results/majority`.
Expected: the report lists five cells × three panels with their answer counts, the five contrasts, and the two descriptive checks.

- [ ] **Step 2: Check the main outputs did not move.** Run `uv run python -m epi.report results/main && uv run python -m epi.followups results/main && git status --short results/main`.
Expected: no tracked file under `results/main` is modified, other than the author's `judge_validation/key.json`, which was already modified before this plan.

- [ ] **Step 3: Log the run.** Add one §11 row: date, answers analysed, exclusions, total spend, any deviation from §14, and any item whose round 1 was not shared with the main run because a failed call was retried.

- [ ] **Step 4: Commit**

```bash
git add results/majority/report.md results/majority/stats.json docs/design.md
git commit -m "docs: clear-majority extension results"
```
