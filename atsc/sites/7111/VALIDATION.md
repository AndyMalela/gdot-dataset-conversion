# 7111 corridor (7112 – 7111 – 7110): day split and locked test set

**Written 2026-11-27, before any model, Split Monitor, outcome or Timing & Actuation analysis of the study
period.** Pass criteria for the simulation will be added here before the first validation run, without changing
the split.

## Days (`split.json`)

Study period: weekdays 2026-08-31 to 2026-11-20 (the data pulled on 2026-11-22). Chronological split:

| Set | Days | Use |
|---|---|---|
| Train | 2026-08-31 .. 10-09 (29 weekdays after holidays) | demand and turning-split estimation, controller-setting fits, RL training |
| Validation | 2026-10-13 .. 11-06 (19 weekdays) | simulation validation, all evaluation before the final test |
| **Test (locked)** | **2026-11-09 .. 11-20 (9 weekdays)** | final evaluation only — never read before the final run |

- **Holidays.** US federal holidays are excluded from every set, the same rule as 137: 09-07 Labor Day, 10-12
  Columbus Day, 11-11 Veterans Day.
- **Usable day.** A day is used in an analysis only if every signal that analysis needs has count status `ok`, or
  `partial` with ≤ 10 % outage bins (`intersections/<id>/counts/daily_summary.csv`).
  - Completeness of all days was read for this rule. Test days: all `ok` at all three signals.
- **Files on disk contain test-day rows.** The pull covered every day: the turning-movement counts, plans and
  Split Monitor statistics of 7111, 7110 and 7112 all include them. Every script must drop the test days via
  `split.json` before reading values.

## Exposure before the split (disclosed)

Site screening (2026-11-22, `intersections/7111/SCREENING.md`), before any model existed, read the following for
2026-11-02 .. 11-13:
- daily turning-movement totals at 7111, 7110 and 7112;
- Approach Volume daily totals at 7111 and 7110;
- one 5-minute Timing & Actuation window at 7111 (2026-11-11 17:00, now a holiday and outside every set).

So daily count totals of test days 11-09, 11-10, 11-12 and 11-13 were seen. They were used only to compare count
quality between candidate sites. No Split Monitor statistic, outcome report or simulation of any test day has
been read.

On 2026-11-27, count-only flow-balance checks used train and validation days (Sep 1 – Nov 6). Counts are model
inputs on those days, not validation targets.

## Pass criteria (written 2026-11-30, before any validation run)

These are carried over from 137 (`atsc/sites/137/VALIDATION.md`) unchanged in their thresholds, so the two sites are
judged alike. The site-specific parts are marked.

**Field reference.** GDOT's per-plan Split Monitor statistics on the **validation days**
(`intersections/7111/timing/splitstats_7111.csv`, read by `tools/atspm_splitstats.py`; test days are dropped before
reading):
- average split, % gap-outs, % force-offs (incl. max-outs) and % skips per phase and plan band;
- only bands whose percentages sum to 100 ± 0.5.

**Simulated equivalents** per phase and band, as at 137 (`atsc/sim/metrics.py`).

**Pairs.** Phases 1, 3, 4, 5, 8 (the non-coordinated phases; 7111 has no P7) × weekday plans A–G. A pair is checked
only when the field has a checked reading on at least 5 validation days.

| # | Quantity | A pair passes when | Criterion passes when |
|---|---|---|---|
| V1 | average split | \|median over days of (sim − field)\| ≤ 3 s | ≥ 80 % of pairs pass and no pair is off by more than 6 s |
| V2 | % gap-outs | \|median over days of (sim − field)\| ≤ 15 points | ≥ 80 % of pairs pass and no pair is off by more than 30 points |
| V3 | % skips | \|median over days of (sim − field)\| ≤ 15 points | ≥ 80 % of pairs pass (reported) |
| V4 | — | — | not defined (as at 137) |
| V5 | health | — | 0 teleports; PM (15:30–19:00) mean delay of Peachtree through (NB_T, SB_T) > 100 s on at most 2 days (**site-specific:** 137 used W Paces Ferry) |

- Coordinated phases 2 and 6 are reported but not scored.
- **The simulation is accepted if V1, V2 and V5 pass.**

**Reported, not scored** (site-specific):
- neighbour signals 7110 and 7112: simulated against field average splits of their P2/P6;
- GDOT's Split Failure report at 7111 against the simulated split failures (descriptive).

The Purdue Coordination Diagram and Approach Delay at 7111 are **not used**: they rely on the advance radars, whose
counts are broken (Step 0).

**Settings before attempt 1** (same procedure as 137's accepted attempts):
- **Max recall per plan:** train-day median force-off ≥ 90 % and skip ≤ 1 %.
- **Passage time per non-coordinated phase:** chosen from {2, 3, 4, 6, 8, 10, 12} s, minimising \|sim − field\| % gap-outs
  on the **train days** (`fit-passage`, as `atsc/sites/137/validate.py`). The value is an *effective* gap time,
  disclosed, as at 137.
- Driver model: SUMO defaults, unless a train-day discharge check says otherwise. Any such change is registered here
  first.

**Registration.** Every attempt is registered in this file before it is run: what changes, and why from train-day
evidence. Failed attempts stay in the record.

## Attempt 1 — registered 2026-11-30, before the fit and before any validation-day run

**Model:** as built in MODEL_LOG Steps 5a–5e.
- Network: `network/build_net.py`.
- Controller: `signal.json` from `make_signal.py`, with plans by controller number, measured clearances, min greens,
  lead/lag and pedestrians.
- Detectors: `detectors.json`, 12 m zones.
- Demand: `tmc_7111_5min_split.csv`.
- Neighbours: pretimed, Peachtree-only, offsets from `offsets.py`.

**Settings:** max recall and passage times fitted on the 26 usable train days by the rule above
(`validate.py fit-passage`).

**Run:** `validate.py run` on the validation days (2026-10-13..11-06, usable days), then `validate.py score`. The
criteria above apply unchanged.
