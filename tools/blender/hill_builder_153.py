"""High-detail #153 Modular Hill Plateau (18 sprites) & Natural Earth Ramp (4 sprites) builder.

Faithful to share/design/terrain/terrain_hill_concept.jpg:
  - Calm sun-baked sandy-taupe tabletop (exact kit.PLATEAU_Z height) with rounded shoulders & smooth slopes.
  - Zero jagged boundary tiles: z-based foot alpha fade + wide alpha-feathered olive-moss grass toe skirts.
  - Prominent multi-tiered tabular sedimentary strata rock ledges + fine scree pebbles + olive grass tufts.
  - Natural compacted-earth ramp with sunken trail dish, flanking strata cheeks & sandy alluvial fan apron.
  - Seamlessly tiled across all N/E/S/W neighbor combinations with 0 cyan pixels and maxEdgeGeoAlpha === 0.
  - Canvas: 124x108 logical px (496x432 native 4x WebP, origin 62,58).
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

import miniature_kit as kit
import battery_builder_153 as shared
import wall_builder_153 as wall_kit


Z_TOP = kit.PLATEAU_Z  # ~0.240146 BU (10 screen px)
RIM_IN = 0.045         # flat tabletop extends to +-0.455 on exposed sides
SKIRT_OUT = 0.255      # earth slope reaches +-0.755 on exposed sides
CONN_PAD = 0.024       # slight overlap pad on connected edges
SLOPE_SPAN = RIM_IN + SKIRT_OUT  # 0.300


def build_hill_materials(prefix="Hill"):
    mats = {}

    # 1. Calm sun-baked taupe hill earth w/ z-feathered foot alpha (eliminates any sawtooth perimeter!)
    m, nb, bsdf = kit.new_material(f"{prefix}_EarthBody")
    co = nb.coord("Object")
    _, _, cz = nb.sep(co)

    # Low-contrast fine soil grain so tabletop reads clean & seamless across assembled tiles
    grain1 = nb.mr(nb.noise(co, 8.5, 2.2, 0.50), 0.34, 0.66)
    grain2 = nb.mr(nb.noise(co, 20.0, 2.0, 0.50), 0.42, 0.72, 0.0, 0.24)
    taupe = nb.mix(grain1, kit.hex_lin("#8B7D69"), kit.hex_lin("#998B75"))
    taupe = nb.mix(grain2, taupe, kit.hex_lin("#A1937C"))

    # Subtle scree/grit speckle on slopes only
    speck = nb.mr(nb.voronoi(co, 32.0, "F1"), 0.08, 0.16, 1.0, 0.0)
    slope_mask = nb.mr(cz, 0.020, Z_TOP * 0.85, 1.0, 0.0, smooth=True)
    taupe = nb.mix(nb.math("MULTIPLY", speck, nb.math("MULTIPLY", slope_mask, 0.28)), taupe, kit.hex_lin("#746858"))

    # Smooth transition to olive-sage grass-soil near base foot (z < 0.055)
    toe_band = nb.mr(cz, 0.004, 0.060, 1.0, 0.0, smooth=True)
    grass_noise = nb.mr(nb.noise(co, 6.5, 2.0), 0.32, 0.72, 0.42, 1.0)
    toe_fac = nb.math("MULTIPLY", toe_band, grass_noise)
    olive_earth = nb.mix(nb.mr(nb.noise(co, 8.0, 2.0), 0.3, 0.7), kit.hex_lin("#757750"), kit.hex_lin("#8C8B61"))
    col = nb.mix(toe_fac, taupe, olive_earth)

    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.94)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.18)

    # Smooth z-fade alpha right at ground contact (z = 0..0.018) so exposed toes melt seamlessly into ground.webp
    foot_alpha = nb.mr(cz, 0.0015, 0.018, 0.0, 1.0, clamp=True, smooth=True)
    nb.links.new(foot_alpha, bsdf.inputs["Alpha"])

    nrm = nb.bump(nb.noise(co, 12.0, 2.0), 0.06, 0.006)
    nrm = nb.bump(nb.math("MULTIPLY", speck, slope_mask), 0.16, 0.007, normal=nrm)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["earth"] = m

    # 2. Wide alpha-feathered olive-moss grass toe skirt (UV.x = 1 inner -> 0 outer)
    m_sk, nb, bsdf = kit.new_material(f"{prefix}_ToeSkirt")
    co = nb.coord("Object")
    uv_x, _, _ = nb.sep(nb.coord("UV"))
    n_soft = nb.noise(co, 4.8, 2.2, 0.55)
    moss = nb.mix(nb.mr(nb.noise(co, 6.0, 2.0), 0.30, 0.70), kit.hex_lin("#72754E"), kit.hex_lin("#8C8B61"))
    moss = nb.mix(nb.mr(nb.noise(co, 3.6, 2.0), 0.56, 0.78, 0.0, 0.42), moss, kit.hex_lin("#94866E"))
    nb.links.new(moss, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.95)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.15)
    alpha_mod = nb.math("ADD", uv_x, nb.math("MULTIPLY", nb.math("SUBTRACT", n_soft, 0.5), 0.28))
    alpha_ramp = nb.mr(alpha_mod, 0.10, 0.85, 0.0, 0.86, clamp=True, smooth=True)
    outer_guard = nb.mr(uv_x, 0.02, 0.16, 0.0, 1.0, clamp=True, smooth=True)
    nb.links.new(nb.math("MULTIPLY", alpha_ramp, outer_guard), bsdf.inputs["Alpha"])
    mats["toe_skirt"] = m_sk

    # 3. Alpha-feathered sandy-taupe alluvial fan apron for ramp foot
    m_ap, nb, bsdf = kit.new_material(f"{prefix}_AlluvialApron")
    co = nb.coord("Object")
    uv_x, _, _ = nb.sep(nb.coord("UV"))
    n_soft = nb.noise(co, 5.2, 2.2, 0.50)
    sand = nb.mix(nb.mr(nb.noise(co, 5.8, 2.0), 0.32, 0.68), kit.hex_lin("#8F826D"), kit.hex_lin("#A79981"))
    nb.links.new(sand, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.94)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.18)
    a_mod = nb.math("ADD", uv_x, nb.math("MULTIPLY", nb.math("SUBTRACT", n_soft, 0.5), 0.24))
    a_ramp = nb.mr(a_mod, 0.08, 0.84, 0.0, 0.90, clamp=True, smooth=True)
    o_guard = nb.mr(uv_x, 0.02, 0.16, 0.0, 1.0, clamp=True, smooth=True)
    nb.links.new(nb.math("MULTIPLY", a_ramp, o_guard), bsdf.inputs["Alpha"])
    mats["alluvial"] = m_ap

    # 4. Crisp Sedimentary Strata Rock Ledges (warm limestone grey, horizontal layering)
    m_rk, nb, bsdf = kit.new_material(f"{prefix}_StrataRock")
    co = nb.coord("Object")
    strata = nb.noise(nb.vmath("MULTIPLY", co, (0.6, 0.6, 11.0)), 1.5, 2.0)
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.2), 0.30, 0.70), kit.hex_lin("#79736B"), kit.hex_lin("#938C81"))
    base = nb.mix(nb.mr(strata, 0.45, 0.72, 0.0, 0.42), base, kit.hex_lin("#A49D90"))
    edge = nb.mr(nb.geom("Pointiness"), 0.520, 0.605, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#C4BCB0"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.40, 0.0), base, kit.hex_lin("#38342F"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.86)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.26)
    nrm = nb.bump(strata, 0.16, 0.010)
    nrm = nb.bump(nb.noise(co, 10.0, 2.0), 0.07, 0.006, normal=nrm)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["strata_rock"] = m_rk

    # 5. Muted Olive-Ochre Dry Grass Tufts
    m_gr, nb, bsdf = kit.new_material(f"{prefix}_DryGrass")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 8.0, 2.0), 0.25, 0.75), kit.hex_lin("#585D3E"), kit.hex_lin("#767B52"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.92)
    mats["grass"] = m_gr

    return mats


def _shadow_plane(cx=0.0, cy=0.0, sx=1.0, sy=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(cx, cy, 0.0))
    pl = bpy.context.active_object
    pl.scale = (sx, sy, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    pl.is_shadow_catcher = True
    return pl


def _plateau_t(x, y, conn_mask):
    """Normalized radial distance across the hill rim: 0 on flat top -> 1 at earth foot."""
    t_n = 0.0 if (conn_mask & 1) else max(0.0, (y - (0.5 - RIM_IN)) / SLOPE_SPAN)
    t_e = 0.0 if (conn_mask & 2) else max(0.0, (x - (0.5 - RIM_IN)) / SLOPE_SPAN)
    t_s = 0.0 if (conn_mask & 4) else max(0.0, ((-0.5 + RIM_IN) - y) / SLOPE_SPAN)
    t_w = 0.0 if (conn_mask & 8) else max(0.0, ((-0.5 + RIM_IN) - x) / SLOPE_SPAN)
    return math.hypot(max(t_e, t_w), max(t_n, t_s))


def _seam_damp(x, y, conn_mask):
    """Damps micro-erosion smoothly to 0 near every connected edge +-0.5 so neighbors weld cleanly."""
    d = 1.0
    if conn_mask & 1:
        d *= max(0.0, min(1.0, (0.44 - y) / 0.14))
    if conn_mask & 2:
        d *= max(0.0, min(1.0, (0.44 - x) / 0.14))
    if conn_mask & 4:
        d *= max(0.0, min(1.0, (y + 0.44) / 0.14))
    if conn_mask & 8:
        d *= max(0.0, min(1.0, (x + 0.44) / 0.14))
    return d


def _build_plateau_hill_mesh(conn_mask, mats):
    """Full smooth hill grid (zero dropped sawtooth quads!) + feathered olive-grass toe skirt."""
    x_min = -0.5 - (CONN_PAD if (conn_mask & 8) else SKIRT_OUT)
    x_max = 0.5 + (CONN_PAD if (conn_mask & 2) else SKIRT_OUT)
    y_min = -0.5 - (CONN_PAD if (conn_mask & 4) else SKIRT_OUT)
    y_max = 0.5 + (CONN_PAD if (conn_mask & 1) else SKIRT_OUT)

    nx, ny = 42, 42
    bm = bmesh.new()
    grid_v = []

    for iy in range(ny + 1):
        y = y_min + (y_max - y_min) * (iy / ny)
        row_v = []
        for ix in range(nx + 1):
            x = x_min + (x_max - x_min) * (ix / nx)
            t = min(1.0, _plateau_t(x, y, conn_mask))
            s = 1.0 - (3.0 * t * t - 2.0 * t * t * t)
            z = Z_TOP * s
            if 0.12 < t < 0.90:
                sd = _seam_damp(x, y, conn_mask)
                rill = 0.007 * math.sin(x * 10.5 + y * 6.8) * math.cos(x * 5.9 - y * 10.2) * math.sin(math.pi * t)
                z = max(0.0, z + rill * sd)
            row_v.append(bm.verts.new((x, y, z)))
        grid_v.append(row_v)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((grid_v[iy][ix], grid_v[iy][ix + 1], grid_v[iy + 1][ix + 1], grid_v[iy + 1][ix]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    hill_obj = kit.mesh_obj("HillEarth", bm, mats["earth"], smooth=True)

    # Wide feathered olive-grass toe skirt around exposed perimeter
    if conn_mask != 15:
        sx0 = -0.5 if (conn_mask & 8) else (-0.5 - SKIRT_OUT - 0.12)
        sx1 = 0.5 if (conn_mask & 2) else (0.5 + SKIRT_OUT + 0.12)
        sy0 = -0.5 if (conn_mask & 4) else (-0.5 - SKIRT_OUT - 0.12)
        sy1 = 0.5 if (conn_mask & 1) else (0.5 + SKIRT_OUT + 0.12)

        bm_sk = bmesh.new()
        uv_layer = bm_sk.loops.layers.uv.new("UVMap")
        sk_v, sk_uv = [], []
        snx, sny = 42, 42
        for iy in range(sny + 1):
            y = sy0 + (sy1 - sy0) * (iy / sny)
            rv, ru = [], []
            for ix in range(snx + 1):
                x = sx0 + (sx1 - sx0) * (ix / snx)
                t = _plateau_t(x, y, conn_mask)
                # Map t in [0.76 .. 1.38] -> UV.x in [1.0 .. 0.0]
                u = max(0.0, min(1.0, (1.38 - t) / 0.62))
                rv.append(bm_sk.verts.new((x, y, 0.002)))
                ru.append((t, u))
            sk_v.append(rv)
            sk_uv.append(ru)

        for iy in range(sny):
            for ix in range(snx):
                f = bm_sk.faces.new((sk_v[iy][ix], sk_v[iy][ix + 1], sk_v[iy + 1][ix + 1], sk_v[iy + 1][ix]))
                us = (sk_uv[iy][ix][1], sk_uv[iy][ix + 1][1], sk_uv[iy + 1][ix + 1][1], sk_uv[iy + 1][ix][1])
                for loop, u_val in zip(f.loops, us):
                    loop[uv_layer].uv = (u_val, 0.5)

        bmesh.ops.recalc_face_normals(bm_sk, faces=bm_sk.faces[:])
        kit.mesh_obj("HillToeSkirt", bm_sk, mats["toe_skirt"], smooth=True)

    return hill_obj


def _faceted_slab(name, size_xyz, seed, mat):
    """Convex planar-clipped stratified sedimentary boulder slab (zero boxiness, zero self-intersection)."""
    l_t, d_t, h_t = size_xyz
    rng = random.Random(seed)
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=3, diameter=1.0)
    planes = [
        (Vector((0.0, 0.0, 1.0)), rng.uniform(0.54, 0.64)),
        (Vector((0.0, 0.0, -1.0)), rng.uniform(0.58, 0.68)),
        (Vector((0.0, -1.0, 0.28)).normalized(), rng.uniform(0.64, 0.74)),
        (Vector((0.0, 1.0, 0.22)).normalized(), rng.uniform(0.68, 0.78)),
        (Vector((1.0, -0.35, 0.25)).normalized(), rng.uniform(0.64, 0.76)),
        (Vector((-1.0, -0.30, 0.25)).normalized(), rng.uniform(0.64, 0.76)),
    ]
    for _ in range(5):
        th = rng.uniform(0.0, math.tau)
        ph = rng.uniform(-0.20, 0.55)
        n = Vector((math.cos(th) * math.cos(ph), math.sin(th) * math.cos(ph), math.sin(ph))).normalized()
        planes.append((n, rng.uniform(0.66, 0.80)))
    for v in bm.verts:
        p = v.co.copy()
        for n, d in planes:
            dd = p.dot(n) - d
            if dd > 0.0:
                p -= n * dd
        v.co = Vector((p.x * l_t * 0.56, p.y * d_t * 0.56, p.z * h_t * 0.72))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return kit.mesh_obj(name, bm, mat, smooth=False)


def add_strata_outcrop(name, center_xy, z_base, yaw_rad, length, depth, height, tiers, rng, mat):
    """Builds bold stepped horizontal sedimentary strata rock ledges protruding cleanly from slopes."""
    cx, cy = center_xy
    out_objs = []
    cur_z = z_base
    tier_h = height / max(1, tiers)
    for ti in range(tiers):
        frac = 1.0 - ti * 0.16
        l_t = length * frac * rng.uniform(0.92, 1.08)
        d_t = depth * frac * rng.uniform(0.90, 1.08)
        h_t = tier_h * rng.uniform(0.92, 1.12)

        inward = ti * depth * 0.18
        slab_loc = (
            cx - math.sin(yaw_rad) * inward + rng.uniform(-0.02, 0.02),
            cy + math.cos(yaw_rad) * inward + rng.uniform(-0.02, 0.02),
            cur_z + h_t * 0.42,
        )
        obj = _faceted_slab(f"{name}_T{ti}", (l_t, d_t, h_t), rng.randrange(100000), mat)
        obj.location = slab_loc
        obj.rotation_euler = (rng.uniform(-0.04, 0.04), rng.uniform(-0.05, 0.05), yaw_rad + rng.uniform(-0.12, 0.12))
        out_objs.append(obj)
        cur_z += h_t * 0.72
    return out_objs


def _scatter_hill_details(rock_pts, tuft_pts, tag, rng, mats):
    if rock_pts:
        pebs = kit.pebble_meshes(mats["strata_rock"], 4, rng.randrange(10000))
        kit.scatter_instances(pebs, rock_pts, f"Scree_{tag}", rng, (0.022, 0.048), 0.35, 0.60)
    if tuft_pts:
        tufts = kit.grass_tuft_meshes(mats["grass"], 3, rng.randrange(10000))
        kit.scatter_instances(tufts, tuft_pts, f"Tuft_{tag}", rng, (0.042, 0.072), 0.10, 0.85)


def render_plateau_concept(key, conn_mask, variant, setup_sprite_scene, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 108, 62, 58
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_hill_materials("H")

    _build_plateau_hill_mesh(conn_mask, mats)
    rng = random.Random(3100 + conn_mask * 41 + variant * 97)

    scree_pts = []
    tuft_pts = []

    # 1. Prominent corner strata ledges seated outside rounded earth shoulder (zero bowtie pinch)
    if not (conn_mask & 4) and not (conn_mask & 2):  # SE front-center hero corner
        add_strata_outcrop("Rock_SE_A", (0.54, -0.44), 0.008, math.radians(62.0), 0.34, 0.22, Z_TOP * 0.78, 2, rng, mats["strata_rock"])
        add_strata_outcrop("Rock_SE_B", (0.44, -0.54), 0.008, math.radians(24.0), 0.34, 0.22, Z_TOP * 0.72, 2, rng, mats["strata_rock"])
        scree_pts += [(0.54 + rng.uniform(-0.20, 0.20), -0.60 + rng.uniform(-0.10, 0.10), 0.0) for _ in range(6)]
        tuft_pts += [(0.62 + rng.uniform(-0.12, 0.12), -0.60 + rng.uniform(-0.12, 0.12), 0.0) for _ in range(4)]
    if not (conn_mask & 4) and not (conn_mask & 8):  # SW front-left corner
        add_strata_outcrop("Rock_SW", (-0.52, -0.52), 0.008, math.radians(-45.0), 0.40, 0.24, Z_TOP * 0.76, 2, rng, mats["strata_rock"])
        scree_pts += [(-0.56 + rng.uniform(-0.14, 0.14), -0.58 + rng.uniform(-0.10, 0.10), 0.0) for _ in range(5)]
        tuft_pts += [(-0.62 + rng.uniform(-0.10, 0.10), -0.58 + rng.uniform(-0.10, 0.10), 0.0) for _ in range(3)]
    if not (conn_mask & 1) and not (conn_mask & 2):  # NE back-right corner
        add_strata_outcrop("Rock_NE", (0.52, 0.52), 0.008, math.radians(-45.0), 0.36, 0.22, Z_TOP * 0.70, 2, rng, mats["strata_rock"])
        scree_pts += [(0.58 + rng.uniform(-0.10, 0.10), 0.54 + rng.uniform(-0.10, 0.10), 0.0) for _ in range(3)]
        tuft_pts += [(0.64 + rng.uniform(-0.10, 0.10), 0.58 + rng.uniform(-0.10, 0.10), 0.0) for _ in range(2)]
    if not (conn_mask & 1) and not (conn_mask & 8):  # NW back corner
        add_strata_outcrop("Rock_NW", (-0.52, 0.52), 0.010, math.radians(45.0), 0.34, 0.19, Z_TOP * 0.64, 1, rng, mats["strata_rock"])

    # 2. Straight/T flank rock outcrops placed proudly on the slope (never crossing connected seams)
    if not (conn_mask & 4) and ((conn_mask & 2) or (conn_mask & 8)):  # Exposed South slope
        sx_off = -0.10 if (conn_mask & 2) and not (conn_mask & 8) else (0.10 if (conn_mask & 8) and not (conn_mask & 2) else 0.04)
        add_strata_outcrop("Rock_S_Mid", (sx_off, -0.56), 0.006, 0.0, 0.48, 0.24, Z_TOP * 0.74, 2, rng, mats["strata_rock"])
        scree_pts += [(sx_off + rng.uniform(-0.26, 0.26), -0.62 + rng.uniform(-0.08, 0.08), 0.0) for _ in range(5)]
        tuft_pts += [(rng.uniform(-0.34, 0.34), -0.70 + rng.uniform(-0.05, 0.05), 0.0) for _ in range(4)]
    if not (conn_mask & 2) and ((conn_mask & 1) or (conn_mask & 4)):  # Exposed East slope
        ey_off = -0.10 if (conn_mask & 1) and not (conn_mask & 4) else (0.10 if (conn_mask & 4) and not (conn_mask & 1) else -0.04)
        add_strata_outcrop("Rock_E_Mid", (0.56, ey_off), 0.006, math.pi * 0.5, 0.44, 0.24, Z_TOP * 0.72, 2, rng, mats["strata_rock"])
        scree_pts += [(0.62 + rng.uniform(-0.08, 0.08), ey_off + rng.uniform(-0.24, 0.24), 0.0) for _ in range(5)]
        tuft_pts += [(0.70 + rng.uniform(-0.05, 0.05), rng.uniform(-0.32, 0.32), 0.0) for _ in range(4)]
    if not (conn_mask & 1) and ((conn_mask & 2) or (conn_mask & 8)):  # Exposed North rim
        nx_off = 0.0 if (conn_mask & 10) else (-0.10 if (conn_mask & 2) else 0.10)
        add_strata_outcrop("Rock_N_Rim", (nx_off, 0.56), 0.008, math.pi, 0.38, 0.18, Z_TOP * 0.62, 1, rng, mats["strata_rock"])
        tuft_pts += [(rng.uniform(-0.30, 0.30), 0.68 + rng.uniform(-0.04, 0.04), 0.0) for _ in range(3)]
    if not (conn_mask & 8) and ((conn_mask & 1) or (conn_mask & 4)):  # Exposed West slope
        wy_off = 0.0 if (conn_mask & 5) else (-0.10 if (conn_mask & 1) else 0.10)
        add_strata_outcrop("Rock_W_Rim", (-0.56, wy_off), 0.008, -math.pi * 0.5, 0.40, 0.20, Z_TOP * 0.68, 2, rng, mats["strata_rock"])
        scree_pts += [(-0.62 + rng.uniform(-0.08, 0.08), wy_off + rng.uniform(-0.20, 0.20), 0.0) for _ in range(4)]
        tuft_pts += [(-0.70 + rng.uniform(-0.04, 0.04), rng.uniform(-0.30, 0.30), 0.0) for _ in range(3)]

    if conn_mask == 15 and variant > 0:
        scree_pts += [(rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), Z_TOP) for _ in range(2)]
        tuft_pts += [(rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), Z_TOP) for _ in range(1)]

    _scatter_hill_details(scree_pts, tuft_pts, key, rng, mats)

    # Shadow catchers strictly outside sun-away edges (+X/+Y >= 0.74) so interior never gets black under-shadow
    if not (conn_mask & 2):
        _shadow_plane(0.92, 0.0, 0.36, 0.90)
    if not (conn_mask & 1):
        _shadow_plane(0.0, 0.90, 0.90, 0.34)
    if not (conn_mask & 2) and not (conn_mask & 1):
        _shadow_plane(0.92, 0.90, 0.36, 0.34)

    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def _ramp_local_to_world(u, v, z, dx, dy):
    """Maps ramp coordinates u=[0(foot)..1(uphill edge)], v=[-0.755..+0.755] to Blender XY."""
    if dx == 1:
        return (-0.5 + u, v, z)
    if dx == -1:
        return (0.5 - u, v, z)
    if dy == 1:
        return (v, 0.5 - u, z)
    return (v, -0.5 + u, z)


def _ramp_uv_z(u, v):
    uc = max(0.0, min(1.0, u))
    h_long = 0.32 * uc + 0.68 * (3.0 * uc * uc - 2.0 * uc * uc * uc)
    half_flat = 0.25 + ((0.5 - RIM_IN) - 0.25) * uc
    bank_w = 0.16 + (SLOPE_SPAN - 0.16) * uc
    tc_v = min(1.0, max(0.0, (abs(v) - half_flat) / bank_w))
    s_v = 1.0 - (3.0 * tc_v * tc_v - 2.0 * tc_v * tc_v * tc_v)
    foot_s = 1.0 if u >= 0.0 else max(0.0, 1.0 + u / 0.14)
    z = Z_TOP * h_long * s_v * foot_s
    if 0.04 < uc < 0.96 and abs(v) < 0.26:
        dish = 0.009 * math.sin(math.pi * uc) * math.cos((v / 0.26) * math.pi * 0.5)
        z = max(0.0, z - dish)
    return z


def _build_ramp_base(key, dx, dy, mats):
    """Builds shared natural compacted-earth ramp base, alluvial apron, strata cheeks & shadow catcher."""
    # Full continuous grid with zero dropped sawtooth triangles!
    nu, nv = 32, 36
    u_min, u_max = -0.14, 1.024
    v_lim = 0.5 + SKIRT_OUT
    bm = bmesh.new()
    grid_v = []
    for iu in range(nu + 1):
        u = u_min + (u_max - u_min) * (iu / nu)
        rv = []
        for iv in range(nv + 1):
            v = -v_lim + (2.0 * v_lim) * (iv / nv)
            z = _ramp_uv_z(u, v)
            rv.append(bm.verts.new(_ramp_local_to_world(u, v, z, dx, dy)))
        grid_v.append(rv)

    for iu in range(nu):
        for iv in range(nv):
            bm.faces.new((grid_v[iu][iv], grid_v[iu][iv + 1], grid_v[iu + 1][iv + 1], grid_v[iu + 1][iv]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    kit.mesh_obj("RampEarth", bm, mats["earth"], smooth=True)

    # Alpha-feathered alluvial sandy-earth fan apron at downhill foot + olive flank skirts
    bm_ap = bmesh.new()
    uv_ap = bm_ap.loops.layers.uv.new("UVMap")
    ap_v, ap_uv = [], []
    anu, anv = 18, 26
    for iu in range(anu + 1):
        u = -0.24 + 0.46 * (iu / anu)
        rv, ru = [], []
        for iv in range(anv + 1):
            v = -0.52 + 1.04 * (iv / anv)
            rx = (u - 0.02) / 0.26
            ry = v / 0.50
            r = math.hypot(rx, ry)
            u_fade = max(0.0, min(1.0, (1.0 - r) / 0.62))
            rv.append(bm_ap.verts.new(_ramp_local_to_world(u, v, 0.002, dx, dy)))
            ru.append(u_fade)
        ap_v.append(rv)
        ap_uv.append(ru)

    for iu in range(anu):
        for iv in range(anv):
            f = bm_ap.faces.new((ap_v[iu][iv], ap_v[iu][iv + 1], ap_v[iu + 1][iv + 1], ap_v[iu + 1][iv]))
            us = (ap_uv[iu][iv], ap_uv[iu][iv + 1], ap_uv[iu + 1][iv + 1], ap_uv[iu + 1][iv])
            for loop, u_val in zip(f.loops, us):
                loop[uv_ap].uv = (u_val, 0.5)
    bmesh.ops.recalc_face_normals(bm_ap, faces=bm_ap.faces[:])
    kit.mesh_obj("RampAlluvial", bm_ap, mats["alluvial"], smooth=True)

    # Flanking strata rock cheeks + scree pebbles + grass tufts along outer ramp banks
    rng = random.Random(4200 + dx * 17 + dy * 31)
    scree_pts, tuft_pts = [], []
    ramp_yaw = 0.0 if dx == 1 else math.pi if dx == -1 else (-math.pi * 0.5 if dy == 1 else math.pi * 0.5)
    for s_v in (-1.0, 1.0):
        rx, ry, _ = _ramp_local_to_world(0.70, s_v * 0.52, 0.0, dx, dy)
        add_strata_outcrop(f"RampCheek_{s_v:.0f}", (rx, ry), 0.006, ramp_yaw, 0.40, 0.19, Z_TOP * 0.66, 2, rng, mats["strata_rock"])
        for _ in range(4):
            u_p = rng.uniform(0.16, 0.84)
            v_p = s_v * rng.uniform(0.32, 0.52)
            px, py, _ = _ramp_local_to_world(u_p, v_p, 0.0, dx, dy)
            scree_pts.append((px, py, 0.004))
        for _ in range(3):
            u_t = rng.uniform(0.10, 0.72)
            v_t = s_v * rng.uniform(0.42, 0.58)
            tx_p, ty_p, _ = _ramp_local_to_world(u_t, v_t, 0.0, dx, dy)
            tuft_pts.append((tx_p, ty_p, 0.0))

    _scatter_hill_details(scree_pts, tuft_pts, key, rng, mats)

    # NO interior shadow-catcher plane under the ramp (prevents pitch-black under-lip shadows on ramp_s/ramp_n)!
    if dx == -1:
        _shadow_plane(0.0, -0.78, 0.76, 0.36)
    elif dx == 1:
        _shadow_plane(0.0, 0.78, 0.76, 0.36)
    else:
        _shadow_plane(0.78, 0.0, 0.36, 0.76)


def render_ramp_concept(key, dx, dy, setup_sprite_scene, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 108, 62, 58
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_hill_materials("R")
    _build_ramp_base(key, dx, dy, mats)

    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def _ramp_local_basis(u, dx, dy):
    """Returns orthonormal slope basis euler so X aligns along v (across ramp) and Y aligns uphill +u."""
    du = 0.02
    dz = (_ramp_uv_z(u + du, 0.0) - _ramp_uv_z(u - du, 0.0)) / (2.0 * du)
    p0 = Vector(_ramp_local_to_world(u, 0.0, 0.0, dx, dy))
    pu = Vector(_ramp_local_to_world(u + 1.0, 0.0, 0.0, dx, dy))
    pv = Vector(_ramp_local_to_world(u, 1.0, 0.0, dx, dy))
    tang_u = Vector((pu.x - p0.x, pu.y - p0.y, dz)).normalized()
    tang_v = Vector((pv.x - p0.x, pv.y - p0.y, 0.0)).normalized()
    norm = tang_v.cross(tang_u).normalized()
    if norm.z < 0.0:
        norm = -norm
        tang_v = tang_u.cross(norm).normalized()
    rot_m = Matrix((tang_v, tang_u, norm)).transposed()
    return rot_m.to_euler()


def render_ramp_wire_concept(key, dx, dy, setup_sprite_scene, out_dir, asset_rel):
    """Renders natural compacted-earth ramp fitted with Lv.1 barbed-wire barricade across its throat."""
    log_w, log_h, origin_x, origin_y = 124, 120, 62, 70
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_hill_materials("RW")
    mats.update(wall_kit.build_wall_materials("RW"))
    _build_ramp_base(key, dx, dy, mats)

    u_fence = 0.48
    z_center = _ramp_uv_z(u_fence, 0.0)
    z_post_top = z_center + 0.345
    perp_axis = "x" if dx != 0 else "y"

    # 1. Three concrete-footed galvanized steel fence posts + rail clamps + V-outriggers
    for vp in (-0.42, 0.0, 0.42):
        z_surf = _ramp_uv_z(u_fence, vp)
        foot_loc = _ramp_local_to_world(u_fence, vp, z_surf + 0.012, dx, dy)
        kit.box(f"RWF_Foot_{vp:.2f}", (0.16, 0.16, 0.056), foot_loc, mat=mats["precast_conc"], bevel=0.007, segs=2, taper_top=(0.74, 0.74))
        post_z0 = z_surf + 0.025
        post_len = z_post_top - post_z0
        post_loc = _ramp_local_to_world(u_fence, vp, (post_z0 + z_post_top) * 0.5, dx, dy)
        kit.cyl(f"RWF_Post_{vp:.2f}", r=0.027, depth=post_len, loc=post_loc, mat=mats["galv_pipe"], verts=12)
        cap_loc = _ramp_local_to_world(u_fence, vp, z_post_top + 0.006, dx, dy)
        kit.cyl(f"RWF_Cap_{vp:.2f}", r=0.031, depth=0.014, loc=cap_loc, mat=mats["dark_steel"], verts=12)
        for rz in (z_center + 0.072, z_center + 0.187, z_center + 0.302):
            col_loc = _ramp_local_to_world(u_fence, vp, rz, dx, dy)
            kit.cyl(f"RWF_Col_{vp:.2f}_{rz:.2f}", r=0.035, depth=0.026, loc=col_loc, mat=mats["dark_steel"], verts=12)
        out_xy = _ramp_local_to_world(u_fence, vp, z_post_top, dx, dy)
        wall_kit._add_outrigger(f"RWF_Out_{vp:.2f}", out_xy[0], out_xy[1], z_post_top, perp_axis, 0.084, mats["galv_pipe"])

    # 2. Three horizontal pipe rails across the ramp throat (v in [-0.45..+0.45])
    for rz in (z_center + 0.072, z_center + 0.187, z_center + 0.302):
        wall_kit._add_rod(
            f"RWF_Rail_{rz:.2f}",
            _ramp_local_to_world(u_fence, -0.45, rz, dx, dy),
            _ramp_local_to_world(u_fence, +0.45, rz, dx, dy),
            0.014,
            mats["galv_pipe"],
            verts=10,
        )

    # 3. 3D diamond chain-link wire mesh across both spans [-0.405..-0.025] & [+0.025..+0.405]
    z_a, z_b = z_center + 0.074, z_center + 0.300
    step = 0.058
    for span_idx, (va, vb) in enumerate(((-0.405, -0.025), (0.025, 0.405))):
        n_diag = 12
        for k in range(-n_diag, n_diag + 1):
            c1 = va - z_a + k * step
            u0 = max(va, z_a + c1)
            u1 = min(vb, z_b + c1)
            if u1 - u0 > 0.018:
                wall_kit._add_rod(
                    f"RWF_MeshA_{span_idx}_{k}",
                    _ramp_local_to_world(u_fence, u0, u0 - c1, dx, dy),
                    _ramp_local_to_world(u_fence, u1, u1 - c1, dx, dy),
                    0.0038,
                    mats["wire_metal"],
                    verts=6,
                )
            c2 = va + z_a + k * step
            u0 = max(va, c2 - z_b)
            u1 = min(vb, c2 - z_a)
            if u1 - u0 > 0.018:
                wall_kit._add_rod(
                    f"RWF_MeshB_{span_idx}_{k}",
                    _ramp_local_to_world(u_fence, u0, c2 - u0, dx, dy),
                    _ramp_local_to_world(u_fence, u1, c2 - u1, dx, dy),
                    0.0038,
                    mats["wire_metal"],
                    verts=6,
                )

    # 4. Three taut upper barbed-wire strands + compact X-barbs
    for si, (du, dz) in enumerate(((-0.076, 0.068), (0.0, 0.034), (0.076, 0.068))):
        sb_z = z_post_top + dz
        wall_kit._add_rod(
            f"RWF_BW_{si}",
            _ramp_local_to_world(u_fence + du, -0.47, sb_z, dx, dy),
            _ramp_local_to_world(u_fence + du, +0.47, sb_z, dx, dy),
            0.0046,
            mats["wire_metal"],
            verts=6,
        )
        for bi in range(1, 9):
            vb = -0.47 + 0.94 * (bi / 9.0)
            bx, by, bz = _ramp_local_to_world(u_fence + du, vb, sb_z, dx, dy)
            wall_kit._add_rod(f"RWF_BarbA_{si}_{bi}", (bx - 0.010, by - 0.010, bz - 0.010), (bx + 0.010, by + 0.010, bz + 0.010), 0.0030, mats["wire_metal"], verts=5)
            wall_kit._add_rod(f"RWF_BarbB_{si}_{bi}", (bx + 0.010, by - 0.010, bz - 0.010), (bx - 0.010, by + 0.010, bz + 0.010), 0.0030, mats["wire_metal"], verts=5)

    # 5. Slope-pitched burlap sandbags tucked along downhill & uphill fence toes
    slope_euler = _ramp_local_basis(u_fence, dx, dy)
    for ui, du in enumerate((-0.105, 0.105)):
        ub = u_fence + du
        for vi, vb in enumerate((-0.26, -0.095, 0.095, 0.26)):
            zb = _ramp_uv_z(ub, vb) + 0.024
            bag_loc = _ramp_local_to_world(ub, vb, zb, dx, dy)
            bag = shared.add_sandbag(f"RWF_Bag_{ui}_{vi}", 0.145, 0.112, 0.060, bag_loc, 0.0, mats["sandbag"], 7200 + dx * 41 + dy * 73 + ui * 19 + vi * 7)
            bag.rotation_euler = slope_euler

    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
