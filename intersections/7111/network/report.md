# SUMO network — signal 7111 (SR 9 @ Collier Road)

Built from OpenStreetMap by `tools/osm_build.py`. ATSPM location 33.80671, -84.39388.

Target junction `69197393` (traffic_light), 1.9 m from the ATSPM location.

![preview](preview.png)

## Approaches

| Approach | Street | Heading | Lanes | OSM lanes tag | OSM turn:lanes | Lane use (right→left) | Road upstream |
|---|---|---|---|---|---|---|---|
| NB | Peachtree Road Northeast | 3° | 3 | 6 | left|none|none | T T L | 171 m |
| EB | Collier Road Northwest | 120° | 3 | 4 | left|left|through;right | TR L L | 355 m |
| SB | Peachtree Road Northeast | 186° | 4 | 6 | left|none|none|none | T T T L | 152 m |
| WB |  | 275° | 1 | **missing** |  | LTR | 8 m |

## Flags

- OSM has no traffic_signals tag at this intersection; junction 69197393 was made signalised by the script
- WB approach (562438333#0): OSM way 562438333 has no lanes tag; 1 lane(s) is a netconvert default
- WB approach has only 8 m of road before the network edge or the next signal (little queue space)
- GDOT counts an approach missing from OSM roads; service road(s) 562438333, 562438343 touching the junction (driveways in OSM) were included as legs
- netconvert printed 11 warning(s) (see netconvert.log)

## ATSPM movement → SUMO edges

| ATSPM column | From edge | To edge | Note |
|---|---|---|---|
| EB_L | -1442126778#3 | 1314782086#0 |  |
| EB_TR | -1442126778#3 | -562438333#1 | shared-lane detector |
| EB_TR | -1442126778#3 | -1314782087#4 | shared-lane detector |
| WB_L | 562438333#0 | -1314782087#4 |  |
| WB_TR | 562438333#0 | 1442126778#0 | shared-lane detector |
| WB_TR | 562438333#0 | 1314782086#0 | shared-lane detector |
| NB_L | 1314782087#3 | 1442126778#0 |  |
| NB_T | 1314782087#3 | 1314782086#0 |  |
| SB_L | -1314782086#2 | -562438333#1 |  |
| SB_T | -1314782086#2 | -1314782087#4 |  |

Not mapped (not vehicle turning movements): EXIT_EB_T EXIT_NB_T EXIT_SB_T EXIT_WB_T

## Smoke test

One flow per turning movement (120 veh/h each, 10 min) under netconvert's guessed signal program, run to 20 min.

- flows: 10, vehicles loaded 200, inserted 200, still running at 20 min 0
- teleports 0, collisions 0, SUMO warnings 0
- **PASS**

## What this network does not have

- The real signal timing (netconvert guesses a program; real plans: `tools/atspm_plans.py`).
- Lane counts or turn bays that OSM doesn't tag; see Flags. Verify against aerial imagery before trusting capacity results.
- Calibrated demand (the smoke test only checks every movement can be driven).
