# Second site: Peachtree Rd @ Collier Rd (GDOT signal 7111) — site, model and validation

*Draft written 2026-12-07 from `atsc/sites/7111/MODEL_LOG.md` and `VALIDATION.md`. The choice of the final model
version (attempt 5 or 7) is still open; both are described.*

## Site and data

The second site is SR 9 Peachtree Rd at Collier Rd in Atlanta (GDOT signal 7111). Collier Rd meets Peachtree from
the west; the east approach is a signalized driveway with its own phase. The neighbouring signals 7110 (Brighton Rd,
about 190 m north) and 7112 (Palisades Rd, about 210 m south) run in the same coordinated group.

The site was chosen from a screen of GDOT's signals by sensor quality. Every movement except the Peachtree right
turns has its own count-only radar zone in each lane. This avoids the problem found at site 137, where some counts
came from presence zones and undercounted queues. The approach counts balance within −1 % to +12 %, the gap being
the uncounted right turns.

All inputs and evidence come from GDOT's ATSPM: 5-minute turning-movement counts, Split Monitor statistics,
Timing & Actuation charts and the detector configuration. The study period is the weekdays from 2026-08-31 to
2026-11-20. Before any analysis the days were split in time order:

- training: 29 weekdays (Aug 31 – Oct 9), used for demand and all model fitting;
- validation: 19 weekdays (Oct 13 – Nov 6), used to check the model;
- test: 9 weekdays (Nov 9 – 20), locked until the final run.

US federal holidays are left out of every set.

## Simulation model

The model runs in SUMO 1.27.1. The road centre lines come from OpenStreetMap; the lanes come from aerial imagery and
GDOT's detector configuration. Demand is 7111's own counts. The Peachtree right turns are not counted, so their
share was inferred from the exit zones (northbound 5.2 %, southbound 8.7 % of the outer-lane count). The neighbours
are modelled as Peachtree-only signals that run GDOT's real timing, so that 7111 receives the platoons its
coordination is built for.

The controller is a NEMA dual-ring engine that runs GDOT's seven weekday timing plans by time of day. It reads only
the detectors GDOT has in the field. Its settings were fitted on training days only:

- which phases run to their maximum in each plan;
- the length and reach of each stop-bar zone, from the Timing & Actuation charts;
- floating or fixed force-off per phase and plan, from the Split Monitor;
- an effective gap time per phase (8–12 s).

Deviations from the real intersection are listed and disclosed. The main ones are:

- the neighbours' side streets are left out;
- the two-way left-turn lane is modelled as a left-turn lane;
- the Collier (30 mph) and driveway (10 mph) speeds are assumed;
- the effective gap time is a fitted value, not GDOT's setting.

## Validation

The pass criteria were written before the first validation run and copied from site 137 so that both sites are
judged alike. They compare GDOT's Split Monitor with the model on the validation days for phases 1, 3, 4, 5 and 8 in
plans A–G (35 pairs):

- **V1:** average green length within 3 s in at least 80 % of pairs, none off by more than 6 s;
- **V2:** share of gap-outs within 15 points in at least 80 % of pairs, none off by more than 30;
- **V5:** no teleports, and evening-peak delay of Peachtree through traffic above 100 s on at most 2 days.

Eight model versions were registered before their runs. None met all criteria.

| Version | V1 (green length) | V2 (gap-outs) | V5 |
|---|---|---|---|
| Attempt 5 | pass: 30/35, worst 5.9 s | fail: 27/35, worst 35 points | pass |
| Attempt 7 | fail: 32/35, worst 7.9 s | fail: 28/35, worst 41 points | pass |

Attempt 7 adds two behaviours found in the field data: the northbound left is protected-only in the morning, and
the Collier left green is capped at night.

**Main remaining mismatch.** The model matches how long most greens last, but not always why they end. The
largest misses are the Collier left's gap-out shares. In the field, the controller keeps a phase's call on for up to
about 30 s with no vehicle visible on any of its detectors. The measured gap time at the end of gap-out greens is
about 3 s. With 3 s, the model's greens end far too early (attempt 8: V1 8/35). The fitted 12 s gap time stands in
for a controller behaviour that ATSPM does not show.

## Limitations known so far

- 7111's radar counts are 11–16 % below 7110's loops on the link between them; the cause is not known.
- The same validation days were used to judge all eight versions, so they partly served as tuning data.
- 7111 carries about 1.8 times the vehicles per hour of 137, and its side phases reach their maximum more often
  (38–76 % of cycles against 15–52 %). Its peak flow ratio is the same as 137's (0.47), so it is busier in volume
  but not closer to capacity.
- Delay and queues have not yet been checked against the field.
