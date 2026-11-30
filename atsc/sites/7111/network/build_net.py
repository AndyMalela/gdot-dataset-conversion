"""Build the 7111 corridor network (MODEL_LOG.md Steps 1-4), written as plain SUMO XML from OpenStreetMap geometry.

    uv run python atsc/sites/7111/network/build_net.py      -> 7111.net.xml, junction.json, BUILD.md

Why plain XML instead of the OSM import: the lanes come from the user's imagery check (Steps 1b-1d) and from
GDOT's detector configuration, not from OSM's lane tags (which split the two-way left-turn lane into alternating
pieces). Only the road centre lines (node positions) are taken from OSM (intersections/7111/network/osm.xml).

Scope (Step 4, agreed 2026-11-30): 7111 fully; 7110 (north) and 7112 (south) as Peachtree-only signals (through
traffic only, no side streets, no turns).

Lanes (index 0 = rightmost):
  Peachtree NB, south of 7112 -> 7112 ........... 2 through
  Peachtree NB, 7112 -> 7111 ..................... 0 through+right, 1 through, 2 left (two-way left-turn lane
                                                   used as 7111's NB left lane over the whole block, Step 1d)
  Peachtree NB, 7111 -> 7110 -> north end ........ 2
  Peachtree SB, north end -> 7110 ................ 3 through
  Peachtree SB, 7110 -> 7111 ..................... 0 through+right, 1-2 through, 3 left (whole block, Step 1d)
  Peachtree SB, 7111 -> 7112 -> south end ........ 3
  Collier EB (inbound) ........................... 1 lane, widening to 0 through+right, 1-2 left for the last
                                                   92 m (user: 86 m full width + 12 m taper; modelled from mid-taper)
  Collier WB (outbound) .......................... 1
  Driveway WB (Chick-fil-A, inbound) ............. 0 through+right, 1 left (user check), 60 m (OSM service road)
  Driveway EB (outbound) ......................... 1 (one exit count zone, ch123)
Speeds: Peachtree 35 mph (GDOT configuration). Collier 30 mph and driveway 10 mph are ASSUMPTIONS (no posted sign
seen, GDOT field blank; 30 mph = Georgia's urban default, an outside constant, flagged). No U-turns.
"""
import json
import math
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OSM = REPO / "intersections/7111/network/osm.xml"
OUT = HERE / "7111.net.xml"
LAT0, LON0 = 33.80671, -84.39388

PEACHTREE = ["1135617326", "1315004766", "1216255471", "1314792747", "1314782085", "1314782087", "1314782086",
             "1314799617", "1314799619", "1314799618", "211766415", "1321781470", "1323808287", "1314844842",
             "1314844843"]                        # south -> north
COLLIER = ["1442126778", "9244449"]               # 7111 -> west
DRIVEWAY = ["562438333", "1236563979"]            # east -> 7111 (reversed below)
SIG = {"7112": (23, -207), "7111": (0, 0), "7110": (31, 187)}   # ATSPM locations (m)
P35, C30, D10 = 15.65, 13.41, 4.47
COLLIER_WIDE_M = 92.0


def osm_geom():
    r = ET.parse(OSM).getroot()
    nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in r.iter("node")}
    xy = lambda n: ((nodes[n][1] - LON0) * 111320 * math.cos(math.radians(LAT0)), (nodes[n][0] - LAT0) * 110540)  # noqa: E731
    ways = {w.get("id"): [xy(x.get("ref")) for x in w.iter("nd")] for w in r.iter("way")}
    return ways


def chain(ways, ids):
    pts = []
    if len(ids) > 1:                              # orient the first way towards the second
        a, b = ways[ids[0]], ways[ids[1]]
        if min(math.dist(a[0], b[0]), math.dist(a[0], b[-1])) < min(math.dist(a[-1], b[0]), math.dist(a[-1], b[-1])):
            pts = a[::-1]
            ids = ids[1:]
    for i in ids:
        w = ways[i]
        if pts and math.dist(pts[-1], w[-1]) < math.dist(pts[-1], w[0]):
            w = w[::-1]
        pts += w if not pts else w[1:]
    return pts


def nearest(pts, p):
    return min(range(len(pts)), key=lambda i: math.dist(pts[i], p))


def cut_at(pts, dist_from_end):
    """point at `dist_from_end` metres before pts[-1] along the polyline, and the split index"""
    d = 0.0
    for i in range(len(pts) - 1, 0, -1):
        seg = math.dist(pts[i], pts[i - 1])
        if d + seg >= dist_from_end:
            f = (dist_from_end - d) / seg
            q = (pts[i][0] + (pts[i - 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i - 1][1] - pts[i][1]) * f)
            return q, i
        d += seg
    raise ValueError


def shape(pts):
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def edges_and_connections(pt, i12, i11, i10, col, col_in, q, k, drv):
    seg = lambda a, b: pt[a:b + 1]  # noqa: E731
    E = [  # id, from, to, lanes, speed, shape
        ("PS_in", "S_end", "J7112", 2, P35, seg(0, i12)),
        ("PS_out", "J7112", "S_end", 3, P35, seg(0, i12)[::-1]),
        ("P12_nb", "J7112", "J7111", 3, P35, seg(i12, i11)),
        ("P11_sb", "J7111", "J7112", 3, P35, seg(i12, i11)[::-1]),
        ("P11_nb", "J7111", "J7110", 2, P35, seg(i11, i10)),
        ("P10_sb", "J7110", "J7111", 4, P35, seg(i11, i10)[::-1]),
        ("PN_out", "J7110", "N_end", 2, P35, seg(i10, len(pt) - 1)),
        ("PN_in", "N_end", "J7110", 3, P35, seg(i10, len(pt) - 1)[::-1]),
        ("C_up", "W_end", "C_wide", 1, C30, col_in[:k] + [q]),
        ("C_in", "C_wide", "J7111", 3, C30, [q] + col_in[k:]),
        ("C_out", "J7111", "W_end", 1, C30, col),
        ("D_in", "E_end", "J7111", 2, D10, drv[::-1]),
        ("D_out", "J7111", "E_end", 1, D10, drv),
    ]
    C = [  # (from, fromLane, to, toLane)
        # Peachtree stubs: through only
        ("PS_in", 0, "P12_nb", 0), ("PS_in", 1, "P12_nb", 1), ("PS_in", 1, "P12_nb", 2),
        ("P11_sb", 0, "PS_out", 0), ("P11_sb", 1, "PS_out", 1), ("P11_sb", 2, "PS_out", 2),
        ("P11_nb", 0, "PN_out", 0), ("P11_nb", 1, "PN_out", 1),
        ("PN_in", 0, "P10_sb", 0), ("PN_in", 1, "P10_sb", 1), ("PN_in", 2, "P10_sb", 2), ("PN_in", 2, "P10_sb", 3),
        ("C_up", 0, "C_in", 0), ("C_up", 0, "C_in", 1), ("C_up", 0, "C_in", 2),
        # 7111: NB (outer lane through + right, left lane)
        ("P12_nb", 0, "P11_nb", 0), ("P12_nb", 1, "P11_nb", 1), ("P12_nb", 0, "D_out", 0), ("P12_nb", 2, "C_out", 0),
        # 7111: SB
        ("P10_sb", 0, "P11_sb", 0), ("P10_sb", 1, "P11_sb", 1), ("P10_sb", 2, "P11_sb", 2),
        ("P10_sb", 0, "C_out", 0), ("P10_sb", 3, "D_out", 0),
        # 7111: Collier EB (through-right lane; double left onto Peachtree NB)
        ("C_in", 0, "D_out", 0), ("C_in", 0, "P11_sb", 0), ("C_in", 1, "P11_nb", 0), ("C_in", 2, "P11_nb", 1),
        # 7111: driveway WB (through-right lane; left lane onto Peachtree SB)
        ("D_in", 0, "C_out", 0), ("D_in", 0, "P11_nb", 0), ("D_in", 1, "P11_sb", 2),
    ]
    return E, C


def write_and_convert(t, nodes, E, C):
    nod = ET.Element("nodes")
    for n, (x, y) in nodes.items():
        a = {"id": n, "x": f"{x:.2f}", "y": f"{y:.2f}", "type": "traffic_light" if n.startswith("J") else "priority"}
        if n.startswith("J"):
            a["tl"] = n[1:]
        ET.SubElement(nod, "node", a)
    edg = ET.Element("edges")
    for eid, f, to, n, sp, shp in E:
        ET.SubElement(edg, "edge", {"id": eid, "from": f, "to": to, "numLanes": str(n), "speed": f"{sp}",
                                    "shape": shape(shp), "allow": "passenger"})
    con = ET.Element("connections")
    for f, fl, to, tl in C:
        ET.SubElement(con, "connection", {"from": f, "to": to, "fromLane": str(fl), "toLane": str(tl)})
    for tree, name in ((nod, "n.nod.xml"), (edg, "e.edg.xml"), (con, "c.con.xml")):
        ET.ElementTree(tree).write(t / name)
    r = subprocess.run(["netconvert", "-n", str(t / "n.nod.xml"), "-e", str(t / "e.edg.xml"), "-x", str(t / "c.con.xml"),
                        "--no-turnarounds", "true", "--tls.guess", "false", "--junctions.join", "false",
                        "-o", str(OUT)], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)
    return r.stderr


def main():
    import sumolib
    ways = osm_geom()
    pt = chain(ways, PEACHTREE)
    i12, i11, i10 = (nearest(pt, SIG[s]) for s in ("7112", "7111", "7110"))
    nodes = {"S_end": pt[0], "J7112": pt[i12], "J7111": pt[i11], "J7110": pt[i10], "N_end": pt[-1]}
    col = chain(ways, COLLIER)                    # starts at 7111
    col[0] = nodes["J7111"]
    col_in = col[::-1]                            # west end -> 7111
    drv = chain(ways, DRIVEWAY)
    if math.dist(drv[0], nodes["J7111"]) > math.dist(drv[-1], nodes["J7111"]):
        drv = drv[::-1]
    drv[0] = nodes["J7111"]
    nodes["W_end"], nodes["E_end"] = col[-1], drv[-1]
    target = COLLIER_WIDE_M                       # distance from the stop line (lane end) to the widening
    cut = target
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for _ in range(8):                        # netconvert trims edges at the junction: correct the cut point
            q, k = cut_at(col_in, cut)
            nodes["C_wide"] = q
            log = write_and_convert(t, nodes, *edges_and_connections(pt, i12, i11, i10, col, col_in, q, k, drv))
            got = sumolib.net.readNet(str(OUT)).getEdge("C_in").getLength()
            if abs(got - target) < 0.5:
                break
            cut += target - got
        else:
            sys.exit(f"Collier widening at {got:.1f} m, target {target}")
    (HERE / "netconvert.log").write_text(log)
    net = sumolib.net.readNet(str(OUT))

    def heading(e):
        s = e.getShape()
        return math.degrees(math.atan2(s[-1][0] - s[-2][0], s[-1][1] - s[-2][1])) % 360
    appr = []
    for eid, lab in (("P12_nb", "NB"), ("P10_sb", "SB"), ("C_in", "EB"), ("D_in", "WB")):
        e = net.getEdge(eid)
        appr.append({"edge": eid, "label": lab, "heading_deg": round(heading(e)), "lanes": e.getLaneNumber(),
                     "length_m": round(e.getLength(), 1)})
    j = {"signal_id": "7111", "name": "SR 9 Peachtree Rd @ Collier Rd", "node": "J7111", "tls": ["7111"],
         "net_file": OUT.name, "approaches": appr,
         "neighbour_tls": {"7110": {"node": "J7110", "nb_in": "P11_nb", "sb_in": "PN_in"},
                           "7112": {"node": "J7112", "nb_in": "PS_in", "sb_in": "P11_sb"}},
         "lengths_m": {e.getID(): round(e.getLength(), 1) for e in net.getEdges()},
         "collier_widening_from_stop_line_m": round(got, 1),
         "source": "atsc/sites/7111/network/build_net.py (plain XML; OSM centre lines; lanes from MODEL_LOG Steps 1b-1d)"}
    (HERE / "junction.json").write_text(json.dumps(j, indent=1))
    print(json.dumps({k: j[k] for k in ("approaches", "lengths_m", "collier_widening_from_stop_line_m")}))
    print(log.count("Warning"), "netconvert warnings")


if __name__ == "__main__":
    main()
