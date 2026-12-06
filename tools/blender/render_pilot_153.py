"""#153 pilot: data-driven 12x12 miniature diorama render (ground + depth-sliced sprites).

Usage (cwd = repo/worktree root so Cycles caches land there and can be removed):
  blender --background --python tools/blender/render_pilot_153.py -- [--preview PATH] [--only ground|sprites|backdrop] [--samples N]

Reads tools/blender/pilot_map_153.json, builds the scene with tools/blender/miniature_kit.py and writes
  assets/miniature/pilot153/ground.webp          full board (1816x958 logical, 1.5x) for ensureTerrainCache
  assets/miniature/pilot153/<group>.webp         tall props / plateau / rock cluster, cropped with the SAME camera
  assets/miniature/pilot153/backdrop_{day,night}.webp
  js/miniature-pilot-map.js                      ZS.MINIATURE_PILOT (map data + sprite manifest, file:// safe)
"""

import bpy
import json
import math
import os
import random
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import miniature_kit as kit  # noqa: E402
import ground_builder_153  # noqa: E402
from mathutils import Vector, noise  # noqa: E402

REPO = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
MAP_PATH = os.path.join(SCRIPT_DIR, "pilot_map_153.json")
OUT_DIR = os.path.join(REPO, "assets", "miniature", "pilot153")
JS_OUT = os.path.join(REPO, "js", "miniature-pilot-map.js")
ASSET_REL = "assets/miniature/pilot153/"

GROUND_SCALE = 4.0
SPRITE_SCALE = 4.0
MASK_RES = 8  # mask pixels per tile


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"preview": None, "only": None, "samples": 128}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--preview":
            opts["preview"] = argv[i + 1]
            i += 1
        elif a == "--only":
            opts["only"] = argv[i + 1]
            i += 1
        elif a == "--samples":
            opts["samples"] = int(argv[i + 1])
            i += 1
        i += 1
    return opts


# ---------------------------------------------------------------------------
# Map helpers
# ---------------------------------------------------------------------------
class PilotMap:
    def __init__(self, data):
        self.d = data
        self.ox, self.oy = data["origin"]
        self.size = data["size"]
        self.tiles = data["tiles"]
        self.plateau_cells = set()
        self.ramp_cells = set()
        for p in data.get("plateaus", []):
            self.plateau_cells |= {tuple(c) for c in p["cells"]}
            self.ramp_cells |= {tuple(r["cell"]) for r in p.get("ramps", [])}
        self.rock_cells = set()
        for rc in data.get("rockClusters", []):
            self.rock_cells |= {tuple(c) for c in rc["cells"]}
        self.prop_cells = set()
        for pr in data.get("props", []):
            self.prop_cells |= {tuple(c) for c in pr["cells"]}
        self._validate()

    def _validate(self):
        legend_cells = {"P": self.plateau_cells, "R": self.ramp_cells, "K": self.rock_cells}
        for ch, cells in legend_cells.items():
            for (x, y) in cells:
                got = self.char_at(x, y)
                if got != ch:
                    raise ValueError(f"tile ({x},{y}) is '{got}' but listed as '{ch}'")

    def char_at(self, tx, ty):
        lx, ly = tx - self.ox, ty - self.oy
        if 0 <= lx < self.size and 0 <= ly < self.size:
            return self.tiles[ly][lx]
        return None


def seg_dist(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    cx, cy = ax + dx * t, ay + dy * t
    return math.hypot(px - cx, py - cy)


def road_dist(pm, gx, gy):
    best = 1e9
    for r in pm.d.get("roads", []):
        pts = r["points"]
        for i in range(len(pts) - 1):
            best = min(best, seg_dist(gx, gy, pts[i], pts[i + 1]) - r["width"] * 0.5)
    return best


TILE_MASK = {  # (grass, gravel, compacted)
    "D": (0.0, 0.05, 0.18),
    "G": (0.92, 0.0, 0.0),
    "g": (0.08, 0.85, 0.25),
    "C": (0.0, 0.2, 0.7),
    "A": (0.0, 0.3, 0.5),
    "P": (0.35, 0.15, 0.15),
    "R": (0.15, 0.20, 0.20),
    "K": (0.30, 0.25, 0.15),
}


def build_mask(pm):
    W = H = kit.N * MASK_RES
    outer = pm.d.get("outer", {})
    seed = outer.get("seed", 1)
    grass_cov = outer.get("grass", 0.4)
    off = Vector((seed * 0.37, seed * 0.11, 0.0))
    buf = [[0.0, 0.0, 0.0] for _ in range(W * H)]
    plate = pm.plateau_cells
    for py in range(H):
        gy = kit.N - (py + 0.5) / MASK_RES
        for px in range(W):
            gx = (px + 0.5) / MASK_RES
            tx, ty = int(gx), int(gy)
            ch = pm.char_at(tx, ty)
            if ch is not None:
                g, gr, cp = TILE_MASK.get(ch, (0, 0, 0))
            else:
                n = noise.noise(Vector((gx * 0.5, gy * 0.5, 0.0)) + off)
                g = max(0.0, min(1.0, (n + (grass_cov - 0.5) * 1.2) * 2.2 + 0.5))
                n2 = noise.noise(Vector((gx * 0.8, gy * 0.8, 3.0)) + off)
                gr = max(0.0, min(1.0, (n2 - 0.35) * 3.0))
                cp = 0.08
                # dark outer quarantine ring hint on last 2 tiles
                edge = min(gx, gy, kit.N - gx, kit.N - gy)
                if edge < 1.6:
                    cp = max(cp, 0.35 * (1.6 - edge))
            rd = road_dist(pm, gx, gy)
            if rd < 0.55:
                k = 1.0 - max(0.0, rd) / 0.55
                gr = max(gr, 0.75 * k)
                cp = max(cp, 0.6 * k)
                g *= 1.0 - k
            buf[py * W + px] = [g, gr, cp]
    # 2x box blur radius 2 (soft painted transitions)
    for _ in range(2):
        tmp = [None] * (W * H)
        r = 2
        for py in range(H):
            for px in range(W):
                acc = [0.0, 0.0, 0.0]
                cnt = 0
                for k in range(-r, r + 1):
                    xx = min(W - 1, max(0, px + k))
                    v = buf[py * W + xx]
                    acc[0] += v[0]; acc[1] += v[1]; acc[2] += v[2]
                    cnt += 1
                tmp[py * W + px] = [acc[0] / cnt, acc[1] / cnt, acc[2] / cnt]
        for py in range(H):
            for px in range(W):
                acc = [0.0, 0.0, 0.0]
                cnt = 0
                for k in range(-r, r + 1):
                    yy = min(H - 1, max(0, py + k))
                    v = tmp[yy * W + px]
                    acc[0] += v[0]; acc[1] += v[1]; acc[2] += v[2]
                    cnt += 1
                buf[py * W + px] = [acc[0] / cnt, acc[1] / cnt, acc[2] / cnt]
    img = bpy.data.images.new("PilotMask", W, H, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    flat = []
    for v in buf:
        flat += [v[0], v[1], v[2], 1.0]
    img.pixels.foreach_set(flat)
    img.pack()

    def sample(gx, gy):
        px = min(W - 1, max(0, int(gx * MASK_RES)))
        py = min(H - 1, max(0, int((kit.N - gy) * MASK_RES)))
        return buf[py * W + px]
    return img, sample


# ---------------------------------------------------------------------------
# Scene construction
# ---------------------------------------------------------------------------
def build_road(M, road):
    import bmesh
    pts = road["points"]
    width = road["width"]
    across = 9
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    dist0 = 0.0
    for si in range(len(pts) - 1):
        a = Vector((pts[si][0], pts[si][1]))
        b = Vector((pts[si + 1][0], pts[si + 1][1]))
        d = b - a
        L = d.length
        dirv = d.normalized()
        perp = Vector((-dirv.y, dirv.x))
        steps = max(2, int(L / 0.12))
        rows = []
        for s in range(steps + 1):
            t = s / steps
            c = a + d * t
            row = []
            for k in range(across):
                v = k / (across - 1)
                o = (v - 0.5) * width
                if k in (0, across - 1):
                    o += math.copysign(1, o) * 0.07 * noise.noise(Vector((c.x * 2.3, c.y * 2.3, k * 5.0)))
                g = c + perp * o
                z = 0.0 if k in (0, across - 1) else 0.009
                row.append((bm.verts.new(kit.grid_to_bl(g.x, g.y, z)), dist0 + L * t, v))
            rows.append(row)
        for s in range(steps):
            for k in range(across - 1):
                quad = [rows[s][k], rows[s + 1][k], rows[s + 1][k + 1], rows[s][k + 1]]
                f = bm.faces.new([q[0] for q in quad])
                for loop, q in zip(f.loops, quad):
                    loop[uv_layer].uv = (q[1], q[2])
        dist0 += L
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    mat_key = {"lanes": "asphalt", "stalls": "asphalt_stalls", "none": "asphalt_plain"}[road.get("marks", "lanes")]
    return kit.mesh_obj("Road_" + road["id"], bm, M[mat_key], smooth=True)


def build_slabs(M, pm, rng):
    objs = []
    for ly, row in enumerate(pm.tiles):
        for lx, ch in enumerate(row):
            if ch != "C":
                continue
            tx, ty = pm.ox + lx, pm.oy + ly
            c = kit.tile_center(tx, ty)
            hz = 0.026 + rng.uniform(-0.004, 0.004)
            o = kit.box(f"Slab_{tx}_{ty}", (0.958, 0.958, hz), (c.x, c.y, hz * 0.5 - 0.002),
                        (rng.uniform(-0.006, 0.006), rng.uniform(-0.006, 0.006), rng.uniform(-0.006, 0.006)),
                        mat=M["concrete"], bevel=0.014, segs=2)
            objs.append(o)
    return objs


def scatter_points(sample, rng, count, pick, region=None, exclude=None):
    pts = []
    tries = 0
    while len(pts) < count and tries < count * 40:
        tries += 1
        if region:
            gx = rng.uniform(region[0], region[2])
            gy = rng.uniform(region[1], region[3])
        else:
            gx = rng.uniform(0.15, kit.N - 0.15)
            gy = rng.uniform(0.15, kit.N - 0.15)
        if exclude and exclude(gx, gy):
            continue
        m = sample(gx, gy)
        if rng.random() < pick(m):
            p = kit.grid_to_bl(gx, gy, 0.0)
            pts.append((p.x, p.y, 0.0))
    return pts


def build_scene(pm, opts):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.reset_material_cache()
    scene = bpy.context.scene
    kit.setup_render(scene, opts["samples"])
    kit.setup_lights(scene)
    kit.setup_board_camera(scene, GROUND_SCALE)
    M = kit.mats()
    mask_img, sample = build_mask(pm)
    ground_mat = kit.mat_ground(mask_img)
    rng = random.Random(pm.d.get("outer", {}).get("seed", 1))

    ground = []
    ground += kit.build_board(ground_mat, M)
    shadow_catcher = [o for o in ground if o.name.startswith("ShadowCatcher")]
    for r in pm.d.get("roads", []):
        ground.append(build_road(M, r))
    for tr in pm.d.get("tracks", []):
        ground += kit.ground_track([kit.grid_to_bl(*p) for p in tr["points"]])
    ground += build_slabs(M, pm, rng)

    def blocked(gx, gy):
        t = (int(gx), int(gy))
        if pm.char_at(*t) == "C":
            return True
        return road_dist(pm, gx, gy) < 0.0

    pebs = kit.pebble_meshes(M["rock"], 5, 3)
    tufts = kit.grass_tuft_meshes(M["grass"], 3, 11)
    gp = scatter_points(sample, rng, 650, lambda m: m[1] * 0.9, exclude=blocked)
    ground += kit.scatter_instances(pebs, gp, "Gravel", rng, (0.022, 0.055), 0.35, 0.6)
    tp = scatter_points(sample, rng, 1100, lambda m: max(0.0, m[0] - 0.35) * 1.4, exclude=blocked)
    ground += kit.scatter_instances(tufts, tp, "Tuft", rng, (0.05, 0.09), 0.1, 1.0)

    for pr in pm.d.get("props", []):
        if pr["type"] in ("wrecked_car", "burnt_tree"):
            ground += kit.dirt_skirt(M, [kit.grid_to_bl(*pr["pos"])], 0.42 if pr["type"] == "burnt_tree" else 0.55, 7, "PropSkirt")
    for gd in pm.d.get("groundDetails", []):
        if gd["type"] == "manhole":
            z = 0.009 if road_dist(pm, *gd["pos"]) < 0 else 0.0
            ground += kit.ground_manhole(M, kit.grid_to_bl(*gd["pos"]), z)
        elif gd["type"] == "puddle":
            z = 0.009 if road_dist(pm, *gd["pos"]) < 0 else 0.0
            ground += kit.ground_puddle(M, kit.grid_to_bl(*gd["pos"]), gd["r"], gd.get("seed", 1), z)
        elif gd["type"] == "fallen_pole":
            ground += kit.ground_fallen_pole(M, kit.grid_to_bl(*gd["from"]), kit.grid_to_bl(*gd["to"]))

    groups = {}
    lights = []
    for pr in pm.d.get("props", []):
        builder = kit.PROP_BUILDERS[pr["type"]]
        objs = builder(M, pr.get("seed", 0))
        pos = kit.grid_to_bl(*pr["pos"])
        kit.place(objs, pos, pr.get("rot", 0))
        groups[pr["id"]] = {"objs": objs, "cells": [list(c) for c in pr["cells"]], "kind": "prop", "type": pr["type"]}
        if pr.get("light"):
            a = math.radians(pr.get("rot", 0))
            hx, hy = pos.x + math.cos(a) * 0.29, pos.y + math.sin(a) * 0.29
            lights.append({"id": pr["id"], "gx": round(hx + kit.HALF_N, 3), "gy": round(kit.HALF_N - hy, 3),
                           "z": pr["light"].get("z", 50), "r": pr["light"].get("r", 2.2)})
    return scene, ground, shadow_catcher, groups, lights


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
def set_pass(ground, groups, active=None, shadow_catcher=()):
    for o in ground:
        o.visible_camera = active is None
        o.is_holdout = active is not None
    for sc in shadow_catcher:
        sc.hide_render = active is not None
        sc.visible_camera = True
        sc.is_holdout = False
    for gid, g in groups.items():
        vis = (active == gid)
        for o in g["objs"]:
            o.visible_camera = vis
            o.is_holdout = False


def group_bounds_px(objs, S):
    dg = bpy.context.evaluated_depsgraph_get()
    x0 = y0 = 1e9
    x1 = y1 = -1e9
    zmax = 0.0
    for o in objs:
        if o.hide_render:
            continue
        ev = o.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except Exception:
            continue
        if me is None:
            continue
        mw = ev.matrix_world
        for v in me.vertices:
            co = mw @ v.co
            zmax = max(zmax, co.z)
            wx, wy = kit.bl_to_world_px(co)
            x0 = min(x0, wx); x1 = max(x1, wx)
            y0 = min(y0, wy); y1 = max(y1, wy)
        ev.to_mesh_clear()
    pad = 5.0
    ix0 = max(0, int(math.floor((x0 - pad - kit.WORLD_MIN_X) * S)))
    iy0 = max(0, int(math.floor((y0 - pad - kit.WORLD_MIN_Y) * S)))
    ix1 = min(int(round(kit.WORLD_W * S)), int(math.ceil((x1 + pad - kit.WORLD_MIN_X) * S)))
    iy1 = min(int(round(kit.WORLD_H * S)), int(math.ceil((y1 + pad - kit.WORLD_MIN_Y) * S)))
    return ix0, iy0, ix1, iy1, zmax


def render_to(scene, path, fmt="WEBP", quality=86):
    kit.set_output(scene, fmt, quality, True)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[pilot153] wrote {path}", flush=True)


def render_group(scene, gid, g, ground, groups, shadow_catcher):
    S = SPRITE_SCALE
    kit.set_resolution(scene, S)
    set_pass(ground, groups, gid, shadow_catcher)
    ix0, iy0, ix1, iy1, zmax = group_bounds_px(g["objs"], S)
    rx, ry = scene.render.resolution_x, scene.render.resolution_y
    r = scene.render
    r.use_border = True
    r.use_crop_to_border = True
    r.border_min_x = (ix0 + 0.1) / rx
    r.border_max_x = (ix1 + 0.1) / rx
    r.border_min_y = (ry - iy1 + 0.1) / ry
    r.border_max_y = (ry - iy0 + 0.1) / ry
    path = os.path.join(OUT_DIR, gid + ".webp")
    render_to(scene, path, "WEBP", 90)
    r.use_border = False
    img = bpy.data.images.load(path)
    w, h = img.size[0], img.size[1]
    bpy.data.images.remove(img)
    if (w, h) != (ix1 - ix0, iy1 - iy0):
        print(f"[pilot153] WARN size mismatch {gid}: {(w, h)} vs {(ix1 - ix0, iy1 - iy0)}", flush=True)
    return {
        "src": ASSET_REL + gid + ".webp",
        "kind": g["kind"],
        "type": g.get("type", g["kind"]),
        "cells": g["cells"],
        "wx": round(kit.WORLD_MIN_X + ix0 / S, 3),
        "wy": round(kit.WORLD_MIN_Y + iy0 / S, 3),
        "ww": round(w / S, 3),
        "wh": round(h / S, 3),
        "h": round(zmax * kit.Z_PX_PER_UNIT + 3.0, 1),
        "hBase": round(kit.PLATEAU_ELEV_PX + 2.0, 1) if g["kind"] == "plateau" else None,
    }


def render_backdrops(opts):
    out = {}
    for key, center, edge in (("day", "#22324A", "#0B121D"), ("night", "#131D2E", "#060A12")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        kit.reset_material_cache()
        scene = bpy.context.scene
        kit.setup_render(scene, 96)
        scene.render.film_transparent = False
        scene.render.resolution_x = 2560
        scene.render.resolution_y = 1440
        mat, nb, bsdf = kit.new_material("Backdrop")
        co = nb.coord("Object")
        mp = nb.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.085, 0.15, 1.0)
        nb.links.new(co, mp.inputs["Vector"])
        grad = nb.new("ShaderNodeTexGradient")
        grad.gradient_type = "QUADRATIC_SPHERE"
        nb.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
        col = nb.mix(grad.outputs["Fac"], kit.hex_lin(edge), kit.hex_lin(center))
        col = nb.mix(nb.mr(nb.noise(co, 0.6, 3.0), 0.3, 0.7, 0.0, 0.06), col, (1.0, 1.0, 1.0, 1.0), "OVERLAY")
        em = nb.new("ShaderNodeEmission")
        nb.links.new(col, em.inputs["Color"])
        out_node = [n for n in nb.nodes if n.type == "OUTPUT_MATERIAL"][0]
        nb.links.new(em.outputs["Emission"], out_node.inputs["Surface"])
        bpy.ops.mesh.primitive_plane_add(size=40.0)
        plane = bpy.context.active_object
        plane.data.materials.append(mat)
        cam_d = bpy.data.cameras.new("BgCam")
        cam_d.type = "ORTHO"
        cam_d.ortho_scale = 16.0
        cam = bpy.data.objects.new("BgCam", cam_d)
        scene.collection.objects.link(cam)
        cam.location = (0, 0, 10)
        scene.camera = cam
        scene.view_settings.look = "None"
        kit.set_output(scene, "WEBP", 88, False)
        path = os.path.join(OUT_DIR, f"backdrop_{key}.webp")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        out[key] = ASSET_REL + f"backdrop_{key}.webp"
    return out


def write_manifest(pm, ground_entry, sprites, backdrops, lights):
    data = {
        "id": pm.d["id"],
        "version": pm.d.get("version", 1),
        "map": {k: pm.d.get(k) for k in ("board", "origin", "size", "legend", "tiles", "roads", "tracks", "plateaus", "rockClusters", "props", "groundDetails")},
        "world": {"minX": kit.WORLD_MIN_X, "minY": kit.WORLD_MIN_Y, "w": kit.WORLD_W, "h": kit.WORLD_H},
        "ground": ground_entry,
        "backdrops": backdrops,
        "sprites": sprites,
        "lights": lights,
    }
    js = ("// AUTO-GENERATED by tools/blender/render_pilot_153.py from tools/blender/pilot_map_153.json. Do not edit.\n"
          "window.ZS = window.ZS || {};\n"
          "ZS.MINIATURE_PILOT = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    with open(JS_OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(js)
    print(f"[pilot153] wrote {JS_OUT}", flush=True)


def main():
    opts = parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MAP_PATH, "r", encoding="utf-8") as f:
        pm = PilotMap(json.load(f))

    manifest_path = JS_OUT
    prev = None
    if os.path.exists(manifest_path) and opts["only"]:
        try:
            txt = open(manifest_path, encoding="utf-8").read()
            marker = "ZS.MINIATURE_PILOT = "
            prev = json.loads(txt[txt.index(marker) + len(marker):].rstrip().rstrip(";"))
        except Exception:
            prev = None

    ground_entry = prev["ground"] if prev else None
    sprites = prev["sprites"] if prev else {}
    backdrops = prev["backdrops"] if prev else {}
    lights = prev.get("lights", []) if (prev and opts["only"] == "ground") else []

    if opts["only"] == "ground" and not opts["preview"]:
        scene, _ = ground_builder_153.build_ground_scene(opts["samples"], GROUND_SCALE)
        path = os.path.join(OUT_DIR, "ground.webp")
        render_to(scene, path, "WEBP", 92)
        ground_entry = {"src": ASSET_REL + "ground.webp", "scale": GROUND_SCALE,
                        "wx": kit.WORLD_MIN_X, "wy": kit.WORLD_MIN_Y, "ww": kit.WORLD_W, "wh": kit.WORLD_H}
        write_manifest(pm, ground_entry, sprites, backdrops, lights)
        print("[pilot153] DONE (ground)", flush=True)
        return

    scene, ground, sc, groups, lights = build_scene(pm, opts)

    if opts["preview"]:
        kit.set_resolution(scene, 0.75)
        set_pass(ground, groups, None, sc)
        for g in groups.values():
            for o in g["objs"]:
                o.visible_camera = True
        render_to(scene, opts["preview"], "PNG")
        if opts["only"] == "preview":
            return

    if opts["only"] in (None, "ground"):
        kit.set_resolution(scene, GROUND_SCALE)
        set_pass(ground, groups, None, sc)
        path = os.path.join(OUT_DIR, "ground.webp")
        render_to(scene, path, "WEBP", 92)
        ground_entry = {"src": ASSET_REL + "ground.webp", "scale": GROUND_SCALE,
                        "wx": kit.WORLD_MIN_X, "wy": kit.WORLD_MIN_Y, "ww": kit.WORLD_W, "wh": kit.WORLD_H}
    if opts["only"] in (None, "sprites"):
        sprites = {}
        for gid, g in groups.items():
            sprites[gid] = render_group(scene, gid, g, ground, groups, sc)
    if opts["only"] in (None, "backdrop"):
        backdrops = render_backdrops(opts)
    write_manifest(pm, ground_entry, sprites, backdrops, lights)
    print("[pilot153] DONE", flush=True)


if __name__ == "__main__":
    main()
