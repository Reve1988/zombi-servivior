"""High-detail #153 Modular Hill Plateau (18), Ramp (4) & Barbed-Wire Ramp (4) builder.

Faithful to share/design/terrain/terrain_hill_concept2.jpg with strict 1x1 tile boundary discipline:
  - Crisp 3-course stacked sedimentary stone retaining cliffs (base footing, running-bond mid strata,
    and flat perimeter rim curb stones) + recessed dark bedding-plane core.
  - Steep cliff profile stays strictly inside [-0.497, +0.497] (SKIRT_OUT = 0.0, zero blurred floor skirts
    or alluvial smudges) so adjacent buildings, roads, and tactical floors never get overwritten or clipped.
  - Calm sandy-taupe tabletop at exact kit.PLATEAU_Z height with inner-rim dry grass tufts & pebbles.
  - Sculpted stone-flanked ramp with 5 embedded flat stepping stones & optional Lv.1 barbed-wire throat fence.
  - Seamlessly tiled across all N/E/S/W neighbor combinations with 0 cyan pixels and maxEdgeGeoAlpha === 0.
  - Canvas: 124x108 logical px (496x432 4x WebP, origin 62,58); wire ramps 124x120 (496x480 4x, origin 62,70).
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
CONN_PAD = 0.014       # overlap pad on connected tile boundaries

# 3-Course cliff geometry shared identically across all masks & ramp corner returns
COURSE_SPECS = (
    # (z0, z1, r_in, r_out, n_blocks, top_inner_bevel)
    (0.000, 0.090, 0.415, 0.494, 3, False),
    (0.085, 0.174, 0.405, 0.473, 4, False),
    (0.169, Z_TOP + 0.013, 0.376, 0.451, 3, True),
)


def build_hill_materials(prefix="Hill"):
    mats = {}

    # 1. Opaque sandy-taupe tabletop soil (no z-alpha fade, no green floor spill)
    m, nb, bsdf = kit.new_material(f"{prefix}_EarthTop")
    co = nb.coord("Object")
    grain1 = nb.mr(nb.noise(co, 8.2, 2.2, 0.50), 0.34, 0.66)
    grain2 = nb.mr(nb.noise(co, 20.0, 2.0, 0.50), 0.44, 0.74, 0.0, 0.24)
    taupe = nb.mix(grain1, kit.hex_lin("#8E7F68"), kit.hex_lin("#9D8E77"))
    taupe = nb.mix(grain2, taupe, kit.hex_lin("#A79880"))
    peb = nb.mr(nb.voronoi(co, 30.0, "F1"), 0.07, 0.15, 1.0, 0.0)
    taupe = nb.mix(nb.math("MULTIPLY", peb, 0.18), taupe, kit.hex_lin("#7A6D5B"))
    nb.links.new(taupe, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.94)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.18)
    nrm = nb.bump(nb.noise(co, 12.0, 2.0), 0.06, 0.005)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["earth"] = m

    # 2. Compacted sandy-taupe ramp trail soil w/ tight ground-contact feather at ramp mouth only
    m_tr, nb, bsdf = kit.new_material(f"{prefix}_TrailEarth")
    co = nb.coord("Object")
    _, _, cz = nb.sep(co)
    g1 = nb.mr(nb.noise(co, 8.2, 2.2, 0.50), 0.34, 0.66)
    g2 = nb.mr(nb.noise(co, 18.0, 2.0, 0.50), 0.42, 0.72, 0.0, 0.24)
    tr_col = nb.mix(g1, kit.hex_lin("#857661"), kit.hex_lin("#9B8C75"))
    tr_col = nb.mix(g2, tr_col, kit.hex_lin("#A79880"))
    rut_n = nb.mr(nb.noise(co, 10.0, 2.0), 0.35, 0.65, 0.0, 0.30)
    tr_col = nb.mix(rut_n, tr_col, kit.hex_lin("#786A57"))
    nb.links.new(tr_col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.94)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.18)
    mouth_alpha = nb.mr(cz, 0.0008, 0.009, 0.0, 1.0, clamp=True, smooth=True)
    nb.links.new(mouth_alpha, bsdf.inputs["Alpha"])
    nrm = nb.bump(nb.noise(co, 14.0, 2.0), 0.07, 0.005)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["trail_earth"] = m_tr

    # 3. Chiseled sedimentary cliff & rim curb stone (warm limestone grey, horizontal strata)
    m_rk, nb, bsdf = kit.new_material(f"{prefix}_StrataRock")
    co = nb.coord("Object")
    strata = nb.noise(nb.vmath("MULTIPLY", co, (0.7, 0.7, 12.0)), 1.5, 2.0)
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.2), 0.30, 0.70), kit.hex_lin("#7D766D"), kit.hex_lin("#968E81"))
    base = nb.mix(nb.mr(strata, 0.44, 0.72, 0.0, 0.42), base, kit.hex_lin("#A69E90"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.595, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#CAC2B4"), "SCREEN")
    ao = nb.ao(0.13, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#2B2723"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.85)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.25)
    nrm = nb.bump(strata, 0.16, 0.009)
    nrm = nb.bump(nb.noise(co, 11.0, 2.0), 0.07, 0.005, normal=nrm)
    nb.links.new(nrm, bsdf.inputs["Normal"])
    mats["strata_rock"] = m_rk

    # 4. Recessed dark bedding/mortar backing core inside cliff crevices
    m_cr, nb, bsdf = kit.new_material(f"{prefix}_CreviceCore")
    co = nb.coord("Object")
    cr_col = nb.mix(nb.mr(nb.noise(co, 6.0, 2.0), 0.3, 0.7), kit.hex_lin("#302C27"), kit.hex_lin("#3C3731"))
    nb.links.new(cr_col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.96)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.12)
    mats["crevice_core"] = m_cr

    # 5. Muted olive-ochre miniature grass tufts
    m_gr, nb, bsdf = kit.new_material(f"{prefix}_DryGrass")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 8.0, 2.0), 0.25, 0.75), kit.hex_lin("#5C6141"), kit.hex_lin("#797D54"))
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


def _chiseled_stone_block(
    name,
    length_t,
    depth_r,
    height_z,
    seed,
    mat,
    clamp_t0=False,
    clamp_t1=False,
    top_inner_bevel=False,
):
    """Builds a sculpted sedimentary masonry/cliff block in local (t, r, z) coordinates:
    t in [-length_t/2, +length_t/2], r in [-depth_r/2, +depth_r/2] (+r outward), z in [0, height_z].
    """
    rng = random.Random(seed)
    nt, nr, nz = 4, 2, 2
    ht, hr = length_t * 0.5, depth_r * 0.5

    bm = bmesh.new()
    verts = [[[None] * (nt + 1) for _ in range(nr + 1)] for _ in range(nz + 1)]
    lean0 = 0.0 if clamp_t0 else rng.uniform(-0.008, 0.008)
    lean1 = 0.0 if clamp_t1 else rng.uniform(-0.008, 0.008)

    for iz in range(nz + 1):
        fz = iz / nz
        for ir in range(nr + 1):
            fr = ir / nr
            for it in range(nt + 1):
                ft = it / nt
                t = -ht + length_t * ft
                r = -hr + depth_r * fr
                z = height_z * fz

                # Crisp top-outer chamfer so every stone course catches top/side value separation
                if iz == nz and ir == nr:
                    z -= 0.14 * height_z
                    r -= 0.10 * depth_r
                elif top_inner_bevel and iz == nz and ir == 0:
                    z -= 0.09 * height_z
                    r -= 0.05 * depth_r

                # Deterministic slight joint lean only on non-clamped ends
                if it == 0:
                    t += lean0 * (fz - 0.5)
                elif it == nt:
                    t += lean1 * (fz - 0.5)
                elif ir == nr:
                    r += rng.uniform(-0.005, 0.005)
                    if iz == nz:
                        z += rng.uniform(-0.003, 0.003)

                verts[iz][ir][it] = bm.verts.new((t, r, z))

    for iz in range(nz):
        for ir in range(nr):
            for it in range(nt):
                if iz == 0:
                    bm.faces.new((verts[0][ir][it], verts[0][ir + 1][it], verts[0][ir + 1][it + 1], verts[0][ir][it + 1]))
                if iz == nz - 1:
                    bm.faces.new((verts[nz][ir][it], verts[nz][ir][it + 1], verts[nz][ir + 1][it + 1], verts[nz][ir + 1][it]))
                if ir == 0:
                    bm.faces.new((verts[iz][0][it], verts[iz][0][it + 1], verts[iz + 1][0][it + 1], verts[iz + 1][0][it]))
                if ir == nr - 1:
                    bm.faces.new((verts[iz][nr][it], verts[iz + 1][nr][it], verts[iz + 1][nr][it + 1], verts[iz][nr][it + 1]))
                if it == 0:
                    bm.faces.new((verts[iz][ir][0], verts[iz + 1][ir][0], verts[iz + 1][ir + 1][0], verts[iz][ir + 1][0]))
                if it == nt - 1:
                    bm.faces.new((verts[iz][ir][nt], verts[iz][ir + 1][nt], verts[iz + 1][ir + 1][nt], verts[iz + 1][ir][nt]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bm.edges:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0045, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return kit.mesh_obj(name, bm, mat, smooth=False)


def _edge_local_to_world_pos(edge_name, t, r):
    """Maps orthogonal edge coordinates (t in [-0.5..+0.5], r outward > 0) -> Blender (x, y) strictly."""
    if edge_name == "S":
        return (t, -r)   # t: W(-0.5) -> E(+0.5), +r -> -Y
    if edge_name == "E":
        return (r, t)    # t: S(-0.5) -> N(+0.5), +r -> +X
    if edge_name == "N":
        return (t, r)    # t: W(-0.5) -> E(+0.5), +r -> +Y
    return (-r, t)       # W: t: S(-0.5) -> N(+0.5), +r -> -X


def _build_plateau_core(conn_mask, mats):
    """Builds exact tabletop soil plane + recessed dark bedding-plane crevice core behind stone cliffs."""
    x_min = -0.5 - CONN_PAD if (conn_mask & 8) else -0.436
    x_max = 0.5 + CONN_PAD if (conn_mask & 2) else 0.436
    y_min = -0.5 - CONN_PAD if (conn_mask & 4) else -0.436
    y_max = 0.5 + CONN_PAD if (conn_mask & 1) else 0.436

    c_ch = 0.122
    poly_top = []
    # Trace exposed perimeter CCW starting from SW
    if not (conn_mask & 4) and not (conn_mask & 8):
        poly_top += [(x_min, y_min + c_ch), (x_min + c_ch, y_min)]
    else:
        poly_top.append((x_min, y_min))

    if not (conn_mask & 4) and not (conn_mask & 2):
        poly_top += [(x_max - c_ch, y_min), (x_max, y_min + c_ch)]
    else:
        poly_top.append((x_max, y_min))

    if not (conn_mask & 1) and not (conn_mask & 2):
        poly_top += [(x_max, y_max - c_ch), (x_max - c_ch, y_max)]
    else:
        poly_top.append((x_max, y_max))

    if not (conn_mask & 1) and not (conn_mask & 8):
        poly_top += [(x_min + c_ch, y_max), (x_min, y_max - c_ch)]
    else:
        poly_top.append((x_min, y_max))

    bm = bmesh.new()
    top_vs = [bm.verts.new((px, py, Z_TOP)) for px, py in poly_top]
    bot_vs = [bm.verts.new((px, py, 0.000)) for px, py in poly_top]
    f_top = bm.faces.new(top_vs)
    f_top.material_index = 0
    bm.faces.new(list(reversed(bot_vs))).material_index = 1

    n_pts = len(poly_top)
    for i in range(n_pts):
        j = (i + 1) % n_pts
        x0, y0 = poly_top[i]
        x1, y1 = poly_top[j]
        # Skip cap face on tile-connected exterior boundary edges
        on_conn_w = (conn_mask & 8) and abs(x0 - x_min) < 1e-4 and abs(x1 - x_min) < 1e-4
        on_conn_e = (conn_mask & 2) and abs(x0 - x_max) < 1e-4 and abs(x1 - x_max) < 1e-4
        on_conn_s = (conn_mask & 4) and abs(y0 - y_min) < 1e-4 and abs(y1 - y_min) < 1e-4
        on_conn_n = (conn_mask & 1) and abs(y0 - y_max) < 1e-4 and abs(y1 - y_max) < 1e-4
        if on_conn_w or on_conn_e or on_conn_s or on_conn_n:
            continue
        f_side = bm.faces.new((bot_vs[i], bot_vs[j], top_vs[j], top_vs[i]))
        f_side.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    core_obj = kit.mesh_obj("PlateauCore", bm, mats["earth"], smooth=False)
    core_obj.data.materials.append(mats["crevice_core"])
    return core_obj


def _place_edge_courses(edge_name, start_conn, end_conn, conn_mask, mats):
    """Places 3 deterministic horizontal running-bond stone courses along one exposed orthogonal edge."""
    t0 = -0.506 if start_conn else -0.322
    t1 = 0.506 if end_conn else 0.322
    span = t1 - t0
    if span <= 0.05:
        return

    edge_idx = {"S": 0, "E": 1, "N": 2, "W": 3}[edge_name]
    joint = 0.011
    for ci, (z0, z1, r_in, r_out, n_blk_base, top_bevel) in enumerate(COURSE_SPECS):
        n_blk = n_blk_base if (not start_conn and not end_conn) else (n_blk_base + 1)
        if ci == 1:
            weights = [0.72] + [1.0] * max(1, n_blk - 2) + [0.72]
        elif ci == 0:
            weights = [1.08 if k % 2 == 0 else 0.92 for k in range(n_blk)]
        else:
            weights = [0.95 if k % 2 == 0 else 1.05 for k in range(n_blk)]
        w_sum = sum(weights)
        usable = span - joint * (n_blk - 1)
        r_mid = (r_in + r_out) * 0.5
        depth_r = r_out - r_in
        height_z = z1 - z0

        t_cur = t0
        for bi, w in enumerate(weights):
            len_t = usable * (w / w_sum)
            t_mid = t_cur + len_t * 0.5
            is_first = (bi == 0)
            is_last = (bi == n_blk - 1)
            clamp_0 = bool(is_first and start_conn)
            clamp_1 = bool(is_last and end_conn)
            seed = 6100 + edge_idx * 97 + ci * 31 + bi * 13 + (conn_mask * 3 if (clamp_0 or clamp_1) else 0)
            blk = _chiseled_stone_block(
                f"Cliff_{edge_name}_C{ci}_B{bi}",
                len_t,
                depth_r,
                height_z,
                seed,
                mats["strata_rock"],
                clamp_t0=clamp_0,
                clamp_t1=clamp_1,
                top_inner_bevel=top_bevel,
            )
            me = blk.data
            for vert in me.vertices:
                t_c, r_c, z_c = vert.co.x, vert.co.y, vert.co.z
                wx, wy = _edge_local_to_world_pos(edge_name, t_mid + t_c, r_mid + r_c)
                vert.co = Vector((wx, wy, z0 + z_c))
            b_bm = bmesh.new()
            b_bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(b_bm, faces=b_bm.faces[:])
            b_bm.to_mesh(me)
            b_bm.free()
            me.update()
            t_cur += len_t + joint


def _curved_corner_arc_block(
    name,
    sx,
    sy,
    t_join,
    r_in,
    r_out,
    z0,
    z1,
    a0,
    a1,
    n_segs,
    seed,
    mat,
    top_inner_bevel=False,
):
    """Builds a strictly convex superelliptic polygonal arc stone turning cleanly around corner (sx, sy)."""
    rng = random.Random(seed)
    h = z1 - z0
    nr, nz = 2, 2
    bm = bmesh.new()
    verts = [[[None] * (n_segs + 1) for _ in range(nr + 1)] for _ in range(nz + 1)]

    for iz in range(nz + 1):
        fz = iz / nz
        for ir in range(nr + 1):
            fr = ir / nr
            for iu in range(n_segs + 1):
                fu = iu / n_segs
                ang = a0 + (a1 - a0) * fu
                ca = (max(0.0, math.cos(ang))) ** (2.0 / 2.3)
                sa = (max(0.0, math.sin(ang))) ** (2.0 / 2.3)
                r = r_in + (r_out - r_in) * fr
                z = h * fz

                if iz == nz and ir == nr:
                    z -= 0.14 * h
                    r -= 0.10 * (r_out - r_in)
                elif top_inner_bevel and iz == nz and ir == 0:
                    z -= 0.09 * h
                    r += 0.05 * (r_out - r_in)

                if 0 < iu < n_segs and ir == nr:
                    r += rng.uniform(-0.004, 0.004)
                    if iz == nz:
                        z += rng.uniform(-0.0025, 0.0025)

                wx = sx * (t_join + (r - t_join) * ca)
                wy = sy * (t_join + (r - t_join) * sa)
                verts[iz][ir][iu] = bm.verts.new((wx, wy, z0 + z))

    for iz in range(nz):
        for ir in range(nr):
            for iu in range(n_segs):
                if iz == 0:
                    bm.faces.new((verts[0][ir][iu], verts[0][ir + 1][iu], verts[0][ir + 1][iu + 1], verts[0][ir][iu + 1]))
                if iz == nz - 1:
                    bm.faces.new((verts[nz][ir][iu], verts[nz][ir][iu + 1], verts[nz][ir + 1][iu + 1], verts[nz][ir + 1][iu]))
                if ir == 0:
                    bm.faces.new((verts[iz][0][iu], verts[iz][0][iu + 1], verts[iz + 1][0][iu + 1], verts[iz + 1][0][iu]))
                if ir == nr - 1:
                    bm.faces.new((verts[iz][nr][iu], verts[iz + 1][nr][iu], verts[iz + 1][nr][iu + 1], verts[iz][nr][iu + 1]))
                if iu == 0:
                    bm.faces.new((verts[iz][ir][0], verts[iz + 1][ir][0], verts[iz + 1][ir + 1][0], verts[iz][ir + 1][0]))
                if iu == n_segs - 1:
                    bm.faces.new((verts[iz][ir][n_segs], verts[iz][ir + 1][n_segs], verts[iz + 1][ir + 1][n_segs], verts[iz + 1][ir][n_segs]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bm.edges:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0045, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return kit.mesh_obj(name, bm, mat, smooth=False)


def _place_convex_corner_quoin(tag, sx, sy, rng, mats):
    """Places 3-course strictly convex polygonal arc stone quoins turning smoothly around an exposed corner
    strictly within |x|, |y| <= 0.494 with staggered joints and zero re-entrant pocket.
    """
    t_join = 0.320
    half_pi = math.pi * 0.5

    # Course 0: Two convex arc base stones meeting cleanly across corner diagonal
    z0, z1, r_in, r_out, _, _ = COURSE_SPECS[0]
    _curved_corner_arc_block(f"Quoin0A_{tag}", sx, sy, t_join, r_in, r_out, z0, z1, 0.0, 0.47 * half_pi, 3, rng.randrange(100000), mats["strata_rock"])
    _curved_corner_arc_block(f"Quoin0B_{tag}", sx, sy, t_join, r_in, r_out, z0, z1, 0.53 * half_pi, half_pi, 3, rng.randrange(100000), mats["strata_rock"])

    # Course 1: Single bold wrap-around corner stone bridging Course 0's diagonal joint
    z0, z1, r_in, r_out, _, _ = COURSE_SPECS[1]
    _curved_corner_arc_block(f"Quoin1_{tag}", sx, sy, t_join, r_in, r_out, z0, z1, 0.0, half_pi, 4, rng.randrange(100000), mats["strata_rock"])

    # Course 2: Two staggered rim curb corner capstones with inner bevel merging into tabletop
    z0, z1, r_in, r_out, _, top_bev = COURSE_SPECS[2]
    _curved_corner_arc_block(f"Quoin2A_{tag}", sx, sy, t_join, r_in, r_out, z0, z1, 0.0, 0.52 * half_pi, 3, rng.randrange(100000), mats["strata_rock"], top_inner_bevel=top_bev)
    _curved_corner_arc_block(f"Quoin2B_{tag}", sx, sy, t_join, r_in, r_out, z0, z1, 0.58 * half_pi, half_pi, 3, rng.randrange(100000), mats["strata_rock"], top_inner_bevel=top_bev)


def _scatter_hill_details(rock_pts, tuft_pts, tag, rng, mats):
    if rock_pts:
        pebs = kit.pebble_meshes(mats["strata_rock"], 4, rng.randrange(10000))
        kit.scatter_instances(pebs, rock_pts, f"Scree_{tag}", rng, (0.018, 0.036), 0.35, 0.55)
    if tuft_pts:
        tufts = kit.grass_tuft_meshes(mats["grass"], 3, rng.randrange(10000))
        kit.scatter_instances(tufts, tuft_pts, f"Tuft_{tag}", rng, (0.034, 0.056), 0.10, 0.85)


def render_plateau_concept(key, conn_mask, variant, setup_sprite_scene, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 108, 62, 58
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_hill_materials("H")

    _build_plateau_core(conn_mask, mats)
    rng = random.Random(3100 + conn_mask * 41 + variant * 97)

    # Exposed orthogonal edge stone courses (start=-0.5 end, end=+0.5 end)
    edge_defs = (
        ("S", bool(conn_mask & 8), bool(conn_mask & 2), bool(conn_mask & 4)),
        ("E", bool(conn_mask & 4), bool(conn_mask & 1), bool(conn_mask & 2)),
        ("N", bool(conn_mask & 8), bool(conn_mask & 2), bool(conn_mask & 1)),
        ("W", bool(conn_mask & 4), bool(conn_mask & 1), bool(conn_mask & 8)),
    )
    rock_pts = []
    tuft_pts = []

    for e_name, start_c, end_c, is_conn in edge_defs:
        if not is_conn:
            _place_edge_courses(e_name, start_c, end_c, conn_mask, mats)
            for t_off in (-0.18, 0.17):
                wx, wy = _edge_local_to_world_pos(e_name, t_off + rng.uniform(-0.04, 0.04), rng.uniform(0.352, 0.370))
                tuft_pts.append((wx, wy, Z_TOP))
            rx, ry = _edge_local_to_world_pos(e_name, rng.uniform(-0.16, 0.16), rng.uniform(0.352, 0.368))
            rock_pts.append((rx, ry, Z_TOP + 0.002))

    # 2. Convex corner 3-tier quoins (only where BOTH adjacent edges are exposed)
    corners = (
        ("SE", 1.0, -1.0, not (conn_mask & 4) and not (conn_mask & 2)),
        ("SW", -1.0, -1.0, not (conn_mask & 4) and not (conn_mask & 8)),
        ("NE", 1.0, 1.0, not (conn_mask & 1) and not (conn_mask & 2)),
        ("NW", -1.0, 1.0, not (conn_mask & 1) and not (conn_mask & 8)),
    )
    for c_tag, sx, sy, is_convex in corners:
        if is_convex:
            _place_convex_corner_quoin(c_tag, sx, sy, rng, mats)
            tuft_pts.append((sx * rng.uniform(0.30, 0.34), sy * rng.uniform(0.30, 0.34), Z_TOP))
            # Tightly tucked base toe chip inside 1x1 footprint (<= 0.486)
            rock_pts.append((sx * rng.uniform(0.455, 0.478), sy * rng.uniform(0.455, 0.478), 0.002))

    if conn_mask == 15 and variant > 0:
        rock_pts += [(rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), Z_TOP + 0.002) for _ in range(2)]
        tuft_pts.append((rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), Z_TOP))

    _scatter_hill_details(rock_pts, tuft_pts, key, rng, mats)

    # Tight sun-away contact shadow catchers strictly on exposed +X / +Y exterior sides
    if not (conn_mask & 2):
        _shadow_plane(0.62, 0.0, 0.24, 0.94)
    if not (conn_mask & 1):
        _shadow_plane(0.0, 0.62, 0.94, 0.24)
    if not (conn_mask & 2) and not (conn_mask & 1):
        _shadow_plane(0.62, 0.62, 0.24, 0.24)

    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def _ramp_local_to_world(u, v, z, dx, dy):
    """Maps ramp coordinates u=[0(foot)..1(uphill edge)], v=[-0.495..+0.495] to Blender XY."""
    if dx == 1:
        return (-0.5 + u, v, z)
    if dx == -1:
        return (0.5 - u, v, z)
    if dy == 1:
        return (v, 0.5 - u, z)
    return (v, -0.5 + u, z)


def _ramp_trail_z(u, v):
    uc = max(0.0, min(1.0, (u - 0.01) / 0.99))
    h_long = 0.28 * uc + 0.72 * (3.0 * uc * uc - 2.0 * uc * uc * uc)
    z = Z_TOP * h_long
    if 0.05 < uc < 0.95 and abs(v) < 0.26:
        dish = 0.007 * math.sin(math.pi * uc) * math.cos((v / 0.26) * math.pi * 0.5)
        z = max(0.0, z - dish)
    return z


def _ramp_uv_z(u, v):
    """Height query across trail and stone cheek walls (used by wire fence/sandbag placement)."""
    zt = _ramp_trail_z(u, min(0.28, max(-0.28, v)))
    if abs(v) <= 0.305:
        return zt
    uc = max(0.0, min(1.0, (u - 0.05) / 0.80))
    cheek_z = Z_TOP * (0.08 + 0.92 * uc)
    return max(zt, cheek_z)


def _ramp_local_basis(u, dx, dy):
    """Returns right-handed slope basis euler so X aligns along v (across ramp) and Y aligns uphill +u."""
    du = 0.02
    dz = (_ramp_trail_z(u + du, 0.0) - _ramp_trail_z(u - du, 0.0)) / (2.0 * du)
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


def _ramp_wing_stone(name, s_v, dx, dy, seed, mat):
    """Builds bold sloped chiseled stone wing cheek flanking the ramp trail inside |v| <= 0.468."""
    rng = random.Random(seed)
    nu, nv, nz = 5, 2, 2
    u0, u1 = 0.06, 0.785
    v_in, v_out = 0.308, 0.466

    bm = bmesh.new()
    verts = [[[None] * (nu + 1) for _ in range(nv + 1)] for _ in range(nz + 1)]

    for iz in range(nz + 1):
        fz = iz / nz
        for iv in range(nv + 1):
            fv = iv / nv
            for iu in range(nu + 1):
                fu = iu / nu
                u = u0 + (u1 - u0) * fu
                z_top_s = 0.036 + (Z_TOP * 0.94 - 0.036) * (0.25 * fu + 0.75 * (3 * fu * fu - 2 * fu * fu * fu))
                v_mag = v_in + (v_out - v_in) * fv
                z = z_top_s * fz

                # Top-inner & top-outer chamfers for crisp stone wing readability
                if iz == nz and iv == nv:
                    z = max(0.015, z - 0.022 * (0.4 + 0.6 * fu))
                    v_mag -= 0.020
                elif iz == nz and iv == 0:
                    z = max(0.015, z - 0.014 * (0.4 + 0.6 * fu))
                    v_mag -= 0.010

                if 0 < iu < nu and iv == nv:
                    v_mag += rng.uniform(-0.006, 0.006)

                verts[iz][iv][iu] = bm.verts.new(_ramp_local_to_world(u, s_v * v_mag, z, dx, dy))

    for iz in range(nz):
        for iv in range(nv):
            for iu in range(nu):
                if iz == 0:
                    bm.faces.new((verts[0][iv][iu], verts[0][iv + 1][iu], verts[0][iv + 1][iu + 1], verts[0][iv][iu + 1]))
                if iz == nz - 1:
                    bm.faces.new((verts[nz][iv][iu], verts[nz][iv][iu + 1], verts[nz][iv + 1][iu + 1], verts[nz][iv + 1][iu]))
                if iv == 0:
                    bm.faces.new((verts[iz][0][iu], verts[iz][0][iu + 1], verts[iz + 1][0][iu + 1], verts[iz + 1][0][iu]))
                if iv == nv - 1:
                    bm.faces.new((verts[iz][nv][iu], verts[iz + 1][nv][iu], verts[iz + 1][nv][iu + 1], verts[iz][nv][iu + 1]))
                if iu == 0:
                    bm.faces.new((verts[iz][iv][0], verts[iz + 1][iv][0], verts[iz + 1][iv + 1][0], verts[iz][iv + 1][0]))
                if iu == nu - 1:
                    bm.faces.new((verts[iz][iv][nu], verts[iz][iv + 1][nu], verts[iz + 1][iv + 1][nu], verts[iz + 1][iv][nu]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bm.edges:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0045, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return kit.mesh_obj(name, bm, mat, smooth=False)


def _place_ramp_rock_block_uv(name, u_mid, u_len, v_mid_abs, v_dep, s_v, z0, height_z, dx, dy, seed, mat, clamp_u1=False, top_inner_bevel=False):
    """Places a chiseled stone block in ramp (u, v, z) space without sign inversions."""
    blk = _chiseled_stone_block(
        name,
        u_len,
        v_dep,
        height_z,
        seed,
        mat,
        clamp_t0=False,
        clamp_t1=clamp_u1,
        top_inner_bevel=top_inner_bevel,
    )
    # Transform vertices directly from local (t, r, z) -> (u = u_mid + t, v = s_v * (v_mid_abs + r), z0 + z)
    me = blk.data
    for vert in me.vertices:
        t_c, r_c, z_c = vert.co.x, vert.co.y, vert.co.z
        u_w = u_mid + t_c
        v_w = s_v * (v_mid_abs + r_c)
        vert.co = Vector(_ramp_local_to_world(u_w, v_w, z0 + z_c, dx, dy))
    b_bm = bmesh.new()
    b_bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(b_bm, faces=b_bm.faces[:])
    b_bm.to_mesh(me)
    b_bm.free()
    me.update()
    return blk


def _build_ramp_base(key, dx, dy, mats):
    """Builds Concept 2 stone-flanked compacted trail ramp strictly inside [-0.496, +0.496] + uphill +0.014."""
    # 1. Compacted sandy trail surface (u in [0.006 .. 1.014], v in [-0.34 .. +0.34]) + dark core backing
    nu, nv = 24, 18
    u_min, u_max = 0.006, 1.014
    v_lim = 0.34
    bm = bmesh.new()
    grid_v = []
    for iu in range(nu + 1):
        u = u_min + (u_max - u_min) * (iu / nu)
        rv = []
        for iv in range(nv + 1):
            v = -v_lim + (2.0 * v_lim) * (iv / nv)
            z = _ramp_trail_z(u, v)
            rv.append(bm.verts.new(_ramp_local_to_world(u, v, z, dx, dy)))
        grid_v.append(rv)

    for iu in range(nu):
        for iv in range(nv):
            f = bm.faces.new((grid_v[iu][iv], grid_v[iu][iv + 1], grid_v[iu + 1][iv + 1], grid_v[iu + 1][iv]))
            f.material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    kit.mesh_obj("RampEarth", bm, mats["trail_earth"], smooth=True)

    # Recessed dark bedding core under uphill cheeks & side flanks (no mouth overhang)
    bm_cr = bmesh.new()
    cr_u0, cr_u1, cr_v = 0.22, 1.010, 0.436
    cu = 10
    cv = 6
    cr_top = []
    cr_bot = []
    for iu in range(cu + 1):
        u = cr_u0 + (cr_u1 - cr_u0) * (iu / cu)
        rt, rb = [], []
        for iv in range(cv + 1):
            v = -cr_v + (2.0 * cr_v) * (iv / cv)
            zt = _ramp_trail_z(u, v) - 0.008 if abs(v) <= 0.32 else min(Z_TOP - 0.006, 0.025 + Z_TOP * max(0.0, (u - 0.18) / 0.78))
            rt.append(bm_cr.verts.new(_ramp_local_to_world(u, v, max(0.002, zt), dx, dy)))
            rb.append(bm_cr.verts.new(_ramp_local_to_world(u, v, 0.0, dx, dy)))
        cr_top.append(rt)
        cr_bot.append(rb)
    for iu in range(cu):
        for iv in range(cv):
            bm_cr.faces.new((cr_top[iu][iv], cr_top[iu][iv + 1], cr_top[iu + 1][iv + 1], cr_top[iu + 1][iv]))
        bm_cr.faces.new((cr_bot[iu][0], cr_bot[iu + 1][0], cr_top[iu + 1][0], cr_top[iu][0]))
        bm_cr.faces.new((cr_top[iu][cv], cr_top[iu + 1][cv], cr_bot[iu + 1][cv], cr_bot[iu][cv]))
    bmesh.ops.recalc_face_normals(bm_cr, faces=bm_cr.faces[:])
    kit.mesh_obj("RampCreviceCore", bm_cr, mats["crevice_core"], smooth=False)

    # 2. Both stone cheek flanks: Uphill 3-course plateau return + Sloped monolithic wing + outer footing
    rng = random.Random(4200 + dx * 17 + dy * 31)
    rock_pts, tuft_pts = [], []

    for s_v in (-1.0, 1.0):
        # Uphill corner return (u in [0.76 .. 1.006]) matching exact plateau course heights & depths
        for ci, (z0, z1, r_in, r_out, _, top_bev) in enumerate(COURSE_SPECS):
            u_start = 0.74 if ci == 0 else (0.76 if ci == 1 else 0.78)
            u_end = 1.006
            u_mid = (u_start + u_end) * 0.5
            u_len = u_end - u_start
            v_mid = (r_in + r_out) * 0.5
            v_dep = r_out - r_in
            _place_ramp_rock_block_uv(
                f"RampReturn_{s_v:.0f}_C{ci}",
                u_mid,
                u_len,
                v_mid,
                v_dep,
                s_v,
                z0,
                z1 - z0,
                dx,
                dy,
                rng.randrange(100000),
                mats["strata_rock"],
                clamp_u1=True,
                top_inner_bevel=top_bev,
            )

        # Sloped monolithic wing stone + lower outer footing course
        _ramp_wing_stone(f"RampWing_{s_v:.0f}", s_v, dx, dy, rng.randrange(100000), mats["strata_rock"])
        _place_ramp_rock_block_uv(
            f"RampFootA_{s_v:.0f}",
            0.57,
            0.34,
            0.464,
            0.060,
            s_v,
            0.000,
            0.088,
            dx,
            dy,
            rng.randrange(100000),
            mats["strata_rock"],
        )
        _place_ramp_rock_block_uv(
            f"RampFootB_{s_v:.0f}",
            0.27,
            0.23,
            0.456,
            0.056,
            s_v,
            0.000,
            0.064,
            dx,
            dy,
            rng.randrange(100000),
            mats["strata_rock"],
        )

        # Tight base toe chips & trail-edge tufts strictly inside tile
        for u_p, v_p in ((0.06, 0.37), (0.12, 0.43), (0.42, 0.31), (0.68, 0.31)):
            px, py, _ = _ramp_local_to_world(u_p, s_v * v_p, 0.0, dx, dy)
            rock_pts.append((px, py, _ramp_trail_z(u_p, min(0.28, v_p)) + 0.002))
        for u_t, v_t in ((0.16, 0.31), (0.58, 0.305), (0.88, 0.34)):
            tx_p, ty_p, _ = _ramp_local_to_world(u_t, s_v * v_t, 0.0, dx, dy)
            tuft_pts.append((tx_p, ty_p, _ramp_trail_z(u_t, min(0.28, v_t))))

    # 3. Five flat embedded limestone stepping stones along the compacted dirt ramp trail
    step_stones = (
        (0.20, -0.07, 0.11, 0.16, 0.022),
        (0.35, 0.09, 0.12, 0.18, 0.024),
        (0.51, -0.08, 0.11, 0.17, 0.022),
        (0.66, 0.07, 0.13, 0.18, 0.024),
        (0.81, -0.05, 0.11, 0.15, 0.022),
    )
    for si, (su, sv, sl, sd, sh) in enumerate(step_stones):
        slab = _chiseled_stone_block(f"RampStep_{si}", sd, sl, sh, 7400 + si * 29 + dx * 7 + dy * 13, mats["strata_rock"])
        zt = _ramp_trail_z(su, sv)
        slab.location = _ramp_local_to_world(su, sv, zt - sh * 0.62, dx, dy)
        slope_eul = _ramp_local_basis(su, dx, dy)
        slab.rotation_euler = (slope_eul.x, slope_eul.y, slope_eul.z + rng.uniform(-0.22, 0.22))

    _scatter_hill_details(rock_pts, tuft_pts, key, rng, mats)

    # Tight sun-away contact shadow catchers strictly on exposed +X / +Y sides (zero interior shadow catcher)
    if dx != 1:
        _shadow_plane(0.62, 0.0, 0.24, 0.92)
    if dy != -1:
        _shadow_plane(0.0, 0.62, 0.92, 0.24)
    if dx != 1 and dy != -1:
        _shadow_plane(0.62, 0.62, 0.24, 0.24)


def render_ramp_concept(key, dx, dy, setup_sprite_scene, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 124, 108, 62, 58
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_hill_materials("R")
    _build_ramp_base(key, dx, dy, mats)

    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_ramp_wire_concept(key, dx, dy, setup_sprite_scene, out_dir, asset_rel):
    """Renders Concept 2 stone-flanked ramp fitted with Lv.1 barbed-wire barricade across its throat."""
    log_w, log_h, origin_x, origin_y = 124, 120, 62, 70
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_hill_materials("RW")
    mats.update(wall_kit.build_wall_materials("RW"))
    _build_ramp_base(key, dx, dy, mats)

    u_fence = 0.48
    z_center = _ramp_trail_z(u_fence, 0.0)
    z_post_top = z_center + 0.345
    perp_axis = "x" if dx != 0 else "y"

    # 1. Three concrete-footed galvanized steel fence posts (outer posts anchored on stone wing tops)
    for vp in (-0.39, 0.0, 0.39):
        z_surf = _ramp_uv_z(u_fence, vp)
        foot_loc = _ramp_local_to_world(u_fence, vp, z_surf + 0.012, dx, dy)
        kit.box(f"RWF_Foot_{vp:.2f}", (0.145, 0.145, 0.052), foot_loc, mat=mats["precast_conc"], bevel=0.007, segs=2, taper_top=(0.74, 0.74))
        post_z0 = z_surf + 0.024
        post_len = z_post_top - post_z0
        post_loc = _ramp_local_to_world(u_fence, vp, (post_z0 + z_post_top) * 0.5, dx, dy)
        kit.cyl(f"RWF_Post_{vp:.2f}", r=0.026, depth=post_len, loc=post_loc, mat=mats["galv_pipe"], verts=12)
        cap_loc = _ramp_local_to_world(u_fence, vp, z_post_top + 0.006, dx, dy)
        kit.cyl(f"RWF_Cap_{vp:.2f}", r=0.030, depth=0.014, loc=cap_loc, mat=mats["dark_steel"], verts=12)
        for rz in (z_center + 0.074, z_center + 0.188, z_center + 0.302):
            col_loc = _ramp_local_to_world(u_fence, vp, rz, dx, dy)
            kit.cyl(f"RWF_Col_{vp:.2f}_{rz:.2f}", r=0.034, depth=0.026, loc=col_loc, mat=mats["dark_steel"], verts=12)
        out_xy = _ramp_local_to_world(u_fence, vp, z_post_top, dx, dy)
        wall_kit._add_outrigger(f"RWF_Out_{vp:.2f}", out_xy[0], out_xy[1], z_post_top, perp_axis, 0.082, mats["galv_pipe"])

    # 2. Three horizontal pipe rails across the ramp throat (v in [-0.43..+0.43])
    for rz in (z_center + 0.074, z_center + 0.188, z_center + 0.302):
        wall_kit._add_rod(
            f"RWF_Rail_{rz:.2f}",
            _ramp_local_to_world(u_fence, -0.43, rz, dx, dy),
            _ramp_local_to_world(u_fence, 0.43, rz, dx, dy),
            0.014,
            mats["galv_pipe"],
            verts=10,
        )

    # 3. 3D diamond chain-link wire mesh across both spans (-0.375..-0.025) & (+0.025..+0.375)
    z_a, z_b = z_center + 0.076, z_center + 0.300
    step = 0.056
    for span_idx, (va, vb) in enumerate(((-0.375, -0.025), (0.025, 0.375))):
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

    # 4. Three taut upper barbed-wire strands + compact X-barbs (strictly inside |v| <= 0.45)
    for si, (du, dz) in enumerate(((-0.074, 0.066), (0.0, 0.032), (0.074, 0.066))):
        sb_z = z_post_top + dz
        wall_kit._add_rod(
            f"RWF_BW_{si}",
            _ramp_local_to_world(u_fence + du, -0.45, sb_z, dx, dy),
            _ramp_local_to_world(u_fence + du, 0.45, sb_z, dx, dy),
            0.0046,
            mats["wire_metal"],
            verts=6,
        )
        for bi in range(1, 9):
            vb = -0.45 + 0.90 * (bi / 9.0)
            bx, by, bz = _ramp_local_to_world(u_fence + du, vb, sb_z, dx, dy)
            wall_kit._add_rod(f"RWF_BarbA_{si}_{bi}", (bx - 0.010, by - 0.010, bz - 0.010), (bx + 0.010, by + 0.010, bz + 0.010), 0.0030, mats["wire_metal"], verts=5)
            wall_kit._add_rod(f"RWF_BarbB_{si}_{bi}", (bx + 0.010, by - 0.010, bz - 0.010), (bx - 0.010, by + 0.010, bz + 0.010), 0.0030, mats["wire_metal"], verts=5)

    # 5. Slope-pitched burlap sandbags tucked along downhill & uphill fence toes on sandy trail
    slope_euler = _ramp_local_basis(u_fence, dx, dy)
    for ui, du in enumerate((-0.105, 0.105)):
        ub = u_fence + du
        for vi, vb in enumerate((-0.23, -0.09, 0.09, 0.23)):
            zb = _ramp_trail_z(ub, vb) + 0.024
            bag_loc = _ramp_local_to_world(ub, vb, zb, dx, dy)
            bag = shared.add_sandbag(f"RWF_Bag_{ui}_{vi}", 0.138, 0.108, 0.058, bag_loc, 0.0, mats["sandbag"], 7200 + dx * 41 + dy * 73 + ui * 19 + vi * 7)
            bag.rotation_euler = slope_euler

    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


def render_ramp_gate_concept(key, dx, dy, setup_sprite_scene, out_dir, asset_rel):
    """Renders Concept 2 stone-flanked ramp fitted with Lv.1 twin-leaf barbed-wire gate across its throat."""
    log_w, log_h, origin_x, origin_y = 124, 120, 62, 70
    setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_hill_materials("RG")
    mats.update(wall_kit.build_wall_materials("RG"))
    m_br, nb_br, bsdf_br = kit.new_material("RG_Brass")
    nb_br._in(bsdf_br.inputs["Base Color"], kit.hex_lin("#AE8234"))
    kit.bsdf_set(bsdf_br, "Roughness", 0.38)
    kit.bsdf_set(bsdf_br, "Metallic", 0.80)
    mats["brass"] = m_br

    _build_ramp_base(key, dx, dy, mats)

    u_gate = 0.48
    z_center = _ramp_trail_z(u_gate, 0.0)
    z_post_top = z_center + 0.352
    perp_axis = "x" if dx != 0 else "y"
    across_x = (dx == 0)

    # 1. Flush concrete sill across sandy trail at gate throat
    sill_xy = (0.76, 0.110, 0.036) if across_x else (0.110, 0.76, 0.036)
    kit.box("RG_Sill", sill_xy, _ramp_local_to_world(u_gate, 0.0, z_center + 0.012, dx, dy), mat=mats["precast_conc"], bevel=0.006, segs=2)

    # 2. Twin outer concrete-footed galvanized steel hinge posts + top Y-outriggers + flanking outer sandbags
    slope_euler = _ramp_local_basis(u_gate, dx, dy)
    for sv in (-1.0, 1.0):
        vp = sv * 0.39
        z_surf = _ramp_uv_z(u_gate, vp)
        foot_loc = _ramp_local_to_world(u_gate, vp, z_surf + 0.012, dx, dy)
        kit.box(f"RG_Foot_{sv:.0f}", (0.152, 0.152, 0.052), foot_loc, mat=mats["precast_conc"], bevel=0.007, segs=2, taper_top=(0.74, 0.74))
        post_z0 = z_surf + 0.024
        post_len = z_post_top - post_z0
        kit.cyl(f"RG_Post_{sv:.0f}", r=0.027, depth=post_len, loc=_ramp_local_to_world(u_gate, vp, (post_z0 + z_post_top) * 0.5, dx, dy), mat=mats["galv_pipe"], verts=14)
        kit.cyl(f"RG_Cap_{sv:.0f}", r=0.031, depth=0.014, loc=_ramp_local_to_world(u_gate, vp, z_post_top + 0.006, dx, dy), mat=mats["dark_steel"], verts=14)
        for hz in (z_center + 0.105, z_center + 0.265):
            kit.cyl(f"RG_Hinge_{sv:.0f}_{hz:.2f}", r=0.017, depth=0.024, loc=_ramp_local_to_world(u_gate, vp - sv * 0.020, hz, dx, dy), mat=mats["dark_steel"], verts=10)
        out_xy = _ramp_local_to_world(u_gate, vp, z_post_top, dx, dy)
        wall_kit._add_outrigger(f"RG_Out_{sv:.0f}", out_xy[0], out_xy[1], z_post_top, perp_axis, 0.084, mats["galv_pipe"])

        # Flanking sandbags tucked neatly beside hinge posts leaving center leaves readable
        for ui, du in enumerate((-0.098, 0.098)):
            ub = u_gate + du
            vb_sand = sv * 0.28
            zb = _ramp_trail_z(ub, vb_sand) + 0.022
            bag = shared.add_sandbag(f"RG_Bag_{sv:.0f}_{ui}", 0.132, 0.104, 0.054, _ramp_local_to_world(ub, vb_sand, zb, dx, dy), 0.0, mats["sandbag"], 8100 + dx * 37 + dy * 61 + ui * 17 + int(sv * 9))
            bag.rotation_euler = slope_euler

    # 3. Double-leaf tubular swing gate leaves (-0.365..-0.022 and +0.022..+0.365)
    z_bot = z_center + 0.068
    z_top = z_center + 0.304
    z_haz = z_center + 0.190
    for sv in (-1.0, 1.0):
        v_out = sv * 0.362
        v_in = sv * 0.024
        v_mid = (v_out + v_in) * 0.5
        leaf_w = abs(v_out - v_in)

        for zb_bar in (z_bot, z_top):
            wall_kit._add_rod(
                f"RG_HBar_{sv:.0f}_{zb_bar:.2f}",
                _ramp_local_to_world(u_gate, v_out, zb_bar, dx, dy),
                _ramp_local_to_world(u_gate, v_in, zb_bar, dx, dy),
                0.0125,
                mats["galv_pipe"],
                verts=10,
            )
        wall_kit._add_rod(
            f"RG_Diag_{sv:.0f}",
            _ramp_local_to_world(u_gate, v_out, z_bot + 0.008, dx, dy),
            _ramp_local_to_world(u_gate, v_in, z_top - 0.008, dx, dy),
            0.0095,
            mats["galv_pipe"],
            verts=8,
        )
        for vv in (v_out, v_in):
            wall_kit._add_rod(
                f"RG_VStile_{sv:.0f}_{vv:.2f}",
                _ramp_local_to_world(u_gate, vv, z_bot, dx, dy),
                _ramp_local_to_world(u_gate, vv, z_top, dx, dy),
                0.0125,
                mats["galv_pipe"],
                verts=10,
            )
        in_xy = _ramp_local_to_world(u_gate, v_in, z_top + 0.010, dx, dy)
        wall_kit._add_outrigger(f"RG_OutIn_{sv:.0f}", in_xy[0], in_xy[1], z_top + 0.010, perp_axis, 0.078, mats["galv_pipe"])

        # Diamond wire mesh across leaf
        va, vb = min(v_out, v_in) + 0.015, max(v_out, v_in) - 0.015
        z_a, z_b = z_bot + 0.006, z_top - 0.006
        step = 0.054
        n_diag = 11
        for k in range(-n_diag, n_diag + 1):
            c1 = va - z_a + k * step
            u0 = max(va, z_a + c1)
            u1 = min(vb, z_b + c1)
            if u1 - u0 > 0.016:
                wall_kit._add_rod(
                    f"RG_MeshA_{sv:.0f}_{k}",
                    _ramp_local_to_world(u_gate, u0, u0 - c1, dx, dy),
                    _ramp_local_to_world(u_gate, u1, u1 - c1, dx, dy),
                    0.0036,
                    mats["wire_metal"],
                    verts=6,
                )
            c2 = va + z_a + k * step
            u0 = max(va, c2 - z_b)
            u1 = min(vb, c2 - z_a)
            if u1 - u0 > 0.016:
                wall_kit._add_rod(
                    f"RG_MeshB_{sv:.0f}_{k}",
                    _ramp_local_to_world(u_gate, u0, c2 - u0, dx, dy),
                    _ramp_local_to_world(u_gate, u1, c2 - u1, dx, dy),
                    0.0036,
                    mats["wire_metal"],
                    verts=6,
                )

        # Mid-height yellow-black hazard bar across leaf
        haz_size = (leaf_w - 0.016, 0.034, 0.042) if across_x else (0.034, leaf_w - 0.016, 0.042)
        kit.box(f"RG_Haz_{sv:.0f}", haz_size, _ramp_local_to_world(u_gate, v_mid, z_haz, dx, dy), mat=mats["hazard_stripes"], bevel=0.004, segs=1)

    # 4. Center latch plate, brass padlock & drop-bolt rods
    latch_size = (0.082, 0.042, 0.040) if across_x else (0.042, 0.082, 0.040)
    pad_size = (0.026, 0.018, 0.034) if across_x else (0.018, 0.026, 0.034)
    du_front = 0.024 if (dx == 1 or dy == 1) else -0.024
    kit.box("RG_LatchPlate", latch_size, _ramp_local_to_world(u_gate, 0.0, z_haz, dx, dy), mat=mats["dark_steel"], bevel=0.004, segs=1)
    kit.box("RG_Padlock", pad_size, _ramp_local_to_world(u_gate + du_front, 0.0, z_haz - 0.026, dx, dy), mat=mats["brass"], bevel=0.003, segs=1)
    for dv in (-0.015, 0.015):
        wall_kit._add_rod(
            f"RG_DropRod_{dv:.3f}",
            _ramp_local_to_world(u_gate, dv, z_center + 0.028, dx, dy),
            _ramp_local_to_world(u_gate, dv, z_bot + 0.028, dx, dy),
            0.0055,
            mats["dark_steel"],
            verts=6,
        )

    # 5. Three continuous upper barbed-wire strands + compact X-barbs strictly inside |v| <= 0.45
    for si, (du, dz) in enumerate(((-0.072, 0.064), (0.0, 0.030), (0.072, 0.064))):
        sb_z = z_post_top + dz
        wall_kit._add_rod(
            f"RG_BW_{si}",
            _ramp_local_to_world(u_gate + du, -0.45, sb_z, dx, dy),
            _ramp_local_to_world(u_gate + du, 0.45, sb_z, dx, dy),
            0.0046,
            mats["wire_metal"],
            verts=6,
        )
        for bi in range(1, 9):
            vb = -0.45 + 0.90 * (bi / 9.0)
            bx, by, bz = _ramp_local_to_world(u_gate + du, vb, sb_z, dx, dy)
            wall_kit._add_rod(f"RG_BarbA_{si}_{bi}", (bx - 0.010, by - 0.010, bz - 0.010), (bx + 0.010, by + 0.010, bz + 0.010), 0.0030, mats["wire_metal"], verts=5)
            wall_kit._add_rod(f"RG_BarbB_{si}_{bi}", (bx + 0.010, by - 0.010, bz - 0.010), (bx - 0.010, by + 0.010, bz + 0.010), 0.0030, mats["wire_metal"], verts=5)

    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
