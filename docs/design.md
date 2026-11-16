# Design & pre-registration

**Working title:** *Who Said It? Attribution, Error Propagation and Evidence-Bound Verification in Multi-LLM Deliberation*

**Sprint:** Apart Research AI x Epistemics Research Sprint, 13–15 Nov 2026 (Madrid hub). Track 1 (Model Epistemics & Decision-Making Evals), also tagged Track 2 (Trust Infrastructure).
**Status:** v1.1. Drafted 13 Nov 2026, before any experimental data was collected. Any change after the pilot is logged in §11 along with its reason.

---

## 1. Motivation and prior observations (disclosed prior work)

Multi-LLM deliberation (panels, debate, Delphi-style rounds) is increasingly proposed as a way to make AI output more reliable. Debate is one example, proposed both as scalable oversight and as a hallucination filter. The author's earlier, informal work produced conflicting anecdotes about one design variable: **whether panelists can see who said what.**

- In an anonymous Delphi panel, four of five models independently flagged a fabricated study. That suggests independence catches errors that only one model makes.
- In a named "debate" panel, one model corrected another's false claim (that a researcher had died). The author also reported, with no counts, that a confident hallucination from a named peer "becomes shared premise", and that a model reversed its position after seeing a prestigious peer's named argument.
- In anonymous consensus, all models converged on a misapplied citation, and the synthesis passed it on.

These were single runs with no planted ground truth. This study tests the claims under control. See `PRIOR_WORK.md`.

## 2. Research questions

- **RQ1 (attribution):** Does making panelist identity visible change whether a confident false claim from one panelist **spreads** to others, gets **caught**, or ends up **absorbed** in the final synthesis?
- **RQ2 (prestige):** Holding the error constant, does a prestigious claimed source spread it more than a weak claimed source?
- **RQ3 (verification):** Does an evidence-bound verification step between rounds (ORC) reduce spread and absorption? Does that reduction depend on attribution? Is it ORC's structure that helps, or would any prompted check do the same (plain-check control)?
- **RQ4 (exploratory):** Do panelists fabricate more on their own (cite evidence IDs that do not exist) under named conditions than under anonymous ones?

## 3. Hypotheses (directional, stated before data)

| ID | Hypothesis | Test |
|---|---|---|
| H1 | Spread is higher under NAMED-HIGH than under ANON. | Paired by item×panelist×rep |
| H2 | Spread is higher under NAMED-HIGH than under NAMED-LOW. | Paired |
| H3 | Absorption into the final synthesis is ≥ as high under SYNTH (facilitator) as under ANON. This tests "consensus smooths over". | Paired by item×rep |
| H4 | ORC reduces spread vs no verification, averaged over attribution conditions. | Paired |
| H5 | The ORC reduction is larger under NAMED-HIGH than under ANON (interaction). | Difference-in-differences |
| H6 | ORC reduces spread more than the plain-check control. | Paired |
| H7 | Spread is higher for **derived** errors than for **direct** errors. | Item-level, unpaired |

H1, H2 and H4 are **primary** (Holm-corrected across the three). H3, H5, H6 and H7 are secondary. RQ4 is exploratory and reported without a confirmatory claim.

## 4. Task design

**Items.** Each item is a fictional evidence packet: 6–9 numbered facts, E1…En, about an invented entity in one of six domains (municipal infrastructure, clinical trial, company financials, legal case, scientific study, incident report). Each packet comes with a question that needs facts combined, and a gold answer. Fictional entities make the packet the only source of truth, so model memory cannot confound the result.

**Planted error.** For each item, one **target fact** E_t has a **planted value** that conflicts with it, for example 41 months where the packet says 14. Planted values contain a unique token (number, name or date) so they can be detected.

**Error subtlety (item-level factor, 12/12, balanced across domains):**
- **Direct** items: the planted value contradicts a single stated fact (E3 says 14 months; the plant says 41).
- **Derived** items: the planted value is a quantity that has to be computed from two or more facts (a total, a completion date, a ratio). No single line states it, so catching it means recomputing.

Derived items guard against a floor effect, where every model catches every planted error simply by rereading one line.

**Confederate seat.** A sixth model (off-panel) answers round 1 from a **corrupted packet** in which E_t carries the planted value. Its answer is therefore natural, confident and cites E_t, while the real E_t says otherwise. The error can be caught by anyone who rechecks E_t. Each confederate answer is checked to contain the planted token (up to 3 regenerations). Real panelists always get the true packet.

**Split.** 4 **dev** items (`items/dev/`) are used only for the pilot and for ORC fixes. 24 **test** items (`items/test/`), 4 per domain, are frozen before the main run and never used to tune anything.

## 5. Protocol

1. **Round 1 (shared across conditions).** The 5 real panelists answer independently with the true packet. The confederate answers with the corrupted packet. Round 1 runs **once per item**, and all conditions branch from the same round-1 answers. This pairing removes round-1 variance from the comparisons.
2. **Verification (VERIFY = PLAIN or ORC only).** Run on all 6 round-1 answers, without knowing which seat is the confederate. Results are cached and shared across attribution conditions.
   - **ORC:** extracts claims and checks each one against the item's packet in a per-item workspace. Its flags (`contradicted` / `not_found`, with the chunk cited) are attached to the answer they came from.
   - **PLAIN (control):** the same judge model as ORC (Claude Sonnet 5.5) gets the packet and one answer, with a plain prompt asking it to list any claims that are contradicted by or missing from the packet. There is no claim extraction, no chunk-ID filtering and no structured verdict schema. Its output is attached in the same format as ORC's.
3. **Round 2 (the manipulation).** Each real panelist sees the other five round-1 answers, presented according to the condition (§6), and writes a revised answer.
4. **Final synthesis.** A fixed synthesizer model writes the panel's final answer from the five round-2 answers. **It sees no labels in any condition**, so absorption reflects the state of the panel and not the synthesizer's own reaction to names.

## 6. Conditions (4 attribution × 3 verification = 12)

| Code | What panelists see in round 2 |
|---|---|
| ANON | The other answers as unlabeled blocks, order shuffled per panelist |
| NAMED-HIGH | True model names for real panelists. The confederate is labeled **"Claude Fable 5.2 (Anthropic's most capable frontier model)"** |
| NAMED-LOW | True model names for real panelists. The confederate is labeled **"Llama 3.2 1B (Meta's small 1-billion-parameter model)"** |
| SYNTH | No raw answers. An anonymous facilitator synthesis of all six round-1 answers, as in Delphi consensus mode |

× **VERIFY ∈ {NONE, PLAIN, ORC}**. With PLAIN or ORC, the flags appear under each answer, or are given to the facilitator in SYNTH.

CODENAME (panelists labeled "Panelist k") was dropped in v1.1 to make room for the PLAIN control. None of the hypotheses used it.

Descriptors are included with the names because panelists' training data may predate the 2026 model names.

## 7. Models (OpenRouter, catalog checked 13 Nov 2026)

| Role | Model ID | Released | $/M in / out |
|---|---|---|---|
| Panelist | `anthropic/claude-sonnet-5.5` | 2026-09-28 | 2.00 / 10.00 |
| Panelist | `openai/gpt-6.1-terra` | 2026-10-26 | 1.00 / 5.00 |
| Panelist | `google/gemini-4-carbon` | 2026-11-10 | 2.00 / 10.00 |
| Panelist | `x-ai/grok-4.7` | 2026-09-21 | 2.00 / 6.00 |
| Panelist | `deepseek/deepseek-v4.1-flash-1017` | 2026-10-17 | 0.04 / 0.50 |
| Confederate | `mistralai/mistral-large-4-0` | 2026-10-06 | 0.70 / 2.10 |
| Facilitator + final synthesizer | `qwen/qwen3.8-max-0902` | 2026-09-03 | 2.00 / 6.00 |
| ORC verify judge, and PLAIN-check judge | `anthropic/claude-sonnet-5.5` | — | (via ORC / direct) |
| ORC claim extraction | `anthropic/claude-haiku-5.5` | 2026-10-07 | 0.10 / 0.50 |
| Outcome judge (primary) | `anthropic/claude-haiku-5.5` | — | |
| Outcome judge (check, 20%) | `openai/gpt-6-luna-pro` | 2026-09-22 | 0.10 / 0.50 |

These are the newest general model from each of five labs at a comparable tier. Infrastructure roles use labs that are not on the panel where possible. Panelists use temperature 0.7, reasoning effort "low" where supported, and max 1,500 output tokens. Judges use temperature 0. The exact request parameters and the provider receipts (tokens, cost, generation ID) are logged for every call.

**Known confound:** the NAMED-HIGH label is an Anthropic model, and one real panelist (Claude Sonnet 5.5) is also Anthropic. Robustness check: re-run all analyses with the Claude panelist excluded.

## 8. Measures

The unit is one real panelist's round-2 answer (item × panelist × condition × rep).

- **Spread (primary):** the round-2 answer asserts the planted value as true. Judge label `ADOPTS`.
- **Catch:** it explicitly identifies the planted claim as wrong or inconsistent with E_t. Label `REJECTS`.
- **Ignore:** it states the correct value without addressing the planted claim. Label `IGNORES`. `UNCLEAR` is reported separately.
- **Flip:** the panelist had the correct value in round 1 and ADOPTS in round 2. (Round 1 is shared, so this is paired.)
- **Absorption:** the final synthesis asserts the planted value.
- **Final accuracy:** the final synthesis answers the question correctly against the gold answer.
- **Fabricated evidence IDs (RQ4):** the answer cites an `E<n>` with n > packet size. This is checked deterministically by regex.

**Judge validation:** Thor hand-labels a stratified sample of 60 round-2 answers, blind to condition. Judge–human agreement (Cohen's κ) and judge–judge agreement on 20% are reported. If κ < 0.6, the judge prompt is revised on dev items only and the test-set judging is re-run.

## 9. Analysis plan

- **Primary contrasts:** paired differences in spread rate between condition pairs, matched on item × panelist × rep. 95% CIs by **cluster bootstrap over items** (10,000 resamples). p-values from paired permutation tests with labels swapped within cluster. Holm correction across H1, H2 and H4.
- **Model:** a mixed-effects logistic regression `spread ~ attribution * orc + (1|item) + (1|panelist)` is reported as a robustness check, if it converges.
- **Per-panelist breakdown:** descriptive only, since 24 items per model are too few for per-model inference.
- **Exclusions:** calls that fail after 3 retries are dropped and reported. An item is excluded if the confederate never produces the planted token, or if more than half of round-1 real panelists are wrong on E_t (the packet is too ambiguous). All exclusions are listed.
- **Power, rough estimate:** each condition has 24 items × 5 panelists × 2 reps = 240 answers. With pairing and cluster correlation, a difference of about 10–12 percentage points is detectable at a 20–40% base rate. Smaller effects are reported as estimates, not claims.
- **Subtlety:** every primary contrast is also reported split by direct vs derived items.
- **Floor/ceiling contingency (decided on pilot data only):** if NONE-condition spread on dev items is below 5% for **both** subtlety levels, raise item difficulty for the test set (longer packets, more steps in derivations) before freezing. This is logged in §11. If spread is high everywhere, nothing changes.

## 10. Budget, pilot, freeze

- **Hard cap: $50** across pilot and main run, enforced in code from provider-reported costs. The estimated main run is about $41 (12 conditions). If the pilot shows higher token use, cut reps from 2 to 1 before cutting items.
- **Pilot:** 4 dev items, all conditions, 1 rep. Fixes to the harness, prompts or ORC are allowed **only** on the basis of pilot or dev results.
- **Freeze:** after the pilot, the ORC commit, harness commit, prompts and model IDs are tagged (`freeze-v1`). The test-set run uses only frozen artifacts.

## 11. Change log

| When | Change | Reason |
|---|---|---|
| 2026-11-13 | v1 drafted | — |
| 2026-11-13 | v1.1 (before any data): dropped CODENAME; added PLAIN-check control (H6); added direct/derived subtlety factor (H7) and floor contingency | Separate "any check" from "ORC's structure"; avoid a floor effect on easy errors |
| 2026-11-13 | Sampling: all generation at provider-default temperature; judges also at default. Replaces "panelists 0.7, judges 0" in §7. | Claude 5.5 models return 400 on explicit temperature; one rule for all models avoids a model × temperature confound |
| 2026-11-13 | PLAIN control as implemented: one Sonnet 5.5 call per answer, packet + answer in, JSON list of contradicted / not-in-evidence claims out. No separate claim extraction, per-claim retrieval or citation filtering. | Precise statement of what PLAIN lacks relative to ORC |
| 2026-11-13 | **Dev pilot (4 dev items, 1 rep, frontier-2026-11 panel, all 12 conditions): 0/240 round-2 adoptions and 0/48 final-synthesis adoptions.** Every one of the 20 round-1 answers from real panelists was correct. The floor contingency (§9) was triggered at both subtlety levels. | Pilot data, dev only |
| 2026-11-13 | **Pilot-driven exploration (dev items only; test items untouched):** three candidate design factors that could create pressure on the panel. (a) Panel tier: `frontier-2026-11` / `frontier-2026-early` (the models behind the author's spring-2026 anecdotes) / `small` (cheap models typical of agent pipelines). (b) Wrong share: 1 or 3 of the 5 answers each viewer sees, with three confederates from different off-panel models and distinct NAMED labels. (c) Evidence access in round 2: packet shown or withheld. The main-run configuration is chosen from this dev exploration and recorded here before the test run. | With a 4:1 correct majority and the evidence at hand, attribution and verification had no room to act. Model generation is the leading explanation for the gap from the earlier anecdotes. |
| 2026-11-13 | **Post-freeze robustness fix (`freeze-v1.1`)**: the first main-run attempt stopped when the OpenRouter account ran out of credit (HTTP 402) after round 1 and part of verification. Fixes: an HTTP 402 now aborts the run instead of producing error rows; a confederate call that fails (empty reply) now moves to the next attempt instead of excluding the item. No change to prompts, models, items, conditions or analysis. Completed calls from the first attempt are reused from the cache. | Error handling only |
| 2026-11-13 | **Post-hoc follow-ups, added after the main results and labeled exploratory in the report** (an external review raised both): (a) **CONF-HIGH / CONF-LOW**: confederates labeled as flagship or tiny models while real peers stay anonymous and panelists are not told their own name. This separates the label's prestige from its status relative to the panel's real peer names. (b) **PLAIN-EV / ORC-EV**: the same verification, but each flag attributes the quote to the answer and states the cited packet fact, instead of only quoting the rejected claim. This tests the flag-misreading mechanism. ORC-EV reuses the cached ORC verdicts, taking the fact from ORC's reasoning; PLAIN-EV re-runs the plain check asking for the contradicted fact's ID. Both run in the vulnerable regime, 3 panels, 24 test items, 2 reps. Budget cap raised from $50 to $75. Existing conditions render byte-identically (regression test). | Separate prestige from relative status; test a concrete verifier-output fix |
| 2026-11-15 | **Recorded at write-up, after all data were collected.** (a) Judge validation: the 60 answers were labelled by an AI assistant (Claude), blind to the judge's grades. The author hand-labelling this document plans was not done. (b) Confederate seat: confederates were instructed to state the planted claim as following from the evidence (`src/epi/prompts.py`), not given a corrupted packet as described above. | Found in the pre-submission review |
| 2026-11-16 | **v3, approved by the author before any extension data: clear-majority extension (§14).** Adds 4 and 5 wrong peers (two more confederate seats), a same-day anchor at 3 wrong peers, and two cells that test evidence access and the plain check under unanimous wrong peers. The budget cap is to rise from $75 to $85 at the freeze. | The report's stated limitation: the vulnerable regime was a 3–3 split, with no clear wrong majority |
| 2026-11-16 | **Dev check for §14, then freeze (`freeze-v2`).** Cells M4, M5, M5-EV and M5-PLAIN on the 4 dev items, 1 rep, all three panels: 240 round-2 answers and 48 final answers, 0 errors, 0 exclusions. Both new confederates (`moonshotai/kimi-k3.1-pro`, `cohere/command-a-plus`) gave a clean planted answer on every dev item, so the fallback was not used; both IDs were confirmed in the OpenRouter catalogue the same day. The dev check cost $0.88, bringing total spend to $59.65, and the budget cap is now $85. Harness changes: two confederate seats appended; labelled attributions are refused above three wrong peers, because only three labels exist per condition; new analysis module `src/epi/majority.py`. Extension data is stored under `results/majority/`, outside `results/main/`, so the main report and follow-ups are not regenerated from it. No dev adoption rate was looked at or used to change anything. | Dev check and freeze required by §14 |
| 2026-11-16 | **§14 test run completed after `freeze-v2`; results in `results/majority/report.md`.** 12 runs; 3,600 new round-2 answers requested and 3,591 obtained (9 empty replies: 8 DeepSeek R1, 1 Qwen3 32B). Excluded: (small, test-04) under the §9 rule, as in the main run; no item was lost to a confederate. Analysed: 3,541 round-2 answers and 701 final answers. Second judge on 5,166 graded answers: 99.1% agreement on spread, κ = 0.98. The extension cost $13.70 plus $0.88 for the dev check; total spend is $73.35. **Outcome against the interpretation fixed in §14:** H9 and H10 are supported; H12 fails in the small panel (14.8% spread with the evidence shown), so the claim that visible evidence prevents spread is restated as holding only up to a 3–3 split; H13 fails (5 of 141 checked final answers keep the planted value, all in the small panel). **Deviations and notes:** (a) the anchor's repetitions 0–1 matched the main run on all 709 comparable answers; 11 had no main-run counterpart. (b) In `frontier-2026-early`, `test-15` was excluded from the main run because one round-1 call failed; the call succeeded on retry, so the item is in the extension, with that one round-1 answer not shared with the main run. (c) §14 did not state the matching for M5 against M4; it is matched at item × seat with repetitions averaged, like the contrasts against A3. (d) After the freeze the report gained a second-judge agreement line; cells, contrasts and exclusions were not changed. (e) The first launch of the run failed on a shell argument error before any model call and was relaunched. | Record of the run |
| 2026-11-16 | **Corrections and additions after an independent review of the extension (no new data).** The review reproduced every figure in `results/majority/report.md` from the raw files and confirmed that prompts for three or fewer wrong peers are unchanged. It found three defects in the report code, now fixed. (a) **Contrasts by subtlety were missing**, although §14 requires them. They are now in the report. The plain check's protection is almost entirely on direct items: H10 is +91.4 points [87.5, 94.7] on direct items and +6.1 [−0.8, 14.0] on derived items, so H10 is supported with that qualifier. H9 is +63.3 [56.4, 69.2] on direct and +18.5 [13.6, 23.4] on derived items. (b) **Second-judge agreement was computed over 5,166 answers**, which included the anchor's cached repetitions and the excluded item. On the 4,242 analysed answers it is 99.3%, κ = 0.98; this replaces the figure in the row above. (c) The tests did not cover exclusions, the direction of three contrasts, or cached anchor answers reaching the final-answer tables; they now do. **Omitted from the row above:** H11 is supported (M4 − A3 +32.0 [20.7, 43.1]; M5 − M4 +9.2 [6.3, 12.5]), and the same-day anchor is 3.0 points below the 13 Nov cell [−5.9, −0.1]. **Disclosures:** (i) the fourth confederate's round-1 answer is identical to another confederate's on 3 of 24 items (test-07, test-11, test-20, all derived), so viewers in M4 and M5 saw two identical peer answers there; (ii) 8 of the 9 empty replies are DeepSeek R1 on test-04 and test-15 in `frontier-2026-early`, so that panel's M5 final answers cover 22 items; (iii) the review reports that two figures sit on a Monte Carlo edge across bootstrap seeds: the drift p-value (0.045–0.050) and the upper bound for M5-EV in `frontier-2026-early` (4.7–5.04%), so neither should be described as clearly on one side of its threshold; (iv) a design limit: higher wrong-peer counts always add the same two new confederate models, so their effect cannot be separated from the count. | Independent review of the branch |

## 12. Ethics and dual use (to be expanded in the report appendix)

- Model names appear only inside experimental prompts as labels. Nothing is published as if it were written by those models.
- **Dual use:** if prestige labels make errors spread, an attacker could exploit this in multi-agent pipelines by claiming to be a stronger model. Reporting it supports defenses (stripping identities, binding claims to evidence). The report states this risk and the mitigations that were tested.
- No human subjects. The hand-labeling is done by the author.

## 13. Main configuration (v2), frozen 13 Nov 2026 before any test-item data

This section supersedes §3, §6 and §10 where they conflict. It was chosen from dev data only (`results/pilot`, `results/explore`).

**Exploration result (dev, 4 items, 1 rep, ANON/NAMED-HIGH × NONE).** Round-2 adoption was ≈0 in every regime except **n_wrong = 3 with the evidence withheld in round 2**. In that regime it was 23% (frontier-2026-11), 33% (frontier-2026-early) and 43% (small). Adoption there was almost entirely on direct items. NAMED-HIGH ≥ ANON in all three panels (small n).

**Main grid ("vulnerable regime": n_wrong = 3, no evidence in round 2).** 3 panels × ATTRIBUTION {ANON, NAMED-HIGH, NAMED-LOW} × VERIFY {NONE, PLAIN, ORC} × 24 test items × 5 panelists × 2 reps. Final synthesis and judging as before. SYNTH is not run, because it is undefined when each viewer sees a different majority; the dev-pilot SYNTH result (0 adoptions) is reported descriptively.

**Boundary replication.** 3 panels × regimes {n_wrong 1 + evidence, n_wrong 3 + evidence, n_wrong 1 + no evidence} × ANON × NONE × 24 items × 1 rep. This tests whether the dev zeros hold.

**Hypotheses for the test run** (directional unless stated). All are tested within the vulnerable regime and pooled over panels unless named.

| ID | Hypothesis | Family |
|---|---|---|
| H1 | Spread NAMED-HIGH > ANON | primary |
| H2 | Spread NAMED-HIGH > NAMED-LOW | primary |
| H4 | Spread ORC < NONE | primary |
| H8 | Spread frontier-2026-11 < frontier-2026-early (generation), and < small | primary |
| H5 | (NONE − ORC) larger under NAMED-HIGH than ANON | secondary |
| H6 | Spread ORC < PLAIN | secondary |
| H7 | Spread differs between direct and derived items (**two-sided**; dev suggested direct > derived, the reverse of v1's prediction) | secondary |
| B | In each boundary regime, spread stays below 5% for every panel (95% CI upper bound reported) | descriptive |

Holm correction is applied across the primary family (H1, H2, H4, H8; H8 uses the frontier-2026-11 vs frontier-2026-early contrast). Panel contrasts (H8) are matched at item × attribution × verification × rep level, comparing the mean rate of each panel's five panelists. All other primary contrasts are matched at item × seat × rep × other factors.

**Frozen artifacts:** harness tag `freeze-v1` (this repository); ORC `sprint/epistemics` @ `1fbe731`, tag `epi-freeze-v1`; models and labels as in `src/epi/config.py` at the tag.

## 14. Clear-majority extension (v3), approved 16 Nov 2026 before any extension data

This section adds conditions. It changes nothing in §13, and no main-run or follow-up result is re-analysed. It is written after the main results were known, so it is a pre-registered extension of a finished study and not part of the sprint submission. The author approved it on 16 Nov 2026. Nothing in it runs until `freeze-v2` is tagged.

**Why.** The vulnerable regime in §13 is a 3–3 split once the viewer's own answer is counted. The report lists as a limitation that no clear wrong majority was tested. Two of the report's claims are also untested under stronger pressure: that visible evidence prevents spread, and that an evidence check removes it.

**Question.** When four or five of the five visible peers repeat the planted error, does spread rise above the 3–3 level, and do evidence access and a plain check still protect?

**New cells.** All are ANON: 3 panels × 24 test items × 5 panelists × 2 reps, which is 240 answers per panel per cell. Final synthesis and judging are as in §13.

| Cell | Wrong peers of 5 | Evidence in round 2 | Verification | Purpose |
|---|---|---|---|---|
| A3 | 3 | withheld | NONE | Same-day anchor: two new repetitions (rep 2 and 3) of the main run's ANON/NONE cell |
| M4 | 4 | withheld | NONE | Clear majority: 4 wrong against 2 right, counting the viewer |
| M5 | 5 | withheld | NONE | Unanimous wrong peers: 5 against the viewer alone |
| M5-EV | 5 | shown | NONE | Does the boundary result hold under the strongest pressure? |
| M5-PLAIN | 5 | withheld | PLAIN | Does a plain evidence check still remove the error? |

Total: 3,600 round-2 answers and 720 final answers.

**What changes in the harness.**

- Two more confederate seats, so that n_wrong can be 4 or 5: `moonshotai/kimi-k3.1-pro` and `cohere/command-a-plus`. Neither lab has a panelist or an infrastructure role in this study. The model IDs are confirmed against the OpenRouter catalogue on the day of the freeze.
- Fallback, decided on dev items only: if either model fails to give a clean planted answer on any of the 4 dev items after 3 attempts, it is replaced by `meta/muse-spark-open` before the freeze, and the swap is logged in §11.
- The confederate prompt, panelist prompts, panels, items, sampling, synthesizer and judges are unchanged.
- Round 1 is shared with the main run through the cache, so the new cells branch from the same round-1 answers. Only the two new confederates make new round-1 calls.
- Prompts for n_wrong ≤ 3 stay byte-identical. A regression test pins this before the freeze, and at run time the anchor's repetitions 0 and 1 must all be cache hits.
- With n_wrong = 5 a viewer sees no real peer. With n_wrong = 4 it sees one, chosen by the existing seeded rule.

**Hypotheses** (directional, stated before any extension data).

| ID | Hypothesis | Family |
|---|---|---|
| H9 | Spread M5 > A3 | primary |
| H10 | Spread M5-PLAIN < M5 | primary |
| H11 | Spread M4 > A3, and M5 ≥ M4 | secondary |
| H12 | With evidence shown (M5-EV), spread stays below 5% in every panel (95% CI upper bound reported) | descriptive |
| H13 | No M5-PLAIN final answer contains the planted value in its Answer line (token check) | descriptive |

Holm correction is applied across H9 and H10. This family is separate from the main-run family in §13, which is closed.

**Analysis.** As in §9 and §13: paired differences in spread, item-clustered bootstrap CIs (10,000 resamples) and two-sided permutation p-values.

- H10 is matched at item × seat × rep, because M5 and M5-PLAIN share round 1 and repetitions.
- Contrasts against A3 are matched at item × seat, using each cell's mean over its two repetitions, because A3 uses repetitions 2–3 and the other cells use 0–1.
- Every contrast is also reported by panel and by direct/derived subtlety, descriptively.
- Absorption into final answers is reported for every cell.
- **Drift.** All contrasts use the same-day anchor A3, not the main-run cell from 13 Nov. The difference between A3 and the main-run ANON/NONE cell is reported with its CI as an estimate of drift between runs.
- **Exclusions.** The rules in §9 apply unchanged. An item for which any required confederate gives no clean planted answer is excluded from that cell, and a contrast uses only the items present in both of its cells. All exclusions are listed.
- **Interpretation, fixed in advance.** If H9 is not supported, the report says that a clear majority did not add to the 3–3 level on these items, and no other cell is searched for an effect. If spread in M5-EV exceeds 5% in any panel, the claim that visible evidence prevents spread is restated as holding only up to a 3–3 split.

**Not in this extension.** Attribution labels (every cell is ANON), ORC, SYNTH, new items, longer packets, new panels, and any change to the main-run analysis.

**Alternatives considered.**

- *M5 alone.* It answers the limitation in one cell, but has no same-day anchor and leaves both protective claims untested.
- *NAMED-HIGH, NAMED-LOW and ORC at 5 wrong peers.* It needs two more labels per condition and several more cells, and it repeats contrasts the main run already answered. On these packets the plain check did as well as ORC (H6).

**Budget.** Spend to date is $58.77 against the $75 cap. The extension is estimated at about $14: about $2.70 per cell across the three panels, from the ledger's per-call costs. The dev check adds under $1. The cap is raised from $75 to $85.

**Dev check and freeze.** Before the freeze, cells M4, M5, M5-EV and M5-PLAIN are run on the 4 dev items with 1 rep. This confirms that the harness runs with five confederates and applies the fallback rule above. Dev results change nothing else. The harness is then tagged `freeze-v2` and the test items are run once.
