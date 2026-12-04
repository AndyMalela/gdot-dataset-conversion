# Site 7111 — model-building log (for the paper's "Proposed approach")

SR 9 Peachtree Rd @ Collier Rd, simulated with its neighbours 7110 (Brighton Rd, ~190 m north) and 7112
(Palisades Rd, ~210 m south). Chosen 2026-11-22 from the GDOT sensor screen (`intersections/SITE_SCREENING.md`,
`intersections/7111/SCREENING.md`). Same format as `atsc/sites/137/MODEL_LOG.md`: one entry per step — what,
why, data, rule, result.

## Step 0 — site choice (2026-11-22)

- Why 7111: every movement except the Peachtree right turns has its own count-only radar zone in each lane (the
  lesson from 137: presence-zone "counts" are not vehicle counts); its own counts balance (exits − entries
  −1 % to +12 %, the gap being the uncounted right turns); clean detector behaviour on the T&A chart.
- Known issues, disclosed from the start: 7111's radar counts are ~11-16 % below 7110's loops on the link
  between them (constant at every hour; cause not known — radar miss or driveway inflow); 7111's advance radar
  counts are broken (so GDOT's arrival-based reports there are not usable); 7112's southbound count is 0 every
  day; the Peachtree right turns at 7111 are not counted and must be inferred.
- Manual checks requested from the user: `intersections/7111/MANUAL_CHECKS.md`.

## Step 1 — base data pull (started 2026-11-22)

- Period: weekdays 2026-08-31 .. 2026-11-20 (~58 days), for 7111, 7110 and 7112.
- Pulled: turning-movement counts (5-min), Split Monitor charts per day (timing plans per band) and GDOT's per-plan
  statistics read from them (`debug/pull_7111.sh`). Later, after the day split is written: Timing & Actuation
  windows on train days (controller measurements) and the outcome reports.
- Rule: no train / validation / test split is chosen yet; until it is written down (VALIDATION.md for 7111),
  the data are only checked for completeness, not analysed.

## Note 2026-11-22 — 7111 is a three-leg public intersection plus a signalized driveway

User pointed out that Peachtree @ Collier is a T. OpenStreetMap confirms: Collier Rd NW meets Peachtree from the
west only; the east approach in GDOT's configuration is a driveway (service roads only in OSM), carrying ~1,900
vehicles/day each way. It has its own phase (P4) and is modelled, but the intersection is simpler than 137
(which has a real four-leg cross street). Consequence for the thesis' "simple vs busier/more complex" contrast:
7111 is busier than 137 but not more complex in layout; 8185 (true four legs, dual lefts everywhere) is the
more complex candidate.

## Note 2026-11-22 — leg layout of the corridor (user check)

7111 (Collier Rd NW) and 7112 (Palisades Rd NE): public cross street on one side, signalized driveway to a
building/complex on the other (user, Google Maps; OpenStreetMap agrees). 7110 (Brighton Rd): three-leg (user);
GDOT's configuration still lists EB and WB Brighton approaches with counts (EB ~990/day, WB ~2,400/day) — open.
All driveway approaches that have a signal phase are modelled with that phase and their counted demand.

## Step 1b — geometry and signal heads from imagery (2026-11-27)

The user checked 7111 on Google Maps (Street View dated 2025, aerial). Full answers are in
`intersections/7111/MANUAL_CHECKS.md` (section "Answers so far").

Summary:
- The east leg is a Chick-fil-A drive-through and parking (a driveway with its own phase, P4).
- Collier: 2 left-only lanes (86 m long) + 1 through-right lane, and 1 lane out.
- Peachtree: 3 SB lanes, 2 NB lanes and a two-way left-turn lane, which becomes the left-turn bay at the signal.
- Left-turn signal heads match GDOT's phase table on all four approaches:
  - flashing yellow arrow (protected + permissive) on Peachtree NB and SB and on the driveway;
  - 2 red/green arrow heads with no flashing-yellow sign on Collier EB (protected only).
- Crosswalks with push buttons on all four legs.
- No speed sign seen. GDOT's configuration gives 35 mph on Peachtree.

Consequences for the model (to agree before results):
1. **Two-way left-turn lane between the signals.**
   - The lane lets drivers turn left into driveways mid-block. Those turns are not counted anywhere.
   - They are one possible part of the steady 13–16 % gap between 7111's north exit and 7110's NB count (Step 0
     neighbour check), together with the hospital entrances.
   - Planned treatment: no mid-block turns in the network. This is a disclosed deviation. The link mismatch is
     reported as measured.
2. **Collier speed.** No posted sign was seen and GDOT's field is blank. A Collier speed would need an outside
   constant (e.g. a statutory default), and it would have to be flagged.
3. **Bus stop on Peachtree NB, far side.** Not modelled unless a pull-out is ruled out and buses are frequent; any
   such data would be outside ATSPM. Flag as a known simplification.

### Step 1c — follow-up answers (2026-11-27)

- The two-way left-turn lane runs the whole length of each block. There is no fixed bay length.
- Peachtree rights use the outer through lane (shared through-right); there is no right-turn lane.
- Collier's double left: 86 m at full width + 12 m taper.
- The driveway exit has 2 lanes: left only, and through-right.
- No "No Turn on Red" signs, so right turn on red is allowed on all approaches. No U-turn signs.
- No bus signs seen.

Proposed network treatment (to agree before results):
- **Peachtree left-turn storage.** SUMO has no shared two-way left lane. Proposal: split each block's centre lane at
  the middle, so each direction gets about half the block (~95–105 m) as its left-turn lane at its own signal.
  - This is a disclosed simplification: both directions can really use the whole lane.
  - It is only a binding limit if a left-turn queue goes past half the block.
  - Check after building: the simulated maximum left queue against the half-block length.
- **Peachtree rights** come from the shared outer lane (no inferred turn bay).
- **Right turn on red** is allowed on every approach (no signs).
- **No U-turns** are modelled: ATSPM counts none.
- **No buses** are modelled.

### Step 1d — decision on the two-way left-turn lane (user, 2026-11-27)

The user decided: the centre lane is modelled as a **left-turn lane for traffic approaching 7111**, over the whole
modelled length of each Peachtree leg. Use in the outbound direction is ignored (it is a mid-block driveway turn
that nothing counts).
- Replaces the "split at mid-block" proposal of Step 1c.
- Disclosed simplification: in reality, mid-block lefts in both directions also use this lane.
- **Open point for the corridor model.** The north block (7111–7110, ~190 m) is also the approach of 7110's NB left
  (~950 vehicles/day). That left needs its own storage at 7110. To resolve with the user: the length of 7110's NB
  left bay (the solid-white part on the aerial), or another rule.
- 7112 has no conflict: its NB left is shared with through (lane 1), and there is no SB left on Peachtree there.

### Step 1e — can the driveway's through/right split be inferred? (2026-11-27)

Question (user): can the driveway's through vs right split (GDOT "WB_TR", ~1,040/day) be inferred from the exit
counts, or from the split monitor?

**(a) Daily flow balance at the four exits.**
- Data: 37 complete weekdays, Sep 1 – Nov 6. Days from Nov 9 on were not used (proposed test window).
- Unknowns: driveway through and right; Collier through and right; Peachtree NB right; Peachtree SB right.
- Assumption: Peachtree rights are made from the shared outer through lane (user check), so its lane count zone
  counts them inside NB_T and SB_T.
- Six equations (4 exits + the 2 combined through-right counts) but only five independent, because total in =
  total out. So **one unknown stays free**.
- Requiring every flow ≥ 0 leaves a range:
  - 32 of 37 days: driveway through ~0 to 50–1,100 per day, and right correspondingly ~0–1,100. **Too wide to use.**
  - 5 of 37 days: no non-negative solution (Sep 1, Sep 16, Oct 7, Nov 3, Nov 5). The counts there do not balance
    (exits − entries +2,400 to +6,300).
- Script: inline check, not kept. Result recorded here.

**(b) Split Monitor.** Reports only how long each phase was green and why it ended. It cannot say where vehicles
went.

**(c) Proposed: exit-zone hits timed against the phase that is green.**
- Uses the event log behind Timing & Actuation. Exit zones: north ch107/108, east (Chick-fil-A) ch123, south
  ch75-77, west (Collier) ch91.
- During P4 (driveway green), Peachtree is red and Collier's left (P3) is not running. So:
  - north-exit hits = driveway rights;
  - west-exit hits = driveway throughs.
- During P8 (Collier through-right green), east-exit hits = Collier throughs.
- Then the other splits follow from the counts.
- Error sources to quantify:
  - right turn on red from other approaches into the same exit (allowed everywhere);
  - the travel time from stop line to exit zone (offset to fit);
  - radar misses at the exit zones.
- Only on training days, after the test days are locked. The cached 2026-11-11 window is inside the proposed test
  window and is not used.

## Step 2 — day split locked; site selection written; how busy (2026-11-27)

- **Day split** (`split.json`, `VALIDATION.md`):
  - train Aug 31 – Oct 9 (29 weekdays);
  - validation Oct 13 – Nov 6 (19 weekdays);
  - **test locked Nov 9 – 20 (9 weekdays)**;
  - federal holidays (Sep 7, Oct 12, Nov 11) excluded.
  - Exposure before the split is disclosed: screening saw daily count totals of Nov 9–13.
- **Site selection record:** `intersections/SITE_SELECTION.md` (criteria, funnel 2,689 → 130 → 63 → 48 → 6,
  decisions, weaknesses).
- **How busy** (`atsc/sites/y_compare.py` → `atsc/sites/Y_COMPARISON.md`, train days):
  - peak Y = 0.47 at both 7111 and 137 (137 as reported; 0.58 with its undercount estimate);
  - 7111 carries ~1.8× the vehicles/h of 137 but over more lanes;
  - 7111's non-coordinated phases hit force-off/max-out in 38–76 % of cycles (137: 15–52 %).
  - So 7111 = more volume, tighter timing, more complex layout; **not** a higher flow ratio. Reported as such.

## Step 3 — through/right split of the driveway and Collier approaches from exit zones (rule written 2026-11-28, before reading any window)

**Problem.** The driveway (P4) and Collier (P8) each have one shared through-right lane, with a single count
(WB_TR, EB_TR). The split decides where the traffic goes. The daily flow balance leaves one unknown free
(Step 1e).

**Data.** Timing & Actuation charts, 5-min windows, phases 1, 2, 3, 4, 5, 6, 8, with lane-by-lane count rows
(`tools/lanecheck/tna_fetch.py`).
- **Days:** every other usable train day, 13 days — 08-31, 09-02, 09-04, 09-09, 09-11, 09-15, 09-17, 09-21,
  09-23, 09-25, 09-29, 10-06, 10-08.
- **Windows:** 07:00, 08:30, 10:00, 12:00, 13:30, 15:00, 17:00, 18:30. Plus the format test window 09-16 12:00.
- No validation or test day is used.

**What the test window showed** (09-16 12:00, looked at only to check the chart format):
- The exit zones are drawn as count rows: west exit ch91 on the P4 chart, north exit ch107/108 on P6, east exit
  ch123 on P8, south exit ch75-77 on P2.
- The approach lane-count zones (ch86, ch117) also fire during red. So they count **arrivals**, not departures, and
  only the exit zones give departure times.

**Rule.**
1. **Driveway through** = west-exit (ch91) hits inside the P4 service window, minus the SB right-on-red estimate for
   that window.
   - **P4 service window** = P4 green start + 1 s to the end of P4 red clearance + 3 s (travel to the exit zone).
   - Nothing else can reach the west exit then: Peachtree is red, NB left (P1/P6) is not running, Collier (P8)
     goes east or south.
2. **SB right-on-red rate** = west-exit hits per second during P3-only time (Collier left on, P4 not on), with the
   same 3 s lag. In that time the only source for the west exit is the SB right on red. The rate is applied to the
   P4 service window.
3. **Collier through** = east-exit (ch123) hits inside the P8 service window, minus the NB right-on-red rate (east-exit
   hits per second during P4-only time without P8 — if none exists, during P3 time without P8).
4. **Exit-zone detection ratio:** west-exit hits during P1-protected-only time (NB left alone, Peachtree through red)
   ÷ NB-left lane-count hits (ch65) in the same cycles. Reported. Used to judge whether the exit zone misses vehicles.
   Shares (step 5) use the same zone for numerator and the approach count for the denominator, so a constant exit miss
   rate biases the share downward by that ratio → **the share is divided by the detection ratio if it differs from
   1 by more than 5 %**.
5. **Through share** = Σ driveway throughs ÷ Σ WB_TR count (ch86) over the same windows. Same for Collier. Pooled
   over all windows, and also reported by time-of-day window.
   - Uncertainty: bootstrap over days.
   - Right share = 1 − through share. Applied per 5-min bin to WB_TR and EB_TR in the demand.
6. **Reading markers:** markers per row counted with `tools/lanecheck/tna_count.py`-style column blobs; times from
   the plot frame (`tna_events.frame`). Any window whose phase displays cannot be read is dropped and listed.

No outcome of this step is compared with validation statistics before the rule is applied in full.

### Step 3 — amendment 1 (2026-11-28, before any estimate is computed)

These changes come from the phase sequence and chart format, seen on the format test window only (09-16 12:00, plus
a 1-min chart of 12:00–12:01 fetched to check the reader).

**Phase sequence.**
- Ring 1: … P2 → P4 → P3 (lagging Collier left) → P1 → P2 …
- Ring 2: … P6 → P8 → P5 → P6 …
- P8 (Collier through-right) runs during both P4 and P3.
- The portal also draws an "Overlap 4"; it is not in the approach table and is not used.

**Changes to the Step 3 rule.**
1. **Cycle-matched denominators.** The lane count zones (ch86, ch117) fire when vehicles arrive, also during red. So
   the denominator for one P4 service window is the ch86 hits from the end of the previous P4 service window to the
   end of this one. Only cycles whose two window ends are both inside the chart are used. Same for P8 with ch117.
2. **NB right-on-red into the east exit.** The fallback in rule 3 does not exist at 7111: P8 runs through the whole
   side-street barrier, and P1 always runs with P5, which feeds the same exit. So the Collier through share is
   reported as a **range**:
   - upper = all east-exit hits in the P8 service window;
   - lower = upper minus the SB right-on-red rate measured on the west exit (rule 2) × window length.
   - Assumption for the lower bound: NB and SB right-on-red rates are alike (both from a shared outer through lane).
3. **Detection-ratio check (rule 4) moves to the Collier double left.** The NB left also runs permissive in P6, so
   its departures are not confined to P1. The Collier left is protected only. New check: north-exit hits (ch107 +
   ch108) in the P3 service window ÷ Collier left arrivals (ch81 + ch82) in the matching cycle. The application rule
   is unchanged (divide the shares if the ratio differs from 1 by more than 5 %).
   - Caveat: both rows are dense platoons, where the 5-min chart can merge markers. So the ratio may be biased low.
     It is reported with that caveat.

**Reader check** (`atsc/sites/7111/tna_read.py`, 5-min chart against the 1-min chart, 12:00–12:01, read by eye) —
same events within ~1 s on the sparse rows:
- west exit ch91: 3/3;
- driveway TR count ch86: 2/2;
- east exit ch123: 4/4;
- Collier TR count ch117: 4/4.

### Step 3 — result (2026-11-28 pull, computed 2026-11-30)

**Pull:** 104 of 104 windows downloaded, plus the format test window. One window needed a retry (09-15 13:30
first returned no charts). None dropped. Output: `turn_split/exit_split.{json,md}`.

| quantity | pooled | 95 % CI (bootstrap over 14 days) |
|---|---|---|
| Driveway through share (of the TR lane) | 0.33 | 0.21 – 0.46 |
| Collier through share, upper (no NB right-on-red deduction) | 0.17 | 0.14 – 0.21 |
| Collier through share, lower | 0.12 | 0.09 – 0.17 |
| SB right on red into Collier | 24 veh/h | 17 – 33 |
| Detection ratio (north exit in P3 ÷ Collier-left arrivals) | 1.08 | 1.02 – 1.15 |

**Sample:**
- Driveway: 99 cycles with 258 TR-lane arrivals. It is small, so the CI is wide.
- Collier: 121 cycles, 1,090 arrivals.

**By time of day.** The driveway share swings from 0.01 (07:00, very little driveway traffic) to 0.52. With 10–60
arrivals per time window, the swing is within sampling noise. As the rule says, one pooled share is used for the
whole day.

**Detection ratio, applied as registered.** 1.08 is above the 5 % threshold, so the shares are divided by 1.08:
- driveway through **0.31** (right 0.69);
- Collier through **0.11–0.16** (right 0.84–0.89).

The ratio is above 1, not below as the caveat expected. Likely causes, not separated:
- the driveway's right turns on red also reach the north exit during P3;
- merged markers undercount the dense Collier-left arrival rows.

So the ratio mixes exit-zone detection with these two effects. The correction is small (−0.02 on the driveway
share), so it is applied as registered. The unadjusted values are kept above.

**In daily terms** (train-day means):
- Driveway TR ~1,040/day → ~320 through to Collier, ~720 right onto Peachtree NB.
- Collier TR ~4,600/day → ~500–740 through into the driveway, ~3,900–4,100 right onto Peachtree SB.

**Check against the flow balance.** The east exit (into the driveway) is ~1,800/day. It is fed by SB lefts (~560),
Collier through (~500–740) and NB rights. That leaves ~500–740 NB rights into the driveway, which is plausible. It
also falls inside the daily-balance ranges of Step 1e.

**Use in the demand.** WB_TR and EB_TR are split by these pooled shares in every 5-min bin. This is an estimate,
disclosed as such. The uncertainty (CI above) goes into the disclosure, and into a sensitivity run if the validation
is close.

## Step 4 — model scope (agreed with the user 2026-11-30)

The user chose the **middle option**:
- **7111 is modelled fully:** all four approaches, lanes from the imagery check, every movement, GDOT's detectors and
  controller.
- **7110 (Brighton, ~190 m north) and 7112 (Palisades, ~210 m south)** are each a simple signal on Peachtree only.
  - They hold and release the Peachtree through traffic with GDOT's real timing for that day, read from their
    plans and Split Monitor.
  - Their side streets and turns are not modelled.
  - Purpose: keep the platoon arrivals that GDOT's coordination at 7111 is built for, so GDOT's plan is not
    disadvantaged by random arrivals.
- **Demand** comes from 7111's own counts only.
- **The RL controls 7111 only** (single agent, 7111's own detectors, the same inputs as at 137). The neighbours keep
  GDOT's timing whatever the RL does.
- **Reward** = 7111 delay, as at 137. Corridor-wide delay is reported as an extra result, written into the test
  plan before testing.

**Deviations to disclose** (list grows as the model is built):
1. **Neighbours reduced to Peachtree-only signals.** Their side-street entries and exits, and their Peachtree turns,
   are left out. Traffic entering Peachtree from Brighton and Palisades is already inside 7111's counts (it arrives
   as 7111 NB/SB traffic). What is lost: the extra platoon structure from the neighbours' side-street phases, and
   any queue interaction with their turning traffic.
2. **Two-way left-turn lane = inbound left lane** over each modelled block (Step 1d).
3. **Mid-block driveway turns** (two-way left-turn lane, hospital entrances) are not modelled.
4. **Through/right split** of the driveway and Collier shared lanes is estimated (Step 3). The Peachtree rights are
   inferred from the exit counts (method to be written before use).
5. **No buses, no U-turns.** Right turn on red is allowed everywhere (no signs).

## Step 5 — building the model (started 2026-11-30)

### 5a. Network (`network/build_net.py` → `network/7111.net.xml`, `junction.json`)

- **Plain SUMO XML, not the OSM import.** Only the road centre lines are taken from OSM. The lanes come from the
  user's imagery check and GDOT's detector configuration. OSM splits the two-way left-turn lane into alternating
  pieces, so its lane tags cannot be used.
- **Peachtree:** from 135 m south of 7112 to 193 m north of 7110.
  - Blocks: 7112 → 7111 196 m (NB edge), 7110 → 7111 171 m (SB edge); lengths are lane lengths between the
    junction areas.
  - Lanes: NB 2 through + the inbound left lane over the whole south block; SB 3 through + the inbound left lane
    over the whole north block; 2 NB lanes north of 7111; 3 SB lanes south of 7111.
  - Rights from the outer through lane.
- **Collier:** 1 lane each way for 470 m. The inbound side widens to 3 lanes (through-right + 2 lefts) for the last
  92 m: 86 m full width + half the 12 m taper. This is measured from the stop line, and the build script corrects for
  netconvert's trimming at the junction.
- **Driveway:** 47 m (the OSM service road to the end of the straight part), 2 lanes in (through-right, left) and
  1 out.
- **7110 and 7112:** through-only junctions with their own traffic lights (Step 4 scope).
- **Speeds:**
  - Peachtree 35 mph (GDOT configuration).
  - Collier 30 mph — **ASSUMPTION**, Georgia urban default (an outside constant, flagged).
  - Driveway 10 mph — **ASSUMPTION**.
- No U-turns.
- **Checks:**
  - netconvert gives 0 warnings.
  - Signal links mapped to phases with `tools/build_sim.py` `link_phases` and the new
    `intersections/7111/timing/phase_map.json` (from GDOT's approach table):
    - SB: right/through P2; left protected P5, permissive P2.
    - Driveway: through-right P4; left permissive P4.
    - NB: right/through P6; left protected P1, permissive P6.
    - Collier: right/through P8; double left P3.
  - Right turn on red is allowed on every right-turn link.

### Remaining build steps (plan)

- **5b. Controller (`signal.json`).**
  - Plans A–O come from the Split Monitor reads. Plans N and O have barrier mismatches ("unverified") and must be
    re-read before use; plans K and M lack P4/P8 and must be checked.
  - Clearances: `clearance.json`.
  - Min greens: from the darker green shade in the 105 train-day T&A windows (Step 3 pull).
  - Pedestrians: crosswalks on all legs; walk/flash times and push rates still to be read (PedDelay report or T&A
    with pedestrian intervals).
- **5c. Detectors (`detectors.json`).**
  - From GDOT's configuration: stop-bar presence zones (control), count zones, exit zones, advance zones (broken
    counts, not used).
  - Zone positions and lengths are not published → assumptions as at 137, to be listed.
- **5d. Demand (`movements.json`).** 7111's counts.
  - Driveway and Collier through-right split from Step 3.
  - Peachtree NB/SB rights are inside the outer-lane through counts. Rule to infer them from the exit counts: to be
    written before use.
- **5e. Neighbour signals.**
  - 7110 and 7112: Peachtree phases 2/6 with GDOT's plans. Side-phase time comes from their Split Monitor average
    splits.
  - Offsets to 7111 come from T&A windows taken at the same times (pull started 2026-11-30,
    `debug/pull_tna_neighbours_train.sh`, train days only).
- **5f. Calibration and validation.**
  - `sim.json`: driver model, saturation flow.
  - Pass criteria written into `VALIDATION.md` before the first validation run.
  - Fits on train days, then validation on validation days.

### 5b. Controller — progress (2026-11-30)

**Settings from the 105 train-day T&A windows** (`controller_from_tna.py` → `controller_tna.json`). Each value is the
median over 144–220 episodes per phase.

| Phase | Min green (darker green shade) | Yellow | Red |
|---|---|---|---|
| P1 | 3.8 s | 2.9 s | 2.9 s |
| P2 | 15.8 s | 4.1 s | 1.8 s |
| P3 | 3.8 s | 3.5 s | 2.9 s |
| P4 | 7.6 s | 3.5 s | 2.3 s |
| P5 | 3.8 s | 4.1 s | 1.9 s |
| P6 | 15.8 s | 4.0 s | 1.9 s |
| P8 | 5.9 s | 3.5 s | 2.3 s |

- Resolution is ~0.3 s per pixel.
- The older single-window `clearance.json` (2026-08-31 17:05) mostly agrees within 0.2 s. The exception is P2's
  yellow: 3.4 s there against 4.1 s here. Y + R is 5.5 s against 5.9 s.

**Lead/lag, by controller plan number:**
- Plans 10, 11, 20 (A, B, C): NB left P1 leads P2; driveway P4 leads Collier left P3; SB left P5 leads P6.
- Plan 31 (G, PM peak): P2 leads and the NB left lags (13 of 18 pairs); P4 leads P3 and P5 leads P6.
- Plans 34, 37, 17 (D, E, F; evening/night): not yet measured. 12 night windows are being pulled
  (`debug/pull_tna_7111_night.sh`).
- Engine change: a plan may now carry its own ring order (`atsc/sim/nema.py` `Plan.rings`, applied at the cycle
  start). Without it, behaviour is unchanged. Engine tests: 22 passed. 137 regression (validate.py run on its 20 validation days): sim_splitstats.csv byte-identical to attempt 8 (2026-11-30).

**Plans:** chosen by the controller's own plan number (Split Monitor band label) — 10 = A, 11 = B, 20 = C, 34 = D,
37 = E, 17 = F, 31 = G.
- Bands whose split read failed take the verified plan with the same number. "O" (plan 10) = A: on the 2026-09-09
  chart the programmed P6 line is at 65 s, and the reader had taken the force-off dots at 80 s. "K", "M", "N"
  (plan 34) = D. "L" (plan 37) = E.
- Plans H and I occur only on Labor Day (excluded).
- Canonical weekday schedule: F 00:01, A 06:16, B 08:15, C 10:16, G 14:46, D 19:31, E 21:47.

**Still pending:**
- **Pedestrians.** GDOT's approach table lists no ped phase, but there are push buttons and crosswalks on all legs.
  To read from T&A with pedestrian intervals.
- Offsets to the neighbours.
- Phase 7 is an empty placeholder (the engine needs two phases per barrier group).

### 5c. Detectors (`detectors.json` → `network/detectors.add.xml`)

- **Control inputs.** GDOT's 7 stop-bar presence zones:
  - P1 ch1, P3 ch9/ch10, P4 ch11/ch12, P5 ch19, P8 ch31.
  - Plus the Peachtree through stop-line count zones as presence zones: P2 ch69-71, P6 ch101/102.
  - **DEVIATION, as at 137:** the field has no presence on the coordinated P2/P6. GDOT's plan does not use them
    (they never gap out). The other controllers read them.
- **Zone length 12 m** (40 ft) — **ASSUMPTION**: not published.
- **Not modelled as inputs:**
  - count-only zones (they feed the counts);
  - exit zones (used in Step 3);
  - advance radars (counts broken).

### 5d. Demand — rule for the Peachtree right turns (written 2026-11-30, before computing)

GDOT's NB_T and SB_T are the outer-lane-inclusive through counts, so the rights are inside them. Rule:
1. **NB right share by hour of day h** = Σ (east exit EXIT_EB_T − SB_L − Collier through) ÷ Σ NB_T.
   - Collier through = EB_TR × 0.135, the midpoint of the Step 3 range 0.11–0.16.
2. **SB right share by hour** = Σ (west exit EXIT_WB_T − NB_L − driveway through) ÷ Σ SB_T.
   - Driveway through = WB_TR × 0.31 (Step 3).
3. Sums run over the usable train days' complete 5-min bins of that hour. If an hour's NB_T or SB_T is below 50
   vehicles per day, or its share comes out below 0, that hour takes the all-day pooled share. Every replaced hour
   is listed.
4. **Applying it.** Each 5-min bin's NB_T is split into NB_R = share × NB_T and the rest as through. The same is
   done for SB, and for EB_TR (0.135) and WB_TR (0.31).
   - Integers are kept by cumulative rounding over the day: the day's running total of rights is rounded, so the
     totals keep the share exactly. Nothing is added or removed.
5. **Output:** `intersections/7111/counts/tmc_7111_5min_split.csv`, columns EB_L EB_T EB_R WB_L WB_T WB_R NB_L NB_T
   NB_R SB_L SB_T SB_R. Every column is a GDOT count or a disclosed split of one.
6. **Uncertainty:** bootstrap over days for the shares. Sensitivity runs at the Step 3 range ends, if validation is
   close.

### 5d. Demand — result (2026-11-30)

`make_counts.py` → `intersections/7111/counts/tmc_7111_5min_split.csv` and `right_shares.json`. Train days: 26.

**Pooled right shares of the outer-lane through counts** (95 % CI, bootstrap over days):
- NB: 0.052 (0.050–0.054).
- SB: 0.087 (0.079–0.095).

**By hour:**
- NB: 0.19 at 06 h, 0.16 at 12 h (lunch, Chick-fil-A), ~0.00–0.03 in 15–19 h.
- SB: 0.10–0.16 from night to midday, 0.025–0.03 in 16–18 h.
- The low PM shares may partly be exit-zone undercounting in heavy traffic, which is not separable. Reported as
  measured.

**Replaced hours** (by the rule):
- Negative shares: NB 00–03, NB 16, NB 22–23, SB 05.
- Too few vehicles: NB 04.
- These take the pooled share. Side effect: NB 16 h gets 0.052 between 0.007 (15 h) and 0.003 (17 h). This follows
  the rule as written, and it is noted here.

**Movements and sim settings:**
- `movements.json`: 12 movements, routes entering at the corridor ends, Collier and the driveway.
- `sim.json`: initial, nothing fitted.

**Smoke run** (2026-09-16 07–10 h, GDOT plans, neighbours still unsignalised):
- 7,726 vehicles, 0 teleports, nothing left unfinished, plan change A → B at 08:15.
- 7 emergency-braking warnings, mostly driveway right turns merging onto Peachtree NB at 10 mph.
- Mean delay 28 s (not a result: neighbours, offsets and fits are missing).

### 5b. Evening/night lead-lag (2026-11-30, 12 extra train-day windows: 20:30, 23:00, 04:00 on 4 days)

**Lead/lag by plan:**
- Plan 34 (D, 19:31–21:47): **P2 leads, NB left lags** (5 of 7 pairs); P4 leads P3; P5 leads P6.
- Plan 37 (E, 21:47–24:00): P1 leads (2 of 2 pairs, a small sample); P4 leads P3; P5 leads P6.
- Plan 17 (F, 00:01–06:16): no pairs. At 04:00 the left phases are skipped, so the order cannot be seen. The
  default order is used (P1 leads), listed in `signal.json` notes.

**Clearances and min greens**, now over 117 windows: changed by ≤ 0.2 s (P6 yellow 3.8 s, P5 red 2.1 s, P6 red 1.8 s).
`signal.json` was rebuilt.

### 5b. Pedestrians (2026-11-30)

Read with `tools/atspm_timing.py` (the 137 tool), 15-min windows with pedestrian intervals: 3 train days (09-10,
09-24, 10-07), hours 06–21, 48 windows → `intervals_7111.csv`, `greens_7111.csv`, `tod_7111.csv`.

- **The controller shows four pedestrian overlaps**, although GDOT's approach table lists no pedestrian phase.
- **OL2 / OL6:** crossings of Collier and of the driveway, timed with Peachtree P2 / P6.
  - They rest in walk → **ped recall**.
  - Flashing don't walk 18.9 s / 12.0 s.
  - Their minimum walk cannot be seen while resting, so the walk measured on OL4 (6.7 s) is used — **ASSUMPTION**,
    as at 137.
- **OL4 / OL8:** crossings of Peachtree, timed with P4 / P8.
  - Served on a push: walk 6.7 s + flashing don't walk 24.8 s / 18.1 s.
  - Services per hour: OL4 3–27/h from 07 to 21 h (peak 27/h at 12 h); OL8 rare (0–8/h).
  - Hours 22–05 are not measured → 0 (as at 137).
- **Resulting minimum greens with a pedestrian:** P2 25.6 s, P6 18.7 s, P4 31.5 s (max green 32.2 s), P8 24.8 s.
- **Cross-check, kept but not used:** the 15-min windows (0.86 s/px) give min greens ~0.4 s longer and yellows ~0.4 s
  shorter than the 5-min windows (0.3 s/px). The finer 5-min reads stay in `signal.json`.

### 5e. Neighbour signals (2026-11-30)

**`make_neighbours.py`** writes `neighbour7110/`, `neighbour7112/` and `neighbours.json`.
- Each neighbour is a Peachtree-only signal, **pretimed** at the time the field gives its side phases.
  - Side-phase time per cycle = median over train days of GDOT's average split × (1 − skip share), from the Split
    Monitor, per controller plan number.
  - P2 and P6 take the rest of GDOT's cycle.
  - A side phase with less than yellow + red + 1 s per cycle gives its time to Peachtree. Examples: 7110 P3 and P5 in
    plan 10.
  - **DEVIATION** (disclosed): the neighbours' cycle-to-cycle variation is replaced by its average. Their side
    streets carry no traffic.
- **Plans are keyed by controller plan number.** At 7110 several numbers share one letter: same programmed splits,
  different offsets. The numbers and cycles match 7111's: 10/11/20 = 140 s, 31 = 160 s, 34 = 130 s, 37 and 17 = 120 s.
- **Phase maps:** `intersections/7110/timing/phase_map.json` and `intersections/7112/timing/phase_map.json` (P2 =
  Peachtree SB, P6 = Peachtree NB, from GDOT's approach tables).
- **Engine check:** a pretimed plan runs as intended; phases without a split are skipped.

**`offsets.py`** — offsets from the same-window T&A charts (train days), as at 137/138.
- Reference: the end of the Peachtree green that feeds 7111 (7110 P2 southbound, 7112 P6 northbound) against the same
  direction at 7111. 7111's plans sit at absolute offset 0.
- The other direction is a check. Preliminary (pull 178/208):
  - **7112:** P2 and P6 give the same offset within 0.5 s.
  - **7110:** P2 and P6 differ by 3–12 s, because the pretimed P1/P5 differ from the field cycle by cycle.
  - Spread within plan: 0.2–9 s.
- Windows where 7110's plan number differs from 7111's are skipped (2026-09-23 afternoon).

**Smoke run with the neighbours** (2026-09-16 07–10 h): 7,726 vehicles, 0 teleports, mean delay 31.9 s.
- NB through delay went from 13.8 to 21.7 s. A vehicle's delay counts its whole trip, so the stop at 7112 or 7110 is
  included.
- **Open for TEST_PLAN** (before testing): score delay over the whole trip (as at 137, where 138's stop was
  included) or at 7111 only. Corridor delay is reported anyway.

**Offsets, final** (`neighbour<id>/offsets.json`). Pulls: 208 daytime windows plus 24 evening/night windows
(`debug/pull_tna_neighbours_{train,night}.sh`). Empty image files (8 windows) were downloaded again until every image
loaded.

| 7111 plan (no.) | 7110 offset (P2) | check P6 | 7112 offset (P6) | check P2 |
|---|---|---|---|---|
| A (10) | 104.6 s | 112.7 | 23.2 s | 22.9 |
| B (11) | 112.3 s | 116.2 | 40.2 s | 39.6 |
| C (20) | 102.3 s | 104.4 | 107.6 s | 107.3 |
| G (31) | 102.2 s | 114.1 | 4.6 s | 2.7 |
| D (34) | 84.4 s (8 pairs) | 90.8 | 84.0 s (8 pairs) | 75.3 |
| E (37) | 63.2 s (6 pairs) | 63.5 | 70.3 s (6 pairs) | 70.2 |

- **Plan F (17, 00:01–06:16):** no measurement. At 04:00 the Peachtree greens rest without ending inside the window,
  so offset 0 is used — **ASSUMPTION**. At night it hardly matters.
- **Windows skipped:** three windows on 09-23 (15:00, 17:00, 18:30), where 7110 ran plan 20 while 7111 ran plan 31.
- **7110's check direction differs by 2–12 s**, because its pretimed P1/P5 are averages.

## Step 6 — stop-bar zone length measured (attempt 3, 2026-12-04)

- **Why:** attempts 1–2 needed a 12 s gap time on four phases. A night chart showed a waiting Collier left-turner
  keeping the zone "on" 8–10 s after green; a 12 m zone in the model clears in about 5–6 s.
- **Field data:** 48 new train-day T&A charts with stop-bar presence (8 days × 07:00, 10:00, 13:30, 17:00, 20:30,
  23:00; `debug/pull_occ_7111.py`, cache `tools/cache/tna_events/7111_*`).
- **Reader:** `calibrate_zones.py read()`. It is the 137 event reader plus one fix: a grey "off" mark that spans the
  whole row is a colour edge, not a vehicle. Grid lines that split one green are merged.
- **Rule:** the 137 rule (median single-vehicle occupancy inside its own green; closest model median on a grid).
  The grid was 8–48 m; the driveway zones are capped at their 47 m lane.
- **Result:** ch1 36 m, ch9 36 m, ch10 30 m, ch19 30 m, ch31 30 m, ch11/ch12 8 m (grid edge; driveway speed of
  10 mph assumed). Written to `detectors.json` (`zone_m`, `zone_m_source`). The P2/P6 zones keep 12 m.
- **Side finding:**
  - The NB left presence zone ch1 shows about a third of the vehicles that its count zone ch65 shows.
  - TMC NB_L follows ch65, so the model's demand is right. Not changed.
- **Effect:** see VALIDATION.md, attempt 3 (not accepted; the gap-time fit is unchanged).

## Step 7 — termination labels, floating force-off, zone reach (attempts 4–5, 2026-12-04)

- **Labels (attempt 4):** per-cycle Split Monitor dots were compared with T&A charts of the same cycles (train day
  2026-08-31).
  - A side-street phase (P8) that rested until ring 1 was forced off is logged as force-off by GDOT.
  - A lagging Peachtree left (P1) that rested until the coordinated barrier is logged as gap-out.
  - Engine option `force_at_force_off_noncoord` (labels only).
- **Floating force-off per plan (attempt 4):** `force_off_mode.py`, 137's p85-vs-split rule applied per (phase,
  plan). Result in `force_off.json`.
- **Zone reach past the stop line (attempt 5):** `calibrate_into.py`. L and J are fitted jointly to two field times:
  single-vehicle occupancy and the clear time of the car waiting at green start.
  - `atsc/sim/detectors.py` now places `into_junction` on turn-only lanes too, along the lane's own movement.
  - Reach is capped where SUMO splits the turn path: P1 4.9 m, P5 7.9 m, driveway left 7.7 m.
- **Validation:** attempt 4 passed V1 (28/35); attempt 5 passed V1 (30/35). V2 fails on P3 (Collier left) at night:
  +33/+35 (see VALIDATION.md).
