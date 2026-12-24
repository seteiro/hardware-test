"""Extract native millimetre geometry with KiCad's pcbnew Python bindings."""
import argparse
import json
import math
from pathlib import Path


def polygons(poly, mm):
    """Each island consists of an outer ring and zero or more holes."""
    def ring(chain):
        return [mm(chain.CPoint(i)) for i in range(chain.PointCount())]

    if not poly:
        return []
    return [[ring(poly.COutline(i)), [ring(poly.CHole(i, j))
                                      for j in range(poly.HoleCount(i))]]
            for i in range(poly.OutlineCount()) if poly.COutline(i).PointCount() >= 3]


def arc_points(track, mm):
    """Choose the sweep through the midpoint, including arcs over 180 degrees."""
    x, y = mm(track.GetCenter())
    start, mid, end = [mm(pt) for pt in (track.GetStart(), track.GetMid(), track.GetEnd())]
    a, m, b = [math.atan2(v-y, u-x) for u, v in (start, mid, end)]
    sweep = (b-a) % math.tau
    if (m-a) % math.tau > sweep:
        sweep -= math.tau
    radius = math.dist(start, (x, y))
    n = max(2, math.ceil(abs(sweep) * 24))
    angles = [a + sweep * i / n for i in range(1, n)]
    return [start] + [[x + radius * math.cos(t), y + radius * math.sin(t)]
                      for t in angles] + [end]


def extract(path, drc=None):
    import pcbnew as p

    board = p.LoadBoard(str(path.resolve()))
    mm = p.ToMM
    boundary = p.SHAPE_POLY_SET()
    try:
        closed = board.GetBoardPolygonOutlines(boundary, False)
    except TypeError:  # Earlier bindings have no inference flag.
        closed = board.GetBoardPolygonOutlines(boundary)
    outline = polygons(boundary, mm)
    if not closed or not outline:
        raise ValueError("A closed Edge.Cuts outline is required")
    xs, ys = zip(*(point for outer, _ in outline for point in outer))
    stack = list(board.GetEnabledLayers().CuStack())
    result = dict(bbox=[min(xs), min(ys), max(xs), max(ys)], outline=outline,
                  layers=len(stack), modules=[], tracks=[], vias=[], fill=[])
    if drc:
        report = json.loads(drc.read_text(encoding="utf-8"))
        result.update(violations=len(report["violations"]), opens=len(report["unconnected_items"]))

    for part in board.GetFootprints():
        part.BuildCourtyardCaches()
        court = []
        for side in (p.F_CrtYd, p.B_CrtYd):
            court.extend(polygons(part.GetCourtyard(side), mm))
        pads = []
        for pad in part.Pads():
            copper = list(pad.GetLayerSet().CuStack())
            if not copper:
                continue
            # Effective polygons preserve pad rotation, offsets and custom contours.
            try:
                shape = pad.GetEffectivePolygon(copper[0])
            except TypeError:
                shape = pad.GetEffectivePolygon()
            pads.append(dict(shape=polygons(shape, mm), at=mm(pad.GetPosition()),
                             drill=mm(pad.GetDrillSize()), angle=pad.GetOrientationDegrees()))
        result["modules"].append(dict(court=court, pads=pads))

    for track in board.GetTracks():
        if isinstance(track, p.PCB_VIA):
            try:
                width = track.GetWidth(track.TopLayer())
            except TypeError:
                width = track.GetWidth()
            result["vias"].append([mm(track.GetPosition()), mm(width), mm(track.GetDrillValue())])
        else:
            points = (arc_points(track, mm) if isinstance(track, p.PCB_ARC)
                      else [mm(track.GetStart()), mm(track.GetEnd())])
            for start, end in zip(points, points[1:]):
                result["tracks"].append([start, end, mm(track.GetWidth()),
                                         stack.index(track.GetLayer()), track.GetNetname()])
    for zone in board.Zones():
        if zone.GetIsRuleArea():
            continue
        for layer in zone.GetLayerSet().CuStack():
            if layer in stack:
                fill = polygons(zone.GetFilledPolysList(layer), mm)
                if fill:
                    result["fill"].append([stack.index(layer), fill])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, required=True, help="KiCad board with filled zones")
    parser.add_argument("--drc", type=Path, help="Optional KiCad JSON DRC report")
    parser.add_argument("--out", type=Path, required=True, help="Geometry JSON destination")
    args = parser.parse_args()
    data = extract(args.pcb, args.drc)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("layers", data["layers"], "bbox", data["bbox"],
          {k: len(data[k]) for k in ("modules", "tracks", "vias", "fill")})


if __name__ == "__main__":
    main()
