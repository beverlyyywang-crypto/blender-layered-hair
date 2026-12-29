"""Read source CURVES metrics without changing or saving the Blender scene."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def distribution(values):
    return np.round(np.percentile(values, [5, 50, 95]), 4).tolist()


def measure(obj, scale, origin, depsgraph):
    data = obj.data
    counts = np.fromiter((c.points_length for c in data.curves), dtype=np.int64)
    row = dict(name=obj.name, source=len(counts), visible=obj.visible_get(),
               hide_render=obj.hide_render, surface=bool(data.surface),
               materials=len(data.materials))
    ev = obj.evaluated_get(depsgraph)
    row['viewport'] = len(ev.data.curves) if ev.type == 'CURVES' else None
    if not len(counts) or counts.min() < 2:
        row["error"] = "No strands or strand with fewer than two points"
        return row
    raw = np.empty(len(data.points)*3, dtype='f')
    data.attributes['position'].data.foreach_get('vector', raw)
    m = np.asarray(obj.matrix_world)
    pts = (raw.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])*scale
    if not np.isfinite(pts).all():
        row["error"] = "Non-finite position"
        return row
    ends = counts.cumsum()-1
    starts = ends+1-counts
    row["tip_drop_mm"] = distribution(origin-pts[ends, 2])
    row["root_drop_mm"] = distribution(origin-pts[starts, 2])
    delta = np.diff(pts, axis=0)
    step = np.linalg.norm(delta, axis=1)
    step[ends[:-1]] = 0
    row["length_mm"] = distribution(np.add.reduceat(step, starts))
    row["zero_segments"] = int(np.count_nonzero(step < 1e-7)-len(ends)+1)
    ok = (step[:-1] > 1e-7) & (step[1:] > 1e-7)
    dots = np.einsum('ij,ij->i', delta[:-1], delta[1:])
    angles = np.degrees(np.arccos(np.clip(dots[ok]/(step[:-1][ok]*step[1:][ok]), -1, 1)))
    if angles.size:
        row["turn_p99_deg"] = round(float(np.percentile(angles, 99)), 3)
        row["turn_max_deg"] = round(float(angles.max()), 3)
        row["sharpest_source_point"] = int(np.flatnonzero(ok)[angles.argmax()]+1)
    attr = data.attributes.get('radius')
    if attr and attr.domain == 'POINT' and attr.data_type == 'FLOAT':
        r = np.empty(len(pts), dtype='f')
        attr.data.foreach_get('value', r)
        if np.isfinite(r).all() and (r >= 0).all():
            row['local_mid_radius_mm'] = distribution(r[starts+counts//2]*scale)
            row['local_tip_radius_mm'] = distribution(r[ends]*scale)
        else:
            row['error'] = 'Invalid radius'
    row["world_axis_scales"] = np.round(np.linalg.norm(m[:3, :3], axis=0), 5).tolist()
    return row


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--origin-mm", type=float, default=0, help="World Z datum in mm")
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene = bpy.context.scene
    scale = scene.unit_settings.scale_length*1000
    dg = bpy.context.evaluated_depsgraph_get()
    rows = [measure(o, scale, args.origin_mm, dg) for o in scene.objects if o.type == "CURVES"]
    if not rows:
        p.error("No native Hair Curves. Inspect guides, meshes or evaluated objects separately.")
    result = dict(blender=bpy.app.version_string, frame=scene.frame_current,
                  mm_per_unit=scale, origin_mm=args.origin_mm, percentiles=[5, 50, 95],
                  groups=rows)
    report = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
    with args.out.open('x', encoding='utf-8') as f:
        f.write(report+"\n")
    print("Source strands:", sum(r["source"] for r in rows), "groups:", len(rows))
    if any('error' in r for r in rows):
        raise ValueError("Inspect errors in report")
