"""#153 step 3: modular terrain (plateau 16 masks + ramp 4 dirs) + urban obstacles replacing rocks.

Usage (cwd = worktree root):
  Set-Location .worktrees/exp-blender-miniature
  blender --background --python tools/blender/render_pilot_modular_terrain_153.py

Generates:
  assets/miniature/pilot153/terrain/plateau_m0..14.webp, plateau_m15_v0..2.webp
  assets/miniature/pilot153/terrain/ramp_e/w/s/n.webp
  assets/miniature/pilot153/terrain/obs_low_v0..5.webp
  assets/miniature/pilot153/terrain/obs_tall_v0..5.webp
  js/miniature-pilot-terrain.js
"""

import bpy
import bmesh
import json
import math
import os
import random
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import miniature_kit as kit  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402

REPO = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO, "assets", "miniature", "pilot153", "terrain")
JS_OUT = os.path.join(REPO, "js", "miniature-pilot-terrain.js")
ASSET_REL = "assets/miniature/pilot153/terrain/"
SPRITE_SCALE = 4


def setup_sprite_scene(log_w, log_h, origin_y, samples=96):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.reset_material_cache()
    scene = bpy.context.scene
    kit.setup_render(scene, samples=samples)
    kit.setup_lights(scene)
    kit.set_output(scene, fmt="WEBP", quality=92, rgba=True)

    scene.render.resolution_x = int(log_w * SPRITE_SCALE)
    scene.render.resolution_y = int(log_h * SPRITE_SCALE)
    scene.render.resolution_percentage = 100

    cam_data = bpy.data.cameras.new("IsoCam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.ortho_scale = (log_w / kit.TILE_W) * kit.SQRT2
    cam_data.clip_start = 0.5
    cam_data.clip_end = 200.0
    cam = bpy.data.objects.new("IsoCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    z_look = (origin_y - log_h * 0.5) / kit.Z_PX_PER_UNIT
    dist = 40.0
    cam.location = (dist * 0.6123724357, -dist * 0.6123724357, z_look + dist * 0.5)
    cam.rotation_euler = (math.radians(60.0), 0.0, math.radians(45.0))
    return scene


def add_shadow_plane(cx=0.0, cy=0.0, sx=2.4, sy=2.4, z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(cx, cy, z))
    pl = bpy.context.active_object
    pl.scale = (sx, sy, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    pl.is_shadow_catcher = True
    return pl


def build_plateau_top_mat(seed_off=(0.0, 0.0, 0.0)):
    """Seamless painted-model taupe dirt + muted dry grass without square tile seams."""
    mat, nb, bsdf = kit.new_material("M_PlateauTop")
    co = nb.coord("Object")
    co2 = nb.vmath("ADD", co, seed_off)
    # Tight mean value + mid/high-frequency grain so connected tiles show zero grid borders
    dirt = nb.mix(nb.mr(nb.noise(co2, 4.2, 2.5), 0.36, 0.64), kit.P("dirt_dark"), kit.P("dirt"))
    dirt = nb.mix(nb.mr(nb.noise(co2, 7.6, 2.0), 0.50, 0.76, 0.0, 0.38), dirt, kit.P("dirt_light"))
    grass_m = nb.mr(nb.noise(co2, 4.8, 2.5, 0.50), 0.48, 0.68, 0.0, 0.40, smooth=True)
    grass = nb.mix(nb.mr(nb.noise(co2, 6.4, 2.0), 0.35, 0.65), kit.P("grass_dark"), kit.P("grass"))
    col = nb.mix(grass_m, dirt, grass)
    peb = nb.mr(nb.voronoi(co2, 26.0, "F1"), 0.09, 0.18, 1.0, 0.0)
    col = nb.mix(nb.math("MULTIPLY", peb, 0.22), col, kit.P("gravel"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.94)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.22)
    nrm = nb.bump(nb.noise(co2, 9.5, 2.0), 0.11, 0.01)
    nrm = nb.bump(peb, 0.22, 0.01, normal=nrm)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    return mat


def add_faceted_rock(name, size, seed, mat, cuts=10, cut_d=0.72):
    """Angular flat-shaded miniature cliff rock (faceted stone planes, zero smooth blob)."""
    obj = kit.boulder(name, size, seed, mat, cuts=cuts, cut_d=cut_d, subsurf=0)
    polys = obj.data.polygons
    if len(polys) > 0:
        polys.foreach_set("use_smooth", [False] * len(polys))
    obj.data.update()
    return obj


def build_plateau_slab(conn_mask, top_mat, side_mat):
    pad_n = 0.022 if (conn_mask & 1) else 0.0
    pad_e = 0.022 if (conn_mask & 2) else 0.0
    pad_s = 0.022 if (conn_mask & 4) else 0.0
    pad_w = 0.022 if (conn_mask & 8) else 0.0

    x0, x1 = -0.5 - pad_w, 0.5 + pad_e
    y0, y1 = -0.5 - pad_s, 0.5 + pad_n
    z_top = kit.PLATEAU_Z
    z_bot = -0.02

    bm = bmesh.new()
    nx = ny = 8
    top_g, bot_g = [], []
    for iy in range(ny + 1):
        y = y0 + (y1 - y0) * (iy / ny)
        rt, rb = [], []
        for ix in range(nx + 1):
            x = x0 + (x1 - x0) * (ix / nx)
            # Subtle organic dirt lip overhang strictly on exposed edges (interior & connected edges stay exact)
            vx, vy, vz = x, y, z_top
            if iy == 0 and not (conn_mask & 4) and (0 < ix < nx):
                vy -= 0.012 + 0.008 * math.sin(ix * 1.9)
                vz += 0.003 * math.cos(ix * 2.1)
            elif iy == ny and not (conn_mask & 1) and (0 < ix < nx):
                vy += 0.012 + 0.008 * math.sin(ix * 1.7)
            if ix == nx and not (conn_mask & 2) and (0 < iy < ny):
                vx += 0.012 + 0.008 * math.sin(iy * 2.0)
                vz += 0.003 * math.cos(iy * 2.3)
            elif ix == 0 and not (conn_mask & 8) and (0 < iy < ny):
                vx -= 0.012 + 0.008 * math.sin(iy * 1.8)
            rt.append(bm.verts.new((vx, vy, vz)))
            if ix in (0, nx) or iy in (0, ny):
                rb.append(bm.verts.new((x, y, z_bot)))
            else:
                rb.append(None)
        top_g.append(rt)
        bot_g.append(rb)

    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]))
            f.material_index = 0

    side_pairs = []
    if not (conn_mask & 4):
        side_pairs += [((bot_g[0][ix], bot_g[0][ix + 1], top_g[0][ix + 1], top_g[0][ix])) for ix in range(nx)]
    if not (conn_mask & 2):
        side_pairs += [((bot_g[iy][nx], bot_g[iy + 1][nx], top_g[iy + 1][nx], top_g[iy][nx])) for iy in range(ny)]
    if not (conn_mask & 1):
        side_pairs += [((top_g[ny][ix], top_g[ny][ix + 1], bot_g[ny][ix + 1], bot_g[ny][ix])) for ix in range(nx)]
    if not (conn_mask & 8):
        side_pairs += [((top_g[iy][0], top_g[iy + 1][0], bot_g[iy + 1][0], bot_g[iy][0])) for iy in range(ny)]

    for quad in side_pairs:
        f = bm.faces.new(quad)
        f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj("PlateauSlab", bm, top_mat)
    obj.data.materials.append(side_mat)
    return obj


def _place_cliff_cluster(s_name, rng, M):
    """Dense overlapping faceted cliff boulders + lower talus scree + dark soil toe."""
    z_p = kit.PLATEAU_Z
    # 5 primary overlapping angular rock blocks hugging the vertical cliff face
    for k, t_base in enumerate((-0.44, -0.22, 0.0, 0.22, 0.44)):
        t = t_base + rng.uniform(-0.03, 0.03)
        off = rng.uniform(0.47, 0.51)
        bx = t if s_name == "S" else off
        by = -off if s_name == "S" else t
        w_along = rng.uniform(0.34, 0.43)
        d_out = rng.uniform(0.24, 0.31)
        hh = z_p * rng.uniform(1.06, 1.32)
        size = (w_along, d_out, hh) if s_name == "S" else (d_out, w_along, hh)
        rk = add_faceted_rock(f"CliffMain_{s_name}_{k}", size, rng.randrange(10000), M["rock"], cuts=10, cut_d=0.72)
        # Keep boulder crests tucked right at or below the plateau earth lip
        rk.location = (bx, by, z_p * 0.94 - hh * 0.5 + rng.uniform(-0.015, 0.01))
        rk.rotation_euler = (rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10), rng.uniform(-0.32, 0.32))

    # 5 staggered lower footing / talus scree stones along the cliff base
    for k, t_base in enumerate((-0.38, -0.18, 0.02, 0.21, 0.40)):
        t = t_base + rng.uniform(-0.03, 0.03)
        off = rng.uniform(0.53, 0.59)
        bx = t if s_name == "S" else off
        by = -off if s_name == "S" else t
        w_along = rng.uniform(0.22, 0.30)
        d_out = rng.uniform(0.18, 0.25)
        hh = z_p * rng.uniform(0.46, 0.72)
        size = (w_along, d_out, hh) if s_name == "S" else (d_out, w_along, hh)
        rk = add_faceted_rock(f"CliffFoot_{s_name}_{k}", size, rng.randrange(10000), M["rock"], cuts=8, cut_d=0.68)
        rk.location = (bx, by, hh * 0.36)
        rk.rotation_euler = (rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(-0.45, 0.45))

    # Dark soil fillet mounds tucked under rock bases so boulders root into ground
    for k, t_base in enumerate((-0.30, 0.0, 0.30)):
        bx = t_base if s_name == "S" else 0.54
        by = -0.54 if s_name == "S" else t_base
        size = (0.44, 0.16, 0.065) if s_name == "S" else (0.16, 0.44, 0.065)
        soil = add_faceted_rock(f"CliffSoil_{s_name}_{k}", size, rng.randrange(10000), M["dirt_dark"], cuts=6, cut_d=0.60)
        soil.location = (bx, by, 0.015)


def _place_corner_rocks(tag, cx, cy, rng, M):
    z_p = kit.PLATEAU_Z
    hh = z_p * rng.uniform(1.10, 1.28)
    rk = add_faceted_rock(f"CliffCorner_{tag}", (0.34, 0.34, hh), rng.randrange(10000), M["rock"], cuts=10, cut_d=0.72)
    rk.location = (cx, cy, z_p * 0.93 - hh * 0.5)
    rk.rotation_euler = (0.0, 0.0, rng.uniform(0.3, 1.2))
    hh2 = z_p * rng.uniform(0.48, 0.66)
    out_x = cx + (0.07 if cx > 0 else -0.07)
    out_y = cy + (0.07 if cy > 0 else -0.07)
    ft = add_faceted_rock(f"CliffCornerFoot_{tag}", (0.24, 0.24, hh2), rng.randrange(10000), M["rock"], cuts=8, cut_d=0.68)
    ft.location = (out_x, out_y, hh2 * 0.34)
    ft.rotation_euler = (0.0, 0.0, rng.uniform(-0.6, 0.6))


def render_plateau(key, conn_mask, variant=0):
    log_w, log_h, origin_x, origin_y = 108, 96, 54, 54
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    M = kit.mats()
    top_mat = build_plateau_top_mat((variant * 1.9, variant * -1.7, 0.0))
    build_plateau_slab(conn_mask, top_mat, M["rock"])

    rng = random.Random(2100 + conn_mask * 37 + variant * 97)

    # Dense retaining rock embankment along exposed cliff faces (skip connected edges)
    for s_name, bit in (("S", 4), ("E", 2)):
        if conn_mask & bit:
            continue
        _place_cliff_cluster(s_name, rng, M)
        # Bounded shadow catcher strip strictly outside exposed cliff face
        if s_name == "E":
            add_shadow_plane(0.88, 0.0, 0.76, 1.08, z=0.0)
        else:
            add_shadow_plane(0.0, -0.88, 1.08, 0.76, z=0.0)

    # Wrap exposed slab corners so no boxy 90-degree vertical wall edges peek through
    if not (conn_mask & 4) and not (conn_mask & 2):
        _place_corner_rocks("SE", 0.49, -0.49, rng, M)
    if not (conn_mask & 4) and not (conn_mask & 8):
        _place_corner_rocks("SW", -0.49, -0.49, rng, M)
    if not (conn_mask & 2) and not (conn_mask & 1):
        _place_corner_rocks("EN", 0.49, 0.49, rng, M)

    # Interior m15 variants get subtle low grit pebbles/grass well inside tile center
    if conn_mask == 15 and variant > 0:
        pebs = kit.pebble_meshes(M["rock"], 3, 13 + variant)
        tufts = kit.grass_tuft_meshes(M["grass"], 2, 23 + variant)
        pts = [(rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), kit.PLATEAU_Z) for _ in range(3)]
        kit.scatter_instances(pebs, pts[:2], "TopPeb", rng, (0.025, 0.042), 0.35, 0.55)
        kit.scatter_instances(tufts, pts[2:], "TopTuft", rng, (0.045, 0.075), 0.1, 0.9)

    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def ramp_xyz(u, v, z_add, dx, dy):
    z = u * kit.PLATEAU_Z + z_add
    if dx == 1:
        return (-0.5 + u * 1.022, v, z)
    if dx == -1:
        return (0.5 - u * 1.022, v, z)
    if dy == 1:
        return (v, 0.5 - u * 1.022, z)
    return (v, -0.5 + u * 1.022, z)


def ramp_pitch_euler(dx, dy):
    a = math.atan2(kit.PLATEAU_Z, 1.0)
    if dx == 1:
        return (0.0, -a, 0.0)
    if dx == -1:
        return (0.0, a, 0.0)
    if dy == 1:
        return (-a, 0.0, 0.0)
    return (a, 0.0, 0.0)


def render_ramp(key, dx, dy):
    log_w, log_h, origin_x, origin_y = 108, 96, 54, 54
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    M = kit.mats()

    bm = bmesh.new()
    segs = 8
    lt, rt, lb, rb = [], [], [], []
    for i in range(segs + 1):
        u = i / segs
        plt = ramp_xyz(u, -0.45, 0.002, dx, dy)
        prt = ramp_xyz(u, 0.45, 0.002, dx, dy)
        lt.append(bm.verts.new(plt))
        rt.append(bm.verts.new(prt))
        lb.append(bm.verts.new((plt[0], plt[1], 0.0)))
        rb.append(bm.verts.new((prt[0], prt[1], 0.0)))
    for i in range(segs):
        bm.faces.new((lt[i], rt[i], rt[i + 1], lt[i + 1])).material_index = 0
        bm.faces.new((lb[i], lb[i + 1], lt[i + 1], lt[i])).material_index = 1
        bm.faces.new((rb[i], rt[i], rt[i + 1], rb[i + 1])).material_index = 1
    bm.faces.new((lb[segs], rb[segs], rt[segs], lt[segs])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    wedge = kit.mesh_obj("RampWedge", bm, M["dirt"])
    wedge.data.materials.append(M["rock"])

    pitch = ramp_pitch_euler(dx, dy)
    # 7 low-profile concrete traction sleepers
    for idx in range(7):
        u = 0.10 + idx * 0.132
        p = ramp_xyz(u, 0.0, 0.009, dx, dy)
        sx = 0.068 if dx != 0 else 0.72
        sy = 0.72 if dx != 0 else 0.068
        kit.box(f"Cleat_{idx}", (sx, sy, 0.018), p, rot=pitch, mat=M["concrete"], bevel=0.006, segs=2)

    # Timber / concrete retaining curbs along lateral ramp sides
    for side_v in (-0.435, 0.435):
        p = ramp_xyz(0.50, side_v, 0.022, dx, dy)
        sx = 1.00 if dx != 0 else 0.095
        sy = 0.095 if dx != 0 else 1.00
        kit.box(f"Curb_{side_v}", (sx, sy, 0.052), p, rot=pitch, mat=M["concrete"], bevel=0.010, segs=2)

    # Low talus footing stones along outer ramp curbs so ramp joins plateau cliffs smoothly
    rng_r = random.Random(3100 + dx * 17 + dy * 31)
    for side_v in (-0.525, 0.525):
        for idx, u in enumerate((0.26, 0.54, 0.80)):
            p = ramp_xyz(u, side_v, 0.0, dx, dy)
            hh = max(0.05, p[2] * 0.72 + 0.04)
            sz = (0.19, 0.14, hh) if dx != 0 else (0.14, 0.19, hh)
            rk = add_faceted_rock(f"RampFoot_{side_v}_{idx}", sz, rng_r.randrange(10000), M["rock"], cuts=7, cut_d=0.66)
            rk.location = (p[0], p[1], hh * 0.32)
            rk.rotation_euler = (0.0, 0.0, rng_r.uniform(-0.4, 0.4))

    add_shadow_plane(-0.10 * dx, 0.10 * dy, 1.35 if dx == 0 else 1.15, 1.35 if dy == 0 else 1.15, z=0.0)
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def scale_place(objs, scale_xyz=(1, 1, 1), loc=(0, 0, 0), rot_deg=0.0):
    M_rot = Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    M_loc = Matrix.Translation(loc)
    M_scl = Matrix.Diagonal((scale_xyz[0], scale_xyz[1], scale_xyz[2], 1.0))
    M = M_loc @ M_rot @ M_scl
    for o in objs:
        o.matrix_basis = M @ o.matrix_basis
    return objs


def add_sandbag_pillow(size_xyz, loc, rot_z, mat):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    sx, sy, sz = size_xyz
    for v in bm.verts:
        r = math.hypot(v.co.x * 2.0, v.co.y * 2.0)
        dome = max(0.72, 1.0 - 0.15 * (r ** 1.4))
        v.co.x *= sx
        v.co.y *= sy * (1.0 - 0.07 * math.cos(v.co.x * math.pi * 2.0))
        v.co.z *= sz * (dome if v.co.z > 0 else 0.85)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = kit.mesh_obj("ObstacleSandbag", bm, mat, smooth=True)
    o.location = loc
    o.rotation_euler = (0, 0, math.radians(rot_z))
    return o


def render_low_obstacle(idx):
    log_w, log_h, origin_x, origin_y = 128, 116, 64, 78
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    M = kit.mats()
    M["sandbag"] = kit.cached("sandbag_tan", lambda: kit.mat_concrete("concrete_warm"))
    rng = random.Random(3000 + idx * 41)

    kit.dirt_skirt(M, [Vector((0.0, 0.0, 0.0))], 0.46, 30 + idx, "ObsSkirt")

    if idx == 0:
        # Wrecked Teal Sedan
        objs = kit.prop_wrecked_car(M, seed=11)
        scale_place(objs, (0.76, 0.80, 0.82), (0.0, 0.0, 0.0), rot_deg=-24)
    elif idx == 1:
        # Wrecked Olive Pickup Truck with fuel drums in bed
        cab = kit.box("PickupCab", (0.36, 0.40, 0.24), (0.14, 0.0, 0.17), mat=M["metal_olive"], bevel=0.03, segs=3)
        hood = kit.box("PickupHood", (0.24, 0.39, 0.14), (0.38, 0.0, 0.12), mat=M["metal_olive"], bevel=0.025, segs=2)
        bed = kit.box("PickupBed", (0.42, 0.41, 0.11), (-0.23, 0.0, 0.11), mat=M["metal_olive"], bevel=0.015, segs=2)
        win = kit.box("PickupGlass", (0.28, 0.36, 0.10), (0.14, 0.0, 0.24), mat=M["glass"], bevel=0.015, segs=2, taper_top=(0.82, 0.88))
        d1 = kit.cyl("BedDrum1", 0.065, 0.16, (-0.18, -0.07, 0.20), (0.08, 0.04, 0), M["metal_red"], 12)
        d2 = kit.cyl("BedDrum2", 0.065, 0.16, (-0.30, 0.08, 0.19), (-0.1, 0.1, 0), M["steel"], 12)
        objs = [cab, hood, bed, win, d1, d2]
        for sx in (-0.26, 0.30):
            for sy in (-0.19, 0.19):
                if (sx, sy) != (0.30, 0.19):
                    objs.append(kit.cyl("PUWheel", 0.068, 0.052, (sx, sy, 0.068), (math.pi / 2, 0, 0), M["rubber"], 14))
        scale_place(objs, (0.92, 0.92, 0.95), (0.0, 0.0, 0.0), rot_deg=64)
    elif idx == 2:
        # Broken Concrete Jersey Barriers + Sandbags + Rubble
        b1 = kit.prop_jersey_barrier(M, seed=21, length=0.68)
        scale_place(b1, (1, 1, 1.05), (-0.06, -0.10, 0.0), rot_deg=22)
        b2 = kit.prop_jersey_barrier(M, seed=22, length=0.52)
        scale_place(b2, (1, 1, 1.05), (0.16, 0.18, 0.0), rot_deg=-48)
        for sx, sy, sz, rz in ((-0.16, 0.15, 0.04, 15), (-0.02, 0.18, 0.04, -12), (-0.10, 0.16, 0.10, 5)):
            add_sandbag_pillow((0.20, 0.15, 0.08), (sx, sy, sz), rz, M["sandbag"])
    elif idx == 3:
        # Abandoned Rust-Red Hatchback rotated + loose wheel
        objs = kit.prop_wrecked_car(M, seed=44)
        for o in objs:
            if "Body" in o.name or "Roof" in o.name or "Pillar" in o.name:
                o.data.materials[0] = M["metal_red"]
        scale_place(objs, (0.74, 0.78, 0.80), (-0.03, 0.02, 0.0), rot_deg=142)
        kit.cyl("LooseTire", 0.065, 0.05, (0.28, -0.24, 0.025), (0.0, 0.08, 0.0), M["rubber"], 14)
    elif idx == 4:
        # Industrial Steel Dumpster + Wooden Crates
        dump = kit.box("DumpsterBody", (0.58, 0.42, 0.30), (-0.06, 0.04, 0.16), mat=M["metal_olive"], bevel=0.015, segs=2, taper_top=(1.08, 1.06))
        lid = kit.box("DumpsterLid", (0.60, 0.44, 0.035), (-0.06, 0.04, 0.325), rot=(0.14, 0.0, 0.0), mat=M["rubber"], bevel=0.008, segs=2)
        c1 = kit.box("Crate1", (0.22, 0.22, 0.20), (0.24, -0.18, 0.10), rot=(0, 0, 0.4), mat=M["wood"], bevel=0.01, segs=2)
        c2 = kit.box("Crate2", (0.16, 0.16, 0.14), (0.22, 0.18, 0.07), rot=(0, 0, -0.3), mat=M["wood"], bevel=0.008, segs=2)
        scale_place([dump, lid, c1, c2], (1.0, 1.0, 1.0), (0, 0, 0), rot_deg=-16)
    else:
        # Collapsed Road Concrete Slab + Fuel Drums
        slab = kit.box("CollapsedSlab", (0.66, 0.48, 0.09), (-0.04, 0.0, 0.06), rot=(0.16, -0.12, 0.35), mat=M["concrete"], bevel=0.016, segs=2)
        kit.cyl("Bar1", 0.075, 0.22, (0.20, 0.16, 0.11), (0.04, -0.05, 0), M["metal_red"], 14)
        kit.cyl("Bar2", 0.075, 0.22, (-0.18, -0.22, 0.075), (math.pi / 2, 0, 0.7), M["steel"], 14)
        kit.cyl("Bar3", 0.075, 0.22, (0.06, -0.20, 0.11), (0, 0, 0), M["metal_olive"], 14)
        for k in range(3):
            kit.cyl(f"Rebar_{k}", 0.008, 0.22, (0.20, -0.05 + k * 0.07, 0.12), (0, math.pi / 2 - 0.15, 0.35), M["steel"], 6)

    pebs = kit.pebble_meshes(M["rock"], 3, 50 + idx)
    pts = [(rng.uniform(-0.36, 0.36), rng.uniform(-0.36, 0.36), 0.0) for _ in range(8)]
    kit.scatter_instances(pebs, pts, "ObsGrav", rng, (0.03, 0.055), 0.35, 0.55)
    add_shadow_plane(0.0, 0.0, 3.0, 3.0, z=0.0)

    key = f"obs_low_v{idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_tall_obstacle(idx):
    log_w, log_h, origin_x, origin_y = 136, 144, 68, 96
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    M = kit.mats()
    rng = random.Random(4000 + idx * 53)

    kit.dirt_skirt(M, [Vector((0.0, 0.0, 0.0))], 0.48, 40 + idx, "TallSkirt")

    if idx == 0:
        # Rust-Red Shipping Container (compact 1-tile fit)
        objs = kit.prop_container(M, seed=1, length=1.22)
        scale_place(objs, (0.72, 0.86, 0.92), (0.0, 0.0, 0.0), rot_deg=-8)
    elif idx == 1:
        # Military Olive Shipping Container rotated perpendicular + crate
        objs = kit.prop_container(M, seed=2, length=1.22)
        for o in objs:
            if o.data.materials and o.data.materials[0] == M["metal_red"]:
                o.data.materials[0] = M["metal_olive"]
        scale_place(objs, (0.72, 0.86, 0.92), (-0.04, 0.0, 0.0), rot_deg=86)
        kit.box("SideCrate", (0.20, 0.20, 0.18), (0.30, -0.24, 0.09), rot=(0, 0, 0.3), mat=M["wood"], bevel=0.01, segs=2)
    elif idx == 2:
        # Stalled Cargo Box Truck Wreck
        cargo = kit.box("TruckBox", (0.58, 0.44, 0.42), (-0.12, 0.0, 0.29), mat=M["steel"], bevel=0.018, segs=2)
        cab = kit.box("TruckCab", (0.26, 0.40, 0.30), (0.30, 0.0, 0.22), mat=M["metal_red"], bevel=0.025, segs=3, taper_top=(0.88, 0.94))
        glass = kit.box("TruckGlass", (0.06, 0.36, 0.12), (0.41, 0.0, 0.28), mat=M["glass"], bevel=0.008, segs=1)
        chassis = kit.box("TruckChassis", (0.78, 0.34, 0.06), (0.05, 0.0, 0.07), mat=M["iron"], bevel=0.008, segs=1)
        objs = [cargo, cab, glass, chassis]
        for sx in (-0.30, 0.02, 0.32):
            for sy in (-0.21, 0.21):
                objs.append(kit.cyl("TruckWheel", 0.078, 0.055, (sx, sy, 0.078), (math.pi / 2, 0, 0), M["rubber"], 14))
        scale_place(objs, (0.94, 0.94, 0.96), (0.0, 0.0, 0.0), rot_deg=28)
    elif idx == 3:
        # Rusted Industrial Fuel Storage Tank / Silo on Concrete Cradles
        tank = kit.cyl("FuelTank", 0.24, 0.72, (0.0, 0.0, 0.34), (0.0, math.pi * 0.5, 0.25), M["steel"], verts=20, bevel=0.02)
        band1 = kit.cyl("TankBand1", 0.248, 0.04, (-0.16, -0.04, 0.34), (0.0, math.pi * 0.5, 0.25), M["metal_red"], verts=20)
        band2 = kit.cyl("TankBand2", 0.248, 0.04, (0.16, 0.04, 0.34), (0.0, math.pi * 0.5, 0.25), M["metal_red"], verts=20)
        c1 = kit.box("Cradle1", (0.14, 0.42, 0.20), (-0.18, -0.04, 0.10), rot=(0, 0, 0.25), mat=M["concrete"], bevel=0.012, segs=2)
        c2 = kit.box("Cradle2", (0.14, 0.42, 0.20), (0.18, 0.04, 0.10), rot=(0, 0, 0.25), mat=M["concrete"], bevel=0.012, segs=2)
        pipe = kit.cyl("VentPipe", 0.025, 0.24, (0.0, 0.0, 0.64), (0, 0, 0), M["metal_olive"], 10)
    elif idx == 4:
        # Slanted Corrugated Steel Utility Shed / Guardhouse + Drums
        shed = kit.box("UtilityShed", (0.56, 0.50, 0.46), (-0.03, 0.02, 0.23), mat=M["metal_car"], bevel=0.016, segs=2)
        roof = kit.box("ShedRoof", (0.62, 0.56, 0.04), (-0.03, 0.02, 0.48), mat=M["steel"], bevel=0.01, segs=2)
        hvac = kit.box("ShedHvac", (0.20, 0.18, 0.11), (-0.10, -0.04, 0.55), mat=M["steel"], bevel=0.008, segs=2)
        door = kit.box("ShedDoor", (0.03, 0.22, 0.34), (0.25, 0.02, 0.17), mat=M["iron"], bevel=0.004, segs=1)
        d1 = kit.cyl("ShedDrum", 0.075, 0.22, (0.28, -0.26, 0.11), (0, 0, 0), M["metal_red"], 14)
        scale_place([shed, roof, hvac, door, d1], (1, 1, 1), (0, 0, 0), rot_deg=-14)
    else:
        # Collapsed Concrete Overpass Pier + Steel Transformer Box
        pier = kit.box("BridgePier", (0.44, 0.38, 0.64), (-0.06, 0.04, 0.31), rot=(0.06, -0.08, 0.28), mat=M["concrete"], bevel=0.024, segs=2, taper_top=(0.86, 0.86))
        cap = kit.box("PierCap", (0.56, 0.46, 0.14), (-0.09, 0.04, 0.64), rot=(0.06, -0.08, 0.28), mat=M["concrete"], bevel=0.018, segs=2)
        tbox = kit.box("TransBox", (0.28, 0.24, 0.32), (0.24, -0.20, 0.16), rot=(0, 0, -0.2), mat=M["steel"], bevel=0.012, segs=2)
        for ri in range(4):
            kit.cyl(f"PierRebar_{ri}", 0.010, 0.22, (-0.14 + ri * 0.06, 0.04, 0.76), (0.15, 0.12, 0), M["metal_red"], 6)

    pebs = kit.pebble_meshes(M["rock"], 4, 70 + idx)
    pts = [(rng.uniform(-0.38, 0.38), rng.uniform(-0.38, 0.38), 0.0) for _ in range(10)]
    kit.scatter_instances(pebs, pts, "TallGrav", rng, (0.032, 0.062), 0.35, 0.55)
    add_shadow_plane(0.0, 0.0, 3.2, 3.2, z=0.0)

    key = f"obs_tall_v{idx}"
    out_path = os.path.join(OUT_DIR, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": ASSET_REL + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = {}

    for mask in range(15):
        print(f"[ModularTerrain] Rendering plateau_m{mask}...", flush=True)
        manifest[f"plateau_m{mask}"] = render_plateau(f"plateau_m{mask}", mask, variant=0)
    for vi in range(3):
        print(f"[ModularTerrain] Rendering plateau_m15_v{vi}...", flush=True)
        manifest[f"plateau_m15_v{vi}"] = render_plateau(f"plateau_m15_v{vi}", 15, variant=vi)

    for key, dx, dy in (("ramp_e", 1, 0), ("ramp_w", -1, 0), ("ramp_s", 0, 1), ("ramp_n", 0, -1)):
        print(f"[ModularTerrain] Rendering {key}...", flush=True)
        manifest[key] = render_ramp(key, dx, dy)

    for vi in range(6):
        print(f"[ModularTerrain] Rendering obs_low_v{vi}...", flush=True)
        manifest[f"obs_low_v{vi}"] = render_low_obstacle(vi)

    for vi in range(6):
        print(f"[ModularTerrain] Rendering obs_tall_v{vi}...", flush=True)
        manifest[f"obs_tall_v{vi}"] = render_tall_obstacle(vi)

    js_out = (
        "window.ZS = window.ZS || {};\n"
        "ZS.MINIATURE_PILOT_TERRAIN = "
        + json.dumps(manifest, indent=2, ensure_ascii=False)
        + ";\n"
    )
    with open(JS_OUT, "w", encoding="utf-8") as f:
        f.write(js_out)
    print(f"[ModularTerrain] Wrote {len(manifest)} sprites -> {JS_OUT}", flush=True)


if __name__ == "__main__":
    main()
