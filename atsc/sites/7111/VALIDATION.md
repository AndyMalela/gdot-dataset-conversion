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

## Results — attempt 1 (run 2026-11-30)

Validation days used: 17 (usable weekdays 10-13..11-06). Files: `validation/attempt1/`. Settings: max recall
B: P3, P8; passage P1 12, P3 12, P4 12, P5 10, P8 12 s (fit on train days; the grid edge of 12 s was chosen for four
phases).

- **V1 average split:** 29/35 pairs within 3 s, worst 6.9 s (P1 plan E) → **FAIL** (max > 6 s).
- **V2 % gap-outs:** 24/35 pairs within 15 points, worst +81 (P8 plan C) → **FAIL**.
- **V3 % skips:** 30/35 → PASS (reported).
- **V5 health:** 0 teleports, no day over 100 s → PASS.
- **Not accepted.**

Largest misses:
- % gap-outs: P8 in plans A/C/D/G +51/+81/+33/+54; P3 in plans A/E/F/C +42/+36/+37/+19; P1 plan A +31.
- Avg split: P1 plans E/F +6.9/+6.1 s.

### Diagnosis (train days only)

- **P8 (Collier through-right) in plan C.** The simulated average split is within 1.6 s of the field, but the sim
  labels ~94 % of terminations gap-outs, against the field's 13 %. So the *duration* matches and the *label* does not.
- **Field T&A, 105 train-day windows.** P8 always ends together with ring 1's last phase (P3 or P4), in 225 of 225
  P8 greens: P8 has no partner in its barrier group, so after gapping out it rests in green until the barrier.
  - Plans B/C: P8 runs to its maximum (force-off point) in 90 %/92 % of cycles. The Split Monitor's force-off share
    is 91 %/87 %.
  - The engine labels such a resting phase "gap" (its passage expired), so it reports gap-outs where GDOT reports
    force-offs.
- Plans A and G do not line up as cleanly: at-maximum 27 %/46 % against force-offs 60 %/64 %. The cause is not known
  (possibly force-off points that differ from the split reads); this is reported, not used.

## Attempt 2 — registered 2026-11-30, before its fit and validation run

**One change: the termination label.** A phase that gapped out and rested in green, then ended at its force-off point
because the other ring ran to its force-off, is labelled **force-off** (as GDOT's Split Monitor does, from the
evidence above).
- Implemented as an engine option (`atsc/sim/nema.py` `rest_force_label`), switched on by `signal.json`
  `"termination_label": "force_at_force_off"`.
- **The simulation's behaviour (when greens start and end) is unchanged.** Only the label in the statistics changes.
- Other sites are unchanged (option off).
- Open question, disclosed: 137 may share GDOT's convention. It is not re-scored now.

**Settings:** refit max recall and passage on the train days by the same rule (the fit compares gap-out shares, so it
must use the same labels).

**Run:** `validate.py run` + `score` on the same validation days, with the criteria unchanged.

## Results — attempt 2 (run 2026-11-30)

The fit gave the same settings as attempt 1: max recall B: P3, P8; passage 12/12/12/10/12 s. Files:
`validation/attempt2/`.

- **V1:** 29/35 within 3 s, worst 6.9 s (P1 plan E) → **FAIL**.
- **V2:** 26/35 within 15 points (attempt 1: 24), worst 37 → **FAIL**.
- **V3:** 30/35 → PASS (reported).
- **V5:** PASS.
- **Not accepted.**

**What the label change fixed:** P8 in plans A, C, D (+51/+81/+33 → +8/+10/0).

**Still off:**
- % gap-outs: P3 plans A/E/F +37/+36/+37; P1 plan A +31, plan D −29, plan G −19; P8 plan G +32; P5 plan D −16.
- Avg split: P1 plans E/F +6.9/+6.1 s.
- Most misses are in the morning plan A, the night plans E/F (low demand) and plan G.
- The effective passage sits at the grid's 12 s edge for four phases. That one value cannot fit both busy and quiet
  plans: night greens run long while daytime phases still gap out too often.

Next (train days only, before registering attempt 3): diagnose by plan — field T&A vs sim for P1/P3 in plans A, E, F.

### Diagnosis before attempt 3 (train days only, 2026-12-04)

- **Train-day fit table** (`validation/passage_runs.csv`, attempt-1 fit runs): with short gap times (2–4 s) the
  simulated daytime side-street and left-turn greens are 7–25 s shorter than the field's. The field runs them close
  to their force-off. At night the 12 s gap time makes the greens too long (P1 plans E/F).
- **How simulated greens end** (6 train days, attempt-2 settings, diagnostic only): P3 at night gaps out on its own
  in 88–94 % of cycles. The field logs 33 % force-offs there. Resting at the barrier is only 5–10 %, so another
  label change cannot explain it.
- **Field charts** (Timing & Actuation with stop-bar presence, train days):
  - Night, Collier left: a car waiting on the zone stays "on" for 8–10 s after the green starts. In a 12 m model
    zone it would clear in about 5–6 s. This points to a longer zone than the 12 m assumed.
  - Morning, NB left (ch1): the presence zone shows only about a third of the vehicles that the count zone (ch65)
    shows. The model's single zone at the stop line sees every vehicle (as the count zone does). Reported; not
    changed.
  - The counts in the model come from the count zones (chart rows match the TMC numbers), so demand is not the cause.

## Attempt 3 — registered 2026-12-04, before its zone fit, passage fit and validation run

**One change: the stop-bar zone length.** It was 12 m (assumed, not published). It is now measured per zone with
the method accepted at 137 (`atsc/sites/137/calibrate_zones.py`):
- **Field:** single-vehicle zone occupancy. This is the median time "on" of activations that start and end inside
  one green of the zone's own phase and last under 10 s. Taken from 48 train-day 5-min T&A windows: 8 days ×
  07:00, 10:00, 13:30, 17:00, 20:30, 23:00 (`debug/pull_occ_7111.py`).
- **Model:** the same measurement on simulated detector logs, zone length grid 8, 12, 16, 20, 24, 30, 36, 48 m.
  Runs are on 6 train weekdays, 06:00–24:00, GDOT plan. Per zone, the length with the closest median is chosen.
- **Zones measured:** ch1 (P1), ch9/ch10 (P3), ch11/ch12 (P4), ch19 (P5), ch31 (P8). The P2/P6 zones keep 12 m.
- The grid goes to 48 m, beyond 137's 36 m, in case the field values lie past 36 m. This is disclosed.
- Nothing in the zone fit reads gap-out shares or any other validation statistic.

**Then:** refit max recall and passage on the train days by the unchanged rule (`validate.py fit-passage`). Then
`run` + `score` on the same validation days, with the criteria unchanged. If the fitted gap times still sit at the
12 s edge, that is reported as is.

## Zone fit — attempt 3 (run 2026-12-04, train days)

Files: `calibration_zones/field_occupancy.json`, `calibration_zones/sim_occupancy.json`.

**Field:** 49 train-day windows; 3 charts were skipped because the reader found a different number of detector rows.

| zone | phase | field occupancy, median s (n) | model median at 8 / 12 / 16 / 20 / 24 / 30 / 36 / 48 m | chosen |
|---|---|---|---|---|
| ch1 | P1 NB left | 3.01 (48) | 1.5 / 1.5 / 1.5 / 2.0 / 2.0 / 2.5 / 3.0 / 3.5 | 36 m |
| ch9 | P3 Collier left 1 | 3.37 (29) | 1.5 / 1.5 / 2.0 / 2.0 / 2.5 / 3.0 / 3.5 / 4.5 | 36 m |
| ch10 | P3 Collier left 2 | 3.08 (39) | 1.5 / 1.5 / 2.0 / 2.0 / 2.0 / 2.5 / 2.5 / 2.5 | 30 m |
| ch11 | P4 driveway left | 2.13 (30) | 3.0 / 4.0 / 5.0 / 6.0 / 7.0 / 8.0 / 9.0 / 9.5 | 8 m (grid edge) |
| ch12 | P4 driveway thru-right | 2.93 (39) | 3.0 / 4.0 / 5.0 / 6.0 / 6.5 / 8.0 / 9.0 / 9.5 | 8 m |
| ch19 | P5 SB left | 2.79 (6) | 1.5 / 1.5 / 2.0 / 2.0 / 2.5 / 3.0 / 3.5 / 4.0 | 30 m |
| ch31 | P8 Collier thru-right | 3.23 (102) | 1.5 / 1.5 / 2.0 / 2.0 / 2.5 / 3.0 / 3.5 / 4.5 | 30 m |

- **Result:** the Peachtree left zones and the Collier zones come out at 30–36 m, not 12 m. The driveway zones come
  out at the 8 m grid edge.
- **Driveway caveat:** model vehicles there drive at the assumed 10 mph, so even a short zone stays occupied longer
  than in the field.
- **Grid limit:** at 48 m the driveway zones are capped at the lane length, 46.9 m.
- **Few samples:**
  - ch19 (SB left) has only 6 field samples; its protected green is short and rare.
  - ch10's model median stops rising at 2.5 s from 24 m on.
- **Measurement limit (same as at 137):** the model runs at 0.5 s steps, so model medians move in 0.5 s jumps. On
  5-min charts a car's "on" and "off" markers overlap when it occupies the zone for less than about 2 s. Short
  field occupancies can be missed, so the field medians may be slightly too high.

## Results — attempt 3 (run 2026-12-04)

**Passage refit (train days):** same settings as attempts 1–2: max recall B: P3, P8; passage 12/12/12/10/12 s.
- The longer zones change the fit errors at 12 s: P8 38 → 9 points, P3 25 → 22, P1 9 → 16 (worse).

**Validation:**
- **V1:** 26/35 within 3 s (attempt 2: 29), worst 7.4 s (P1 plan E) → **FAIL**.
- **V2:** 26/35 within 15 points (same as attempt 2), worst 36 → **FAIL**.
- **V3:** 30/35 → PASS (reported).
- **V5:** PASS.
- **Not accepted.** Files: `validation/attempt3/`.

**What changed against attempt 2:**
- **% gap-outs:**
  - P8 plan G +32 → +22.
  - P3 plan A +37 → +33, plan G −5 → −12.
  - P1 and P3 at night are unchanged (P3 E/F +36).
- **Avg split:** three pairs moved just past 3 s: P4 A −3.0, P4 E −3.5, P8 G −3.7.

**Reading:** the measured zones are physically closer to the field (30–36 m), but they do not fix the remaining
misses. Those misses do not move with either the gap time or the zone length:
- P3 at night is +36 at every gap time on the train days.
- P1 in plans D and G (the plans where the NB left lags) is −29 / −20 at every gap time.

So the remaining misses are in how the controller sequences and ends phases (lagging P1; P3 at night ending at its
force-off a third of the time in the field), not in detection.

### Diagnosis before attempt 4 (train days only, 2026-12-04)

The field evidence compares GDOT's per-cycle Split Monitor dots (1-hour and 10-minute windows, train day 2026-08-31,
`debug/fetch_sm_window.py`, cache `tools/cache/split_window/`) with the T&A charts of the same cycles.

1. **Labels of greens that rested until the barrier differ by barrier group.**
   - **P8 (side-street group), 07:06:51–07:07:44:** the last vehicle left ch31 at 07:06:59. P8 then stayed green
     about 42 s, until ring 1 (P3, still occupied) was forced off. GDOT dot: **force-off**.
   - **P1 lagging in plan D (Peachtree group, with the coordinated phases), 20:32:00–20:32:10:** no vehicle during
     the whole green. P1 stayed green until P6 ended at the barrier. GDOT dot: **gap-out**.
   - In the 20:00–21:00 chart, lagging P1 ran its full 20 s split in both gap-out and force-off cycles.
   - So "rested until the force-off = force-off" (attempts 2–3) is right for the side-street group, but not for the
     Peachtree group. With that rule the model labels lagging P1 as force-off almost always. On the train days this
     is P1 plan D −29 and plan G −20, at every gap time.
2. **The controller caps some phases at their split in some plans.** The Split Monitor 85th-percentile split never
   goes past the programmed split for, e.g., P1 in plan E (12 train bands; avg 14.6 s, p85 15.0 s for a 15 s
   split). In plan A, P1 is over its split in all 29 bands. The model uses fixed force-offs everywhere, so a phase that
   starts early runs past its split. Model P1 in plan E: +7.4 s.
3. **Morning permissive left turns (not changed in attempt 4):**
   - Field: 5–7 % of NB left vehicles at 07:00–10:00 cross outside the protected arrow (count zone ch65, train-day
     charts).
   - Model: 26–37 % in the same hours.
   - Fewer vehicles are left for the protected arrow, so model P1 in plan A gaps out early. Kept for a later
     attempt (driver gap acceptance).

## Attempt 4 — registered 2026-12-04, before its fit and validation run

**Two changes, both from timing evidence, not from validation statistics:**

1. **Termination label:** the rule from attempt 2 now applies only in the side-street barrier group (P3/P4/P8). A
   resting phase in the Peachtree group keeps "gap".
   - `signal.json` `"termination_label": "force_at_force_off_noncoord"`.
   - Engine option in `nema.py`; behaviour unchanged.
2. **Floating force-off per plan:** `force_off_mode.py` applies 137's rule per (phase, plan) instead of per phase.
   - **Rule:** floating when the Split Monitor p85 split is ≤ split + 0.5 s in every train-day band of that plan
     where the phase was served.
   - **Result:** A: P4, P8; B: P1, P4, P5, P8; C: P1, P4, P8; D: P4, P8; E: P1, P4, P5, P8; F: P8;
     G: P1, P4, P8. All other phases keep the fixed force-off.
   - **Deviation from 137, disclosed:** 137 applied the rule per phase, so a phase there is floating in all plans
     or none.

**Unchanged:** zone lengths (attempt 3), demand and network.

**Then:** refit max recall and passage on the train days (`validate.py fit-passage`). Then `run` + `score` on the
same validation days, with the criteria unchanged.

## Results — attempt 4 (run 2026-12-04)

**Passage refit (train days):** same settings again: max recall B: P3, P8; passage 12/12/12/10/12 s.

**Validation:**
- **V1:** 28/35 within 3 s, worst 5.7 s (P1 plan F) → **PASS** (first time).
- **V2:** 28/35 within 15 points (enough), but worst 36 > 30 → **FAIL**. The pairs over 30: P3 plan A +33,
  plan E +36, plan F +36.
- **V3:** 30/35 → PASS (reported).
- **V5:** PASS.
- **Not accepted**, only because of the V2 maximum. Files: `validation/attempt4/`.

**What changed against attempt 3:**
- P1 plan D −29 → −3, plan G −20 → +5 (label rule).
- P1 plan E: avg split +7.4 → +0.7 s, gap-outs +11 → −11 (floating force-off).
- P5 plan E avg split +4.3 → +1.3 s.

**Still off:**
- % gap-outs: P3 plan A +33, plans E/F +36; P1 plan A +29, plan F +16; P8 plan G +22; P5 plan D −16.
- Avg split: P1 plan F +5.7 s; P3 plans E/F +3.8 s; P8 plan G −3.7 s; P4 plans A/E/G −3.0 to −3.4 s.

**Next diagnosis (train days):**
- **Collier left at night:** in the field a waiting car keeps the zone on 8–15 s after the green starts, then the
  green ends 2–3 s later. That end often lands on P3's short night split, hence the field's 33 % force-offs.
- Hypothesis: the field zone reaches past the stop bar into the turn path. The model zone ends at the stop line.
- This can be measured on the charts: the time from green start until the first waiting car's zone goes off. It
  would be fitted together with the zone length from attempt 3.
- **NB left in the morning:** too many permissive lefts in the model (5–7 % in the field against 26–37 %).

## Attempt 5 — registered 2026-12-04, before its zone fit results, passage fit and validation run

**One change: where each stop-bar zone sits.**
- Attempt 3 fitted only the length upstream of the stop line (L). Now each zone also gets a reach J past the stop
  line, into the vehicles' path. This uses the existing `into_junction` option of `atsc/sim/detectors.py`, extended
  to turn-only lanes.
- **Field:** two times per zone, from the same train-day T&A windows (`calibrate_into.py field`):
  - **PASS:** attempt 3's single-vehicle occupancy.
  - **CLEAR:** the time from green start until the zone of the car already waiting there goes off.
- **Field medians, PASS / CLEAR:**

  | zone | PASS s | CLEAR s |
  |---|---|---|
  | ch1 | 3.45 | 10.9 |
  | ch9 | 3.37 | 6.2 |
  | ch10 | 3.08 | 9.6 |
  | ch11 | 2.13 | 5.0 |
  | ch12 | 2.86 | 9.7 |
  | ch19 | 2.79 | 7.6 |
  | ch31 | 3.23 | 11.9 |

  - 50 windows: the 48 + the night probe + one extra 07:05 window fetched for the attempt-4 diagnosis, all train
    days.
- **Model:** joint grid L {8, 12, 16, 24, 30, 36} m × J {0, 4, 8, 12, 16, 20} m, on 4 train weekdays.
  - The chosen pair per zone minimises the summed relative error of the two times.
  - J is capped by the first internal lane of the movement: P1 4.9 m, P5 7.9 m, driveway left 7.7 m.
- Nothing in the zone fit reads gap-out shares or validation-day values.

**Then:** refit max recall and passage on the train days, then `run` + `score` with the criteria unchanged. The
attempt-4 label and floating force-off rules stay.

## Zone fit and results — attempt 5 (run 2026-12-04)

**Zone fit (train days, `calibration_zones/sim_into.json`).** Chosen length L upstream / reach J past the stop line,
with field vs model CLEAR time:

| zone | L | J | CLEAR s, field / model |
|---|---|---|---|
| ch1 | 30 m | 4.9 m (capped) | 10.9 / 9.0 |
| ch9 | 36 m | 0 | 6.2 / 7.0 |
| ch10 | 12 m | 14.2 m (capped) | 9.6 / 8.5 |
| ch11 | 8 m | 0 | 5.0 / 7.5 |
| ch12 | 8 m | 20 m | 9.7 / 5.5 |
| ch19 | 24 m | 7.9 m (capped) | 7.6 / 4.0 |
| ch31 | 30 m | 16 m | 11.9 / 9.5 |

- Model PASS is 3.0–3.5 s for every zone, against 2.1–3.5 s in the field.

**Passage refit:** max recall B: P3, P8; passage P1 12, P3 12, P4 12, P5 8 (was 10), P8 12 s.

**Validation:**
- **V1:** 30/35 within 3 s, worst 5.9 s (P1 plan F) → **PASS**.
- **V2:** 27/35 within 15 points, worst 35 → **FAIL**.
  - Over 30: P3 plan E +33, plan F +35.
  - Over 15: P3 plan A +28; P1 plan A +20, plan F +17; P8 plan G +20; P3 plans D/G and P5 plan D at the 15
    border.
- **V3:** 31/35 → PASS (reported).
- **V5:** PASS.
- **Not accepted.** Files: `validation/attempt5/`.

**Against attempt 4:**
- Better: P1 plan A +29 → +20; P3 plan A +33 → +28; V1 28 → 30.
- V2 count 28 → 27: P3 plan D −9 → −15 and plan G −12 → −15 now sit at the border.
- The Collier left at night is still +33/+35.

**What is left:** one phase, P3 (Collier left), at night and in the morning plan.
- At night (plan E, train-day charts), P4 leads P3 as modelled. Field P3 greens last 9–20 s and end together with P8.
- The model's P3 greens are about 4–5 s longer and end by gap. The 12 s effective gap time holds them after the
  last car.
- The same gap time is needed for the daytime plans, where the field runs P3 close to its force-off.

### Evidence before attempt 6 (train days only, 2026-12-04)

Per-cycle Split Monitor dots at night (`night_max.py`, `debug/pull_sm_night_7111.py`):
- **Windows:** 13 train days, 22:00–24:00 (plan E) and 00:30–03:30 (plan F).
- **Reader limit:** it finds the blue force-off dots reliably but misses some of the faint olive gap-out dots. So only
  durations are used, not shares.

**What the dots show:**
- **Collier left (P3), force-off cycles:**
  - Plan E (split 20 s): median 22.2 s, most common 20–21 s, 203 cycles.
  - Plan F (split 18 s): median 18.9 s, most common 18–19 s, 112 cycles.
- **Driveway (P4), which runs just before P3:** skipped in about two-thirds of night cycles.
- With the fixed force-off the model uses, P3 would then start early and could run up to about 50 s. Instead, the
  field cuts P3 at about its own split.
- **A different hypothesis is not supported:** a fixed maximum green below the split. The force-off durations sit at
  the split, not below it.
- **Why the attempt-4 rule missed this:** it labelled P3 E/F as fixed because the p85 split is above the split in most
  bands. That comes from a minority of long cycles: 90th percentile 30.5 s (E) and 23.4 s (F).

## Attempt 6 — registered 2026-12-04, before its fit and validation run

**One change:** P3 gets a floating force-off (green capped at split − yellow − red) in plans E and F, from the
per-cycle evidence above.
- Everything else is as in attempt 5.
- **Disclosed:**
  - The rule source differs from attempt 4's p85 rule (per-cycle force-off durations instead).
  - The minority of long P3 cycles at night will not be reproduced.

**Then:** refit max recall and passage on the train days, then `run` + `score` with the criteria unchanged.

## Results — attempt 6 (run 2026-12-04)

**Passage refit:** max recall B: P3, P8; passage P1 12, **P3 8** (was 12), P4 12, P5 8, P8 12 s.

**Validation:**
- **V1:** 32/35 within 3 s, but worst 7.7 s (P1 plan F) > 6 → **FAIL**.
- **V2:** 28/35 within 15 points, worst 41 (P3 plan A) → **FAIL**.
- **V3:** 30/35 (reported).
- **V5:** PASS.
- **Not accepted.** Files: `validation/attempt6/`.

**What the change did:**
- **The night Collier left is fixed:** P3 plan E +33 → −10, plan F +35 → −13; avg split +4.9/+4.4 → −0.6/−0.5 s.
- **But the gap-time refit moved P3 from 12 s to 8 s.** That one value is shared by all plans, so the daytime plans
  got worse: P3 plan A +28 → +41, plan C +7 → +28.
- **Knock-on effects in the same barrier group:** P8 plan G +20 → +34; P1 plan F +5.9 → +7.7 s (P1 starts earlier
  overnight when P3 ends earlier).

**Reading:** the night cap is supported by the field, and it fixes the night. What is left is the single gap time per
phase, shared by all plans: the day plans need 12 s, the night now needs less. So far the model has found no physical
cause for the day plans' long Collier-left greens.

### Discharge check after attempt 6 (train days only, 2026-12-04) — no attempt 7 registered

**Question:** do Collier left turners (P3) discharge more slowly in the field, so that the field's long daytime greens
come from vehicles rather than from a long gap time?

**Field** (39 one-minute T&A windows over daytime P3 greens, 13 train days × 10:00 / 13:30 / 17:00;
`debug/pull_p3_1min_7111.py`; count zones ch81 / ch82, exact at about 17 px/s):
- First vehicle at the count zone: 5.5 s after green start.
- Per lane: median 3.0 s between vehicles (p25 2.4 s).
- Both lanes together: median 1.88 s; 2.72 green seconds per vehicle.

**Model** (`calibrate_turn_speed.py`, 4 train days, P3 greens 09:30–17:30):
- Both lanes together: median 1.5 s; 2.53 green seconds per vehicle; idle time after the last vehicle about 8 s
  (field 2–5 s, `p3_discharge.py`).
- **Turn-speed grid** (left-turn path speed, SUMO default 9.4–10.5 m/s):

  | turn speed | median headway | green s per vehicle |
  |---|---|---|
  | 8 m/s | 1.5 s | 2.57 |
  | 6.5 m/s | 1.5 s | 2.62 |
  | 5 m/s | 1.5 s | 2.70 |
  | 4 m/s | 2.0 s | 2.77 |

  The headway moves in 0.5 s steps (model step).

**Reading:**
- The field discharges somewhat more slowly: about 10–25 % more green per vehicle, and a short idle tail.
- The model only reaches the field's values at 4–5 m/s (9–11 mph), a very slow turn for a double left. Its discharge
  is also partly limited by the single upstream Collier lane.
- So this is not a clear physical cause, and no turn-speed change is made.
- `run.py` now accepts `lane_max_speed` overrides (off by default, nothing set).

**Status of 7111 validation:**
- Six registered attempts; none accepted.
- **Best by the pass criteria: attempt 5.** V1 PASS (30/35, worst 5.9 s); V2 FAIL (27/35, worst 35: P3 at night).
- **Attempt 6** fixes the night P3 with field evidence (cap at the split). Because one gap time is shared by all
  plans, the daytime P3 gets worse.
- **Open issue:** why the field keeps the Collier left green long in the daytime plans (field idle tail 2–5 s with
  fewer vehicles per green than the model).

## Attempt 7 — registered 2026-12-04, before its calibration runs, passage fit and validation run

**Base:** attempt 6 settings. These include the P3 night cap, which is field evidence.

**Change 1 — how readily drivers turn left on the flashing yellow arrow** (`calibrate_permissive.py`):
- **Field:** share of left turners crossing outside their protected arrow, per window time. Train-day Step-3
  charts; count zones ch65 (NB left) and ch97 (SB left).

  | window | NB left | SB left |
  |---|---|---|
  | 07:00 | 0.06 | 0.92 |
  | 08:30 | 0.07 | 0.64 |
  | 10:00 | 0.05 | 0.88 |
  | 12:00 | 0.30 | 0.55 |
  | 13:30 | 0.18 | 0.66 |
  | 15:00 | 0.57 | 0.68 |
  | 17:00 | 0.60 | 0.64 |
  | 18:30 | 0.39 | 0.76 |

- **Model:** the same share from the stop-line crossings, the hour starting at each window time, 4 train weekdays.
- **Grid:** SUMO `jmTimegapMinor` {1, 2, 3, 4, 5, 6} s (default 1 s), for all vehicles.
- **Rule:** smallest mean |model − field| over the 16 window × movement cells with ≥ 10 field vehicles.
- **Note:** the setting applies to every vehicle, so right turns on red and driveway exits are affected too. This is
  disclosed.

**Change 2:** refit max recall and passage on the train days by the unchanged rule.

**Then:** `run` + `score` on the same validation days, with the criteria unchanged.
- If the refit gap times are still at the 12 s edge, attempt 7 stops there and reports it. A direct gap-time
  measurement would then be registered as attempt 8.

### Attempt 7 — calibration result and amendment 1 (2026-12-04, before the passage fit and the validation run)

**Gap-acceptance grid** (`calibration_zones/permissive_sim.json`):
- `jmTimegapMinor` 4.0 s wins by the registered rule: mean |diff| 0.155, against 0.182 at the 1 s default. It is
  applied (`sim.json` vtype).
- The setting barely moves the shares:
  - NB left 07:00: 0.22 at 1 s, 0.14 even at 6 s; field 0.06.
  - SB left: about 0.33–0.59 at every value; field 0.55–0.92.
- So gap acceptance is not the main cause.

**Why — the field pattern runs against the opposing flow** (TMC, train-day means at the window times):

| window | NB left share outside arrow | opposing SB through |
|---|---|---|
| 07:00 | 0.06 | 568/h |
| 10:00 | 0.05 | 690/h |
| 12:00 | 0.30 | 976/h |
| 17:00 | 0.60 | 1,233/h |

- With the lightest opposing flow, the morning has almost no flashing-yellow turns.
- Of the few morning vehicles counted outside the arrow, about half are counted ≤ 6 s after the yellow ends. Those
  are late counts of the arrow's own queue, from where the count zone sits. At 12:00 and 17:00 almost all are
  counted later, during the opposing green.
- **Reading:** GDOT runs the NB left **protected-only** (no flashing yellow) in the morning plans A and B. This is
  inferred from the data. The time-of-day setting itself is not published in ATSPM. Disclosed.

**Amendment 1:** NB left (P1) protected-only in plans A and B (`signal.json` `protected_only`; `signal.py` gives
those links no permissive service in those plans).
- **Rule:** a plan's left turn is protected-only when its field share outside the arrow is ≤ 10 % in every window of
  that plan. This holds for NB left in A (07:00) and B (08:30, 10:00). It holds for no SB left window and for no NB
  window in other plans.
- **Not addressed:** SB left turners are less permissive in the model than in the field (0.33–0.59 against
  0.55–0.92). Reported.

**Then (unchanged):** passage refit, `run`, `score`.

## Results — attempt 7 (run 2026-12-04)

**Passage refit:** P1 12, P3 8, P4 12, P5 8, P8 12 s. Three phases are still at the 12 s edge, so attempt 7 stops
here, as registered.

**Validation:**
- **V1:** 32/35 within 3 s, worst 7.9 s (P1 plan F) → **FAIL**.
- **V2:** 28/35 within 15 points, worst 41 (P3 plan A) → **FAIL**.
- **V3:** 30/35 (reported).
- **V5:** PASS.
- **Not accepted.** Files: `validation/attempt7/`.

**What the protected-only morning NB left did:**
- P1 plan A gap-outs +30 → **+7**: the morning NB left now matches.
- P1 plan B −8 → −23: with no flashing yellow, the arrow keeps more cars and, at a 12 s gap time, gaps out less
  than the field.
- P1 plan D skips −3 → −12.
- Other pairs are much as in attempt 6. Still off: P3 plans A/C +41/+27, P8 plan G +35, P1 plan F +7.9 s.

**Next:** attempt 8 — measure the gap time directly instead of fitting it.

## Attempt 8 — registered 2026-12-04, before its zone fit, validation run and score

**Evidence** (train days; `passage_direct.py`, `calibrate_zones/passage_direct.json`, `field_calls.json`):
- **The controller's gap time is measured, not fitted.**
  - GDOT's T&A charts draw the phase call: event 43 = call on, event 44 = call off. In a green that ends with no new
    call, the time from the last call drop to the green's end is the gap time.
  - Medians: P3 2.93 s, P4 2.93 s, P5 2.79 s, P8 2.64 s (from greens shorter than any split); P1 3.52 s (all greens).
  - The values are tight (p25–p75 within about 0.3 s): about 3 s, not 12 s.
- **The phase call stays on much longer than a single presence zone.** Each lane also has a count zone assigned to
  the phase. Medians:

  | phase | call length inside green (single vehicle) | call clear time at green start |
  |---|---|---|
  | P1 | 2.9 s | 9.5 s |
  | P3 | 3.2 s | 14.7 s |
  | P4 | 2.4 s | 13.0 s |
  | P5 | 2.9 s | 8.1 s |
  | P8 | 3.5 s | 33.4 s |

  - With a 3 s gap time, this long call is what keeps the field's daytime greens long. Attempts 1–7 fitted a 12 s
    gap time to stand in for it.

**Changes (two, both measured):**
1. **Gap time = measured,** rounded to the 0.5 s model step: P1 3.5, P3 3.0, P4 3.0, P5 3.0, P8 2.5 s. No
   passage fit is run.
   - Max recall by the unchanged train-day rule: B: P3, P8.
2. **Stop-bar zones fitted to the phase call** (`calibrate_calls.py`):
   - Per phase, one zone length L and one reach past the stop line J for all its zones.
   - Joint grid L {8–36} × J {0–20} m, 4 train weekdays, with the measured gap times.
   - Chosen by the smallest summed relative error of the two call times.
   - Replaces the attempt-5 zone settings.

**Kept from attempt 7:**
- the label rule;
- floating force-off per plan, including the P3 night cap;
- protected-only NB left in plans A and B;
- `jmTimegapMinor` 4 s.

**Then:** `run` + `score` on the same validation days, with the criteria unchanged.

## Results — attempt 8 (run 2026-12-04)

**Zone fit to the phase call** (`calibration_zones/sim_calls.json`): the model cannot hold the call as long as the
field.

| phase | call clear time, field | model (best grid point) |
|---|---|---|
| P3 | 14.7 s | 10.5 s |
| P4 | 13.0 s | 8.0 s |
| P5 | 8.1 s | 4.0 s |
| P8 | 33.4 s | 10.5 s |

**Validation:**
- **V1:** 8/35 within 3 s, worst 20.9 s → **FAIL**.
- **V2:** 12/35 within 15 points, worst 75 → **FAIL**.
- **Not accepted.** With the measured 3 s gap time, side-street and left-turn greens are far too short, by up to 21 s
  (P8 plan G). Files: `validation/attempt8/`.

**Why — the call events cannot be read as detector occupancy:**
- Example, P8, 2026-08-31 07:02:12–07:02:59: the call (43 at 07:01:20 → 44 at 07:02:58) stayed on through
  07:02:25–07:02:52.
- In that time no P8 detector shows a vehicle: not ch31 (presence), ch117 (count) or ch123 (exit).
- So the field call is held by something the charts do not show: detector memory or another input. The model has no
  equivalent.
- The ~3 s tails at the end of gap-out greens are still a real reading of the gap timer.
- The fitted 12 s gap time of attempts 1–7 is therefore not just a stand-in for longer zones. It reproduces a call
  that the field holds without visible vehicles.

**Working model files restored to attempt 7:** `sim.json` from `validation/attempt7/`, zones from attempt 5
(`validation/attempt5/detectors_attempt5.json`). `signal.json` is unchanged since attempt 7.
