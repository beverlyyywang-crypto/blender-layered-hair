"""Blender background script. Grow editable Hair Curves from POLY guides in mm."""
import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def resample(p, samples):
    distance = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1).cumsum()]
    if np.any(np.diff(distance) < 1e-6):
        raise ValueError("Remove duplicate consecutive guide points")
    return np.stack([np.interp(samples * distance[-1], distance, a) for a in p.T], axis=-1)


def smooth_path(p):
    # Open uniform cubic B-spline. Extrapolate to interpolate both endpoints.
    knots = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]])
    u = np.linspace(0, len(p)-1, len(p)*20)
    i = np.minimum(u.astype(int), len(p)-2)
    f = (u-i)[:, None]
    a, b, c, d = (knots[i+j] for j in range(4))
    return (a*(1-f)**3 + b*(4-6*f*f+3*f**3)
            + c*(1+3*f+3*f*f-3*f**3) + d*f**3)/6


def frames(points):
    # Parallel transport the cross-section axes, including on nearly vertical guides.
    tangent = np.gradient(points, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True).clip(1e-12)
    v = np.eye(3)[np.argmin(abs(tangent[0]))]
    axes = []
    for t in tangent:
        v = v-t*np.dot(t, v)
        norm = np.linalg.norm(v)
        if norm < 1e-6:
            raise ValueError("Folded guide: check tangents")
        v = v/norm
        axes.append(v)
    return np.array(axes), np.cross(tangent, axes)


def strands(p, n, rng, radius, cut, spread):
    curve = smooth_path(p)
    total = np.linalg.norm(np.diff(curve, axis=0), axis=1).sum()
    count = int(np.clip(np.ceil(total/3.5)+1, 36, 260))
    t = np.linspace(0, 1, count)[None, :]
    # Independent of point count. Child hairs end BEFORE the guide ends.
    group = np.arange(n)//9
    def rnd():
        return rng.normal(size=(n, 1))
    def tuft():
        return rng.normal(size=(group[-1]+1, 1))[group]
    fraction = 1-cut*np.clip(.5+.23*tuft()+.23*rnd(), 0, 1)
    u = fraction*t
    xyz = resample(curve, u)
    base = resample(curve, t[0])
    wide, deep = frames(base)
    stray = rng.random((n, 1)) < .022
    fan = (.18+.82*smooth(t/.27))*(1-.61*smooth((t-.62)/.38))
    for axis, size in [(wide, spread), (deep, spread*.55)]:
        offset = (.65*tuft()+.45*rnd())*size*fan
        offset += (.16+stray*.85)*size*np.sin(6*u+tuft()*3)*np.sin(np.pi*t)
        offset += .22*size*rnd()*t**4
        direction = np.stack([np.interp(u, t[0], a) for a in axis.T], axis=-1)
        xyz += offset[..., None]*direction
    tip = smooth((1-t)/np.clip(.23+.035*rnd(), .15, .34))
    r = radius*np.clip(1+.12*rnd(), .65, 1.4)*(.7+.3*smooth(t/.07))*(.008+.992*tip)
    return xyz, r


def demo():
    # Posterior study only. Z=0 at chin height. +Y behind the head.
    rng = np.random.default_rng(91)
    result = {}
    for j, (name, end, depth) in enumerate([
        ("16 Occipital", 32, 10), ("17 Shoulder", 92, 6),
        ("18 Mid", 159, 2), ("19 Lower", 229, -2),
        ("23 Transition", 354, -5), ("20 Foundation", 438, -9),
        ("22 Side", 295, -1),
    ]):
        data = bpy.data.curves.new("Guide "+name, "CURVE")
        data.dimensions = "3D"
        obj = bpy.data.objects.new("Guide "+name, data)
        bpy.context.scene.collection.objects.link(obj)
        obj.hide_render = True
        obj.hide_set(True)
        result[name] = obj
        for sign in (-1, 1):
            for k in range(24):
                edge = name.startswith("22")
                q = (k+rng.uniform(.05, .95))/24 if not edge else rng.uniform(.65, 1)
                a = 1.37*q
                phase = rng.uniform(-math.pi, math.pi)
                length = end+rng.uniform(-11, 11)+sign*4
                if j < 4:
                    length += (30+9*j)*q
                elif j == 4:
                    length += rng.uniform(-44, 62)-28*q*q
                elif j == 5:
                    length -= 66*q*q
                else:
                    length = [250, 310, 365][k % 3]+rng.uniform(-26, 26)
                root_y = 35-57*q
                pts = [(rng.normal(), root_y, 221-.003*root_y**2),
                       (16*math.sin(a)+1, root_y+16*math.cos(a), 233-.003*root_y**2)]
                for w, d, z in [(40, 54, 225), (74, 89, 199),
                                (96, 111, 157), (108, 122, 113)]:
                    pts.append((w*math.sin(a), 11+d*math.cos(a)+(root_y-11)*max(0, 1-w/85), z))
                for v in np.linspace(0, 1, 19):
                    z = 83-(83+length)*v
                    blend = smooth((83-z)/110)
                    lift = depth*blend+2.6*math.sin(np.pi*v)**2
                    sweep = .91 if j < 4 else .74
                    if j < 4:
                        sweep *= 1-.62*smooth((q-.66)/.34)
                    theta = a*(1-sweep*v**(3.5+.56*math.sin(phase)))
                    theta += .065*math.sin(phase+4*v)*v
                    waist = 118-15*math.exp(-((z+77)/55)**2)-36*smooth((-z-240)/193)
                    x = (waist+lift*.6)*math.sin(theta)
                    y = 12+(124+lift)*math.cos(theta)
                    y += blend*(1-math.cos(theta))*59-24*smooth((-z-171)/262)
                    if edge:
                        peak = [142, 193, 252][k % 3]+12*math.sin(phase)
                        bulge = 103+26*smooth((-z-67)/(peak-67))
                        bulge -= 64*((max(0,-z-peak))/(length-peak))**1.65
                        x += (bulge*(.17+.83*q)-x)*smooth((53-z)/120)
                        y += (82+42*(1-q)-y)*smooth((53-z)/120)
                    pts.append((x+5*v*math.sin(phase+6*v), y, z))
                path = data.splines.new("POLY")
                path.points.add(len(pts)-1)
                for point, (x, y, z) in zip(path.points, pts):
                    point.co = (sign*x*.001, y*.001, z*.001, 1)
    return result


def studio(scene):
    from mathutils import Vector
    def place(obj, pos):
        scene.collection.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (Vector((0, .09, -.11))-obj.location).to_track_quat('-Z', 'Y').to_euler()
        return obj
    cam = bpy.data.cameras.new("Rear")
    cam.type = "ORTHO"
    cam.ortho_scale = .742
    scene.camera = place(bpy.data.objects.new("Rear", cam), (0, 1.6, -.11))
    for name, pos, energy in [("Key", (.55, .58, .55), 9), ("Rim", (-.42, -.18, .23), 13)]:
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size = energy, .5
        place(bpy.data.objects.new(name, light), pos)
    scene.world = bpy.data.worlds.new("Warm gray")
    if not scene.world.node_tree:
        scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.68, .63, .58, 1)
    scene.render.resolution_x, scene.render.resolution_y = 480, 800
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False


def build(args):
    scene = bpy.context.scene
    if not bpy.app.background:
        raise RuntimeError("Use a separate background process")
    if args.demo:
        if bpy.data.filepath:
            raise ValueError("Run demo with --factory-startup and no input file")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.system = "METRIC"
        sources = demo()
    else:
        sources = {o.name[6:]:o for o in scene.objects if o.type == "CURVE"
                   and o.name.startswith("Guide ") and len(o.name) > 6}
    if not sources:
        raise ValueError("Expected at least one CURVE named 'Guide <zone>'")
    if any(o.name.startswith("Fiber ") for o in scene.objects):
        raise ValueError("Start from the guide master, or rename existing Fiber objects")
    mm = scene.unit_settings.scale_length*1000
    material = bpy.data.materials.new("Tea brown")
    material.diffuse_color = (.062, .033, .023, 1)
    if not material.node_tree:
        material.use_nodes = True
    nodes = material.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfHairPrincipled")
    bsdf.parametrization = 'COLOR'
    bsdf.inputs['Color'].default_value = (.057, .029, .017, 1)
    material.node_tree.links.new(bsdf.outputs[0], nodes.get("Material Output").inputs[0])
    if args.demo:
        scene.render.engine = 'CYCLES'
        scene.render.hair_type = 'STRIP'
        studio(scene)
    bpy.context.view_layer.update()
    for name, source in sorted(sources.items()):
        coords, radii, sizes = [], [], []
        if not source.data.splines:
            raise ValueError("Empty guide "+name)
        for i, spline in enumerate(source.data.splines):
            if spline.type != 'POLY' or spline.use_cyclic_u or len(spline.points) < 4:
                raise ValueError("Need open POLY with 4+ points: "+name)
            p = np.array([source.matrix_world @ pt.co.xyz for pt in spline.points])*mm
            rng = np.random.default_rng([args.seed, *name.encode(), i])
            v, r = strands(p, args.children, rng, args.radius, args.cut, args.spread)
            coords.append(v.ravel())
            radii.append(r.ravel())
            sizes.extend([v.shape[1]]*len(v))
        hair = bpy.data.hair_curves.new("Fiber "+name)
        hair.add_curves(sizes)
        hair.attributes["position"].data.foreach_set("vector", (np.concatenate(coords)/mm).astype('f'))
        attr = hair.attributes.get("radius") or hair.attributes.new("radius", "FLOAT", "POINT")
        attr.data.foreach_set("value", (np.concatenate(radii)/mm).astype('f'))
        if args.zones:
            zone = material.copy()
            zone.name = "Zone "+name
            rgb = {"16": (.17, .40, .47), "17": (.26, .59, .56),
                   "18": (.84, .48, .21), "19": (.66, .24, .18),
                   "20": (.09, .09, .19), "22": (.63, .35, .49),
                   "23": (.29, .20, .37)}[name[:2]]
            zone.diffuse_color = (*rgb, 1)
            diffuse = zone.node_tree.nodes.new("ShaderNodeBsdfDiffuse")
            diffuse.inputs[0].default_value = (*rgb, 1)
            zone.node_tree.links.new(diffuse.outputs[0], zone.node_tree.nodes.get("Material Output").inputs[0])
            hair.materials.append(zone)
        else:
            hair.materials.append(material)
        ob = bpy.data.objects.new("Fiber "+name, hair)
        scene.collection.objects.link(ob)
        print(ob.name, len(sizes), "strands")
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out), check_existing=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--zones", action="store_true", help="Color the demo layers")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--children", type=int, default=36)
    parser.add_argument("--radius", type=float, default=.035, help="radius in mm")
    parser.add_argument("--spread", type=float, default=3.2, help="width scale in mm")
    parser.add_argument("--seed", type=int, default=9274)
    parser.add_argument("--cut", type=float, default=.09)
    opts = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    opts.out = opts.out.absolute()
    if opts.zones and not opts.demo:
        parser.error("--zones requires --demo")
    if opts.out.suffix != ".blend" or opts.out.exists() or opts.out.is_symlink():
        parser.error("Choose a NEW .blend path")
    if not (1 <= opts.children <= 1000 and 0 < opts.radius <= 1 and 0 <= opts.cut < .5
            and 0 < opts.spread <= 50 and opts.seed >= 0):
        parser.error("Invalid density, radius, cut, spread or seed")
    build(opts)
