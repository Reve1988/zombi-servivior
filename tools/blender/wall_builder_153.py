"""High-detail #153 Barricade Wall (방벽 Lv.1~3 x 16 connection masks = 48 sprites) builder.

Faithful to share/design/barricade_wall/barricade_wall_lv1..3_{cross,horizontal,vertical}_concept.jpg:
  - Bitmask convention (matches js/renderer-structures.js getWallConnectMask):
      N = 1 (+Y), E = 2 (+X), S = 4 (-Y), W = 8 (-X)
  - Lv.1 (철조망, wall_lv1_m0..15): Concrete trapezoid footings, weathered tubular steel posts
      with 3 rail clamps & 3 pipe rails, top Y/X outriggers + 3 taut barbed-wire strands w/ X-barbs,
      3D diamond chain-link wire mesh, and stacked burlap base sandbags.
  - Lv.2 (헤스코 방벽, wall_m0..15): Dark-steel curb frame, khaki-tan geotextile HESCO gabion baskets,
      external galvanized square wire-mesh cages, corner helical spring joiners, vertical bolted steel
      U-channel stiffener ribs, steel top collars, and plump stacked crown sandbags.
  - Lv.3 (강철 콘크리트 방벽, wall_lv3_m0..15): Precast warm-grey concrete bastion pier + wings,
      flared Jersey-barrier skirts w/ angled buttresses & drainage slots, bolted steel side armor plates,
      recessed ochre-amber warning stripe, chamfered caps, and U-shaped steel crane lifting lugs.
  - Semantic color rule: requiresPower = false -> 0px powered cyan (#5EF2FF).
  - Canvas: 120x132 logical px (480x528 native 4x WebP, origin 60,86).
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import battery_builder_153 as shared


def build_wall_materials(prefix="Wall"):
    mats = shared.build_infra_materials(prefix)

    # Neutral-warm galvanized steel wire & pipe (zero cyan tint, neutral edge highlight)
    m, nb, bsdf = kit.new_material(f"{prefix}_GalvPipe")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.2), 0.30, 0.70), kit.hex_lin("#585D63"), kit.hex_lin("#7A8087"))
    rust = nb.mr(nb.noise(co, 4.5, 2.5), 0.62, 0.78, 0.0, 0.55)
    base = nb.mix(rust, base, kit.hex_lin("#6F4731"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#A7ACB2"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.45, 0.0), base, kit.hex_lin("#222426"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.46)
    kit.bsdf_set(bsdf, "Metallic", 0.52)
    mats["galv_pipe"] = m

    # Bright neutral wire mesh / barbed wire / crane lug metal (zero cyan!)
    m, nb, bsdf = kit.new_material(f"{prefix}_WireMetal")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.6, 2.0), 0.32, 0.68), kit.hex_lin("#696D72"), kit.hex_lin("#8F949A"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.42)
    kit.bsdf_set(bsdf, "Metallic", 0.58)
    mats["wire_metal"] = m

    # Warm khaki-tan HESCO geotextile basket liner
    m, nb, bsdf = kit.new_material(f"{prefix}_HescoLiner")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.5, 2.2), 0.30, 0.72), kit.hex_lin("#827359"), kit.hex_lin("#A49474"))
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#383124"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.88)
    weave = nb.math(
        "ADD",
        nb.noise(nb.vmath("MULTIPLY", co, (26.0, 5.0, 5.0)), 1.0),
        nb.noise(nb.vmath("MULTIPLY", co, (5.0, 26.0, 5.0)), 1.0),
    )
    nb.links.new(nb.bump(weave, 0.18, 0.006), bsdf.inputs["Normal"])
    mats["hesco_liner"] = m

    # Precast Lv.3 weathered warm-grey concrete (chipped highlights, hairline cracks)
    m, nb, bsdf = kit.new_material(f"{prefix}_PrecastConcrete")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 1.9, 2.4), 0.30, 0.72), kit.hex_lin("#7E7970"), kit.hex_lin("#9F998E"))
    crack = nb.mr(nb.voronoi(co, 2.6, "DISTANCE_TO_EDGE"), 0.0, 0.015, 1.0, 0.0)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.50), base, kit.hex_lin("#3D3A34"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#C4BDB0"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.50, 0.0), base, kit.hex_lin("#292723"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.84)
    nb.links.new(nb.bump(nb.noise(co, 13.0, 2.0), 0.10, 0.008), bsdf.inputs["Normal"])
    mats["precast_conc"] = m

    # Lv.3 bolted side armor plate steel (warm slate-grey, zero cyan specular)
    m, nb, bsdf = kit.new_material(f"{prefix}_ArmorPlate")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.4, 2.0), 0.30, 0.70), kit.hex_lin("#565B61"), kit.hex_lin("#6F757C"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.32)
    base = nb.mix(edge, base, kit.hex_lin("#9BA0A6"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.48, 0.0), base, kit.hex_lin("#222427"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.50)
    kit.bsdf_set(bsdf, "Metallic", 0.46)
    mats["armor_plate"] = m

    # Lv.3 matte ochre-amber tactical warning stripe (#B87E24 .. #D99B34)
    m, nb, bsdf = kit.new_material(f"{prefix}_OchreStripe")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.5, 2.0), 0.30, 0.70), kit.hex_lin("#B57C22"), kit.hex_lin("#D99B34"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.62)
    mats["ochre_stripe"] = m

    return mats


def _new_subcol(scene, name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def _collect_new(before_objs, target_col):
    for obj in list(bpy.data.objects):
        if obj not in before_objs:
            for c in list(obj.users_collection):
                c.objects.unlink(obj)
            target_col.objects.link(obj)


def _add_rod(name, p0, p1, radius, mat, verts=8):
    v0, v1 = Vector(p0), Vector(p1)
    vec = v1 - v0
    if vec.length < 1e-4:
        return None
    return kit.cyl(
        name,
        r=radius,
        depth=vec.length,
        loc=(v0 + v1) * 0.5,
        rot=vec.normalized().to_track_quat("Z", "Y").to_euler(),
        mat=mat,
        verts=verts,
        smooth=False,
    )


def _add_outrigger(prefix, cx, cy, z_top, perp_axis, span, mat, is_x4=False):
    """V-shaped or 4-prong X-shaped barbed-wire outrigger prongs atop a post."""
    r_arm = 0.014
    z_end = z_top + 0.075
    if is_x4:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                _add_rod(f"{prefix}_X_{sx}_{sy}", (cx, cy, z_top - 0.005), (cx + sx * span * 0.76, cy + sy * span * 0.76, z_end), r_arm, mat, verts=8)
    elif perp_axis == "y":
        for sy in (-1.0, 1.0):
            _add_rod(f"{prefix}_Y_{sy}", (cx, cy, z_top - 0.005), (cx, cy + sy * span, z_end), r_arm, mat, verts=8)
    else:
        for sx in (-1.0, 1.0):
            _add_rod(f"{prefix}_X_{sx}", (cx, cy, z_top - 0.005), (cx + sx * span, cy, z_end), r_arm, mat, verts=8)


def _add_chainlink_panel(prefix, u0, u1, z0, z1, axis_dir, mat, step=0.056):
    """Crisscrossing diagonal diamond chain-link rods along center plane."""
    is_x = axis_dir in ("E", "W")
    sign = 1.0 if axis_dir in ("E", "N") else -1.0
    length = abs(u1 - u0)
    height = z1 - z0
    n_diag = max(2, int(round((length + height) / step)))
    min_u, max_u = min(u0, u1), max(u0, u1)
    # Family A: dz/du = +1 (in unsigned u) -> intersect [min_u, max_u] x [z0, z1]
    for k in range(-n_diag, n_diag + 1):
        c = min_u - z0 + k * step
        ua = max(min_u, z0 + c)
        ub = min(max_u, z1 + c)
        if ub - ua > 0.02:
            za, zb = ua - c, ub - c
            p0 = (sign * ua, 0.0, za) if is_x else (0.0, sign * ua, za)
            p1 = (sign * ub, 0.0, zb) if is_x else (0.0, sign * ub, zb)
            _add_rod(f"{prefix}_A_{k}", p0, p1, 0.0040, mat, verts=6)
        # Family B: z + u = c2
        c2 = min_u + z0 + k * step
        ua = max(min_u, c2 - z1)
        ub = min(max_u, c2 - z0)
        if ub - ua > 0.02:
            za, zb = c2 - ua, c2 - ub
            p0 = (sign * ua, 0.0, za) if is_x else (0.0, sign * ua, za)
            p1 = (sign * ub, 0.0, zb) if is_x else (0.0, sign * ub, zb)
            _add_rod(f"{prefix}_B_{k}", p0, p1, 0.0040, mat, verts=6)


def _add_barbed_wires(prefix, u0, u1, axis_dir, mat, span=0.088):
    """3 horizontal barbed-wire strands + small X-barbs along upper outrigger zone."""
    is_x = axis_dir in ("E", "W")
    sign = 1.0 if axis_dir in ("E", "N") else -1.0
    strands = ((-span * 0.92, 0.440), (0.0, 0.405), (span * 0.92, 0.440))
    for si, (off, sz) in enumerate(strands):
        p0 = (sign * u0, off, sz) if is_x else (off, sign * u0, sz)
        p1 = (sign * u1, off, sz) if is_x else (off, sign * u1, sz)
        _add_rod(f"{prefix}_Strand_{si}", p0, p1, 0.0048, mat, verts=6)
        # Compact X-barbs every ~0.105 BU
        n_b = max(2, int((u1 - u0) / 0.105))
        for bi in range(1, n_b):
            u = u0 + (u1 - u0) * (bi / n_b)
            bx, by = (sign * u, off) if is_x else (off, sign * u)
            _add_rod(f"{prefix}_BarbA_{si}_{bi}", (bx - 0.011, by - 0.011, sz - 0.011), (bx + 0.011, by + 0.011, sz + 0.011), 0.0032, mat, verts=5)
            _add_rod(f"{prefix}_BarbB_{si}_{bi}", (bx + 0.011, by - 0.011, sz - 0.011), (bx - 0.011, by + 0.011, sz + 0.011), 0.0032, mat, verts=5)


def _add_arm_wire_mesh_face(prefix, center_pt, u_vec, v_vec, half_u, half_v, nu, nv, mat):
    """Builds a rectangular welded wire-mesh cage face along u_vec x v_vec."""
    c = Vector(center_pt)
    uv, vv = Vector(u_vec), Vector(v_vec)
    for i in range(nu + 1):
        fu = -half_u + (2.0 * half_u * i) / max(1, nu)
        p0 = c + uv * fu - vv * half_v
        p1 = c + uv * fu + vv * half_v
        _add_rod(f"{prefix}_U_{i}", p0, p1, 0.0040, mat, verts=6)
    for j in range(nv + 1):
        fv = -half_v + (2.0 * half_v * j) / max(1, nv)
        p0 = c - uv * half_u + vv * fv
        p1 = c + uv * half_u + vv * fv
        _add_rod(f"{prefix}_V_{j}", p0, p1, 0.0040, mat, verts=6)


def _add_coil_column(prefix, x, y, z0, z1, mat, n_rings=11):
    """Vertical helical HESCO coil joiner rings along basket corner seam."""
    for i in range(n_rings):
        rz = z0 + (z1 - z0) * (i / max(1, n_rings - 1))
        kit.cyl(f"{prefix}_{i}", r=0.016, r2=0.016, depth=0.006, loc=(x, y, rz), mat=mat, verts=10, smooth=False)


def _add_crane_lug(name, cx, cy, z_top, orient_axis, mat):
    """Steel U-shaped crane lifting loop protruding from Lv.3 concrete top cap."""
    r = 0.0085
    if orient_axis == "x":
        pts = [(cx - 0.022, cy, z_top - 0.004), (cx - 0.022, cy, z_top + 0.026), (cx + 0.022, cy, z_top + 0.026), (cx + 0.022, cy, z_top - 0.004)]
    else:
        pts = [(cx, cy - 0.022, z_top - 0.004), (cx, cy - 0.022, z_top + 0.026), (cx, cy + 0.022, z_top + 0.026), (cx, cy + 0.022, z_top - 0.004)]
    shared.add_pipe_path(name, pts, r, mat, verts=8)


def _build_lv1_scene(scene, mats):
    """Populates collection-segmented Lv.1 barbed-wire fence geometry."""
    c_common = _new_subcol(scene, "Common")
    c_ew = _new_subcol(scene, "Center_EW")
    c_ns = _new_subcol(scene, "Center_NS")
    c_4w = _new_subcol(scene, "Center_4Way")
    c_solo = _new_subcol(scene, "Solo_M0")
    arms = {d: _new_subcol(scene, f"Arm_{d}") for d in ("N", "E", "S", "W")}

    # Common center concrete footing + main steel post + 3 pipe clamp collars
    before = set(bpy.data.objects)
    kit.box("Lv1_CFoot", (0.20, 0.20, 0.056), (0.0, 0.0, 0.028), mat=mats["precast_conc"], bevel=0.008, segs=2, taper_top=(0.74, 0.74))
    kit.cyl("Lv1_CPost", r=0.032, depth=0.335, loc=(0.0, 0.0, 0.212), mat=mats["galv_pipe"], verts=14)
    kit.cyl("Lv1_CCap", r=0.036, depth=0.016, loc=(0.0, 0.0, 0.376), mat=mats["dark_steel"], verts=14)
    for rz in (0.095, 0.215, 0.335):
        kit.cyl(f"Lv1_CCollar_{rz:.2f}", r=0.041, depth=0.032, loc=(0.0, 0.0, rz), mat=mats["dark_steel"], verts=14)
    _collect_new(before, c_common)

    # Center outriggers for EW, NS, 4-Way
    for col_obj, axis, is_x4 in ((c_ew, "y", False), (c_ns, "x", False), (c_4w, "y", True)):
        before = set(bpy.data.objects)
        _add_outrigger(f"Lv1_Out_{col_obj.name}", 0.0, 0.0, 0.375, axis, 0.088, mats["galv_pipe"], is_x4=is_x4)
        _collect_new(before, col_obj)

    # 4 directional arms reaching +-0.506
    for idx_d, d in enumerate(("N", "E", "S", "W")):
        is_x = d in ("E", "W")
        sign = 1.0 if d in ("E", "N") else -1.0
        before = set(bpy.data.objects)

        # Outer footing & outer steel post near tile edge (u = 0.455)
        u_post = sign * 0.455
        px, py = (u_post, 0.0) if is_x else (0.0, u_post)
        kit.box(f"Lv1_Foot_{d}", (0.18, 0.18, 0.052), (px, py, 0.026), mat=mats["precast_conc"], bevel=0.007, segs=2, taper_top=(0.74, 0.74))
        kit.cyl(f"Lv1_Post_{d}", r=0.027, depth=0.33, loc=(px, py, 0.21), mat=mats["galv_pipe"], verts=12)
        kit.cyl(f"Lv1_PostCap_{d}", r=0.031, depth=0.014, loc=(px, py, 0.374), mat=mats["dark_steel"], verts=12)
        for rz in (0.095, 0.215, 0.335):
            kit.cyl(f"Lv1_PCol_{d}_{rz:.2f}", r=0.035, depth=0.028, loc=(px, py, rz), mat=mats["dark_steel"], verts=12)
            p0 = (sign * 0.02, 0.0, rz) if is_x else (0.0, sign * 0.02, rz)
            p1 = (sign * 0.506, 0.0, rz) if is_x else (0.0, sign * 0.506, rz)
            _add_rod(f"Lv1_Rail_{d}_{rz:.2f}", p0, p1, 0.015, mats["galv_pipe"], verts=10)

        _add_outrigger(f"Lv1_PostOut_{d}", px, py, 0.372, "y" if is_x else "x", 0.088, mats["galv_pipe"], is_x4=False)
        _add_chainlink_panel(f"Lv1_Mesh_{d}", 0.04, 0.43, 0.095, 0.332, d, mats["wire_metal"], step=0.062)
        _add_barbed_wires(f"Lv1_BW_{d}", 0.0, 0.506, d, mats["wire_metal"], span=0.086)

        # Flanking plump sandbags along lower frame
        for s_side in (-0.095, 0.095):
            for bi, u_bag in enumerate((0.175, 0.340)):
                bx = sign * u_bag if is_x else s_side
                by = s_side if is_x else sign * u_bag
                rz_bag = 0.0 if is_x else math.pi * 0.5
                shared.add_sandbag(f"Lv1_Bag_{d}_{s_side:.2f}_{bi}", 0.155, 0.118, 0.064, (bx, by, 0.030), rz_bag, mats["sandbag"], 4100 + idx_d * 50 + bi * 7 + int(s_side * 100))

        _collect_new(before, arms[d])

    # Solo m0 compact self-contained section (EW orientation)
    before = set(bpy.data.objects)
    for sx in (-0.31, 0.31):
        kit.box(f"Lv1_SoloFoot_{sx}", (0.18, 0.18, 0.052), (sx, 0.0, 0.026), mat=mats["precast_conc"], bevel=0.007, segs=2, taper_top=(0.74, 0.74))
        kit.cyl(f"Lv1_SoloPost_{sx}", r=0.027, depth=0.33, loc=(sx, 0.0, 0.21), mat=mats["galv_pipe"], verts=12)
        kit.cyl(f"Lv1_SoloCap_{sx}", r=0.031, depth=0.014, loc=(sx, 0.0, 0.374), mat=mats["dark_steel"], verts=12)
        _add_outrigger(f"Lv1_SoloOut_{sx}", sx, 0.0, 0.372, "y", 0.088, mats["galv_pipe"])
        for rz in (0.095, 0.215, 0.335):
            kit.cyl(f"Lv1_SoloCol_{sx}_{rz:.2f}", r=0.035, depth=0.028, loc=(sx, 0.0, rz), mat=mats["dark_steel"], verts=12)
    for rz in (0.095, 0.215, 0.335):
        _add_rod(f"Lv1_SoloRail_{rz:.2f}", (-0.31, 0.0, rz), (0.31, 0.0, rz), 0.015, mats["galv_pipe"], verts=10)
    _add_chainlink_panel("Lv1_SoloMeshL", 0.03, 0.29, 0.095, 0.332, "W", mats["wire_metal"], step=0.062)
    _add_chainlink_panel("Lv1_SoloMeshR", 0.03, 0.29, 0.095, 0.332, "E", mats["wire_metal"], step=0.062)
    _add_barbed_wires("Lv1_SoloBWL", 0.0, 0.32, "W", mats["wire_metal"], span=0.086)
    _add_barbed_wires("Lv1_SoloBWR", 0.0, 0.32, "E", mats["wire_metal"], span=0.086)
    for sy in (-0.095, 0.095):
        for bi, bx in enumerate((-0.155, 0.155)):
            shared.add_sandbag(f"Lv1_SoloBag_{sy:.2f}_{bi}", 0.155, 0.118, 0.064, (bx, sy, 0.030), 0.0, mats["sandbag"], 4900 + bi * 13 + int(sy * 100))
    _collect_new(before, c_solo)

    return c_common, arms, {}, c_ew, c_ns, c_4w, c_solo


def _build_lv2_scene(scene, mats):
    """Populates collection-segmented Lv.2 HESCO gabion basket wall geometry."""
    c_common = _new_subcol(scene, "Common")
    c_ew = _new_subcol(scene, "Center_EW")
    c_ns = _new_subcol(scene, "Center_NS")
    arms = {d: _new_subcol(scene, f"Arm_{d}") for d in ("N", "E", "S", "W")}
    closed = {d: _new_subcol(scene, f"Closed_{d}") for d in ("N", "E", "S", "W")}

    # Center HESCO gabion cell (0.42 x 0.42) + bottom steel curb + top rim + corner coils
    before = set(bpy.data.objects)
    kit.box("Lv2_CBase", (0.47, 0.47, 0.048), (0.0, 0.0, 0.024), mat=mats["dark_steel"], bevel=0.008, segs=2)
    kit.box("Lv2_CGabion", (0.42, 0.42, 0.285), (0.0, 0.0, 0.188), mat=mats["hesco_liner"], bevel=0.012, segs=2)
    kit.box("Lv2_CRim", (0.44, 0.44, 0.026), (0.0, 0.0, 0.328), mat=mats["steel_grey"], bevel=0.005, segs=2)
    for sx in (-0.212, 0.212):
        for sy in (-0.212, 0.212):
            _add_coil_column(f"Lv2_CCoil_{sx:.2f}_{sy:.2f}", sx, sy, 0.055, 0.320, mats["wire_metal"], n_rings=10)
    # 2x2 base crown sandbags on center cell
    for ix, ox in enumerate((-0.095, 0.095)):
        for iy, oy in enumerate((-0.095, 0.095)):
            shared.add_sandbag(f"Lv2_CBag1_{ix}_{iy}", 0.178, 0.152, 0.074, (ox, oy, 0.358), 0.0, mats["sandbag"], 5100 + ix * 17 + iy * 23)
    _collect_new(before, c_common)

    # Ridge sandbags oriented nicely for EW vs NS/Cross
    before = set(bpy.data.objects)
    for k, (ox, oy) in enumerate(((-0.088, 0.0), (0.088, 0.0))):
        shared.add_sandbag(f"Lv2_CRidgeEW_{k}", 0.165, 0.175, 0.070, (ox, oy, 0.410), math.pi * 0.5, mats["sandbag"], 5200 + k * 19)
    _collect_new(before, c_ew)
    before = set(bpy.data.objects)
    for k, (ox, oy) in enumerate(((0.0, -0.088), (0.0, 0.088))):
        shared.add_sandbag(f"Lv2_CRidgeNS_{k}", 0.165, 0.175, 0.070, (ox, oy, 0.410), 0.0, mats["sandbag"], 5250 + k * 19)
    _collect_new(before, c_ns)

    # Unconnected center faces (wire mesh + bolted vertical U-channel stiffener)
    for d in ("N", "E", "S", "W"):
        is_x = d in ("E", "W")
        sign = 1.0 if d in ("E", "N") else -1.0
        before = set(bpy.data.objects)
        if is_x:
            _add_arm_wire_mesh_face(f"Lv2_CMesh_{d}", (sign * 0.214, 0.0, 0.186), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 0.195, 0.125, 6, 4, mats["wire_metal"])
            kit.box(f"Lv2_CRib_{d}", (0.032, 0.044, 0.275), (sign * 0.222, 0.0, 0.185), mat=mats["dark_steel"], bevel=0.004, segs=1)
        else:
            _add_arm_wire_mesh_face(f"Lv2_CMesh_{d}", (0.0, sign * 0.214, 0.186), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.195, 0.125, 6, 4, mats["wire_metal"])
            kit.box(f"Lv2_CRib_{d}", (0.044, 0.032, 0.275), (0.0, sign * 0.222, 0.185), mat=mats["dark_steel"], bevel=0.004, segs=1)
        _collect_new(before, closed[d])

    # Connected HESCO arms extending to +-0.506
    for idx_d, d in enumerate(("N", "E", "S", "W")):
        is_x = d in ("E", "W")
        sign = 1.0 if d in ("E", "N") else -1.0
        arm_len = 0.312
        u_mid = sign * 0.350
        cx, cy = (u_mid, 0.0) if is_x else (0.0, u_mid)
        sx, sy = (arm_len, 0.38) if is_x else (0.38, arm_len)
        before = set(bpy.data.objects)

        kit.box(f"Lv2_ABase_{d}", (arm_len + 0.015 if is_x else 0.43, 0.43 if is_x else arm_len + 0.015, 0.046), (cx, cy, 0.023), mat=mats["dark_steel"], bevel=0.007, segs=2)
        kit.box(f"Lv2_AGab_{d}", (sx, sy, 0.278), (cx, cy, 0.184), mat=mats["hesco_liner"], bevel=0.010, segs=2)
        kit.box(f"Lv2_ARim_{d}", (arm_len + 0.006 if is_x else 0.398, 0.398 if is_x else arm_len + 0.006, 0.024), (cx, cy, 0.324), mat=mats["steel_grey"], bevel=0.004, segs=2)

        for s_perp in (-1.0, 1.0):
            if is_x:
                _add_arm_wire_mesh_face(f"Lv2_AMesh_{d}_{s_perp:.0f}", (cx, s_perp * 0.193, 0.184), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.145, 0.122, 5, 4, mats["wire_metal"])
                kit.box(f"Lv2_ARib_{d}_{s_perp:.0f}", (0.042, 0.032, 0.270), (sign * 0.335, s_perp * 0.200, 0.182), mat=mats["dark_steel"], bevel=0.004, segs=1)
                kit.cyl(f"Lv2_ARibBoltT_{d}_{s_perp:.0f}", r=0.007, depth=0.012, loc=(sign * 0.335, s_perp * 0.218, 0.275), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel_grey"], verts=6)
                kit.cyl(f"Lv2_ARibBoltB_{d}_{s_perp:.0f}", r=0.007, depth=0.012, loc=(sign * 0.335, s_perp * 0.218, 0.115), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel_grey"], verts=6)
                _add_coil_column(f"Lv2_ACoil_{d}_{s_perp:.0f}", sign * 0.494, s_perp * 0.193, 0.055, 0.315, mats["wire_metal"], n_rings=10)
            else:
                _add_arm_wire_mesh_face(f"Lv2_AMesh_{d}_{s_perp:.0f}", (s_perp * 0.193, cy, 0.184), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 0.145, 0.122, 5, 4, mats["wire_metal"])
                kit.box(f"Lv2_ARib_{d}_{s_perp:.0f}", (0.032, 0.042, 0.270), (s_perp * 0.200, sign * 0.335, 0.182), mat=mats["dark_steel"], bevel=0.004, segs=1)
                kit.cyl(f"Lv2_ARibBoltT_{d}_{s_perp:.0f}", r=0.007, depth=0.012, loc=(s_perp * 0.218, sign * 0.335, 0.275), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=6)
                kit.cyl(f"Lv2_ARibBoltB_{d}_{s_perp:.0f}", r=0.007, depth=0.012, loc=(s_perp * 0.218, sign * 0.335, 0.115), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=6)
                _add_coil_column(f"Lv2_ACoil_{d}_{s_perp:.0f}", s_perp * 0.193, sign * 0.494, 0.055, 0.315, mats["wire_metal"], n_rings=10)

        # 2x2 sandbags crowning each HESCO arm
        for off_p in (-0.092, 0.092):
            for bi, u_b in enumerate((0.265, 0.415)):
                bx = sign * u_b if is_x else off_p
                by = off_p if is_x else sign * u_b
                shared.add_sandbag(f"Lv2_ABag_{d}_{off_p:.2f}_{bi}", 0.165, 0.142, 0.068, (bx, by, 0.352), 0.0 if is_x else math.pi * 0.5, mats["sandbag"], 5400 + idx_d * 40 + bi * 11 + int(off_p * 100))

        _collect_new(before, arms[d])

    return c_common, arms, closed, c_ew, c_ns, None, None


def _build_lv3_scene(scene, mats):
    """Populates collection-segmented Lv.3 steel-reinforced concrete bastion wall geometry."""
    c_common = _new_subcol(scene, "Common")
    arms = {d: _new_subcol(scene, f"Arm_{d}") for d in ("N", "E", "S", "W")}
    closed = {d: _new_subcol(scene, f"Closed_{d}") for d in ("N", "E", "S", "W")}

    # Center Precast Concrete Bastion Pier (taller monument silhouette + flared Jersey base + lifting lugs)
    before = set(bpy.data.objects)
    kit.box("Lv3_CSkirt", (0.52, 0.52, 0.145), (0.0, 0.0, 0.072), mat=mats["precast_conc"], bevel=0.014, segs=2, taper_top=(0.82, 0.82))
    kit.box("Lv3_CShaft", (0.41, 0.41, 0.315), (0.0, 0.0, 0.300), mat=mats["precast_conc"], bevel=0.012, segs=2)
    kit.box("Lv3_COchre", (0.418, 0.418, 0.036), (0.0, 0.0, 0.315), mat=mats["ochre_stripe"], bevel=0.003, segs=1)
    kit.box("Lv3_CSeam", (0.415, 0.415, 0.010), (0.0, 0.0, 0.375), mat=mats["dark_steel"], bevel=0.002, segs=1)
    kit.box("Lv3_CCap", (0.46, 0.46, 0.068), (0.0, 0.0, 0.492), mat=mats["precast_conc"], bevel=0.014, segs=2)
    for sx in (-0.11, 0.11):
        _add_crane_lug(f"Lv3_CLug_{sx:.2f}", sx, -0.02 * sx, 0.526, "x", mats["wire_metal"])
    _collect_new(before, c_common)

    # Unconnected bastion pier skirt buttresses & recessed drainage slot
    for d in ("N", "E", "S", "W"):
        is_x = d in ("E", "W")
        sign = 1.0 if d in ("E", "N") else -1.0
        before = set(bpy.data.objects)
        for off_p in (-0.135, 0.135):
            if is_x:
                kit.box(f"Lv3_CBut_{d}_{off_p:.2f}", (0.055, 0.044, 0.145), (sign * 0.242, off_p, 0.072), rot=(0.0, sign * 0.24, 0.0), mat=mats["precast_conc"], bevel=0.006, segs=1)
            else:
                kit.box(f"Lv3_CBut_{d}_{off_p:.2f}", (0.044, 0.055, 0.145), (off_p, sign * 0.242, 0.072), rot=(-sign * 0.24, 0.0, 0.0), mat=mats["precast_conc"], bevel=0.006, segs=1)
        if is_x:
            kit.box(f"Lv3_CSlot_{d}", (0.030, 0.14, 0.026), (sign * 0.254, 0.0, 0.014), mat=mats["dark_steel"], bevel=0.002, segs=1)
        else:
            kit.box(f"Lv3_CSlot_{d}", (0.14, 0.030, 0.026), (0.0, sign * 0.254, 0.014), mat=mats["dark_steel"], bevel=0.002, segs=1)
        _collect_new(before, closed[d])

    # Connected precast concrete wings (+ bolted steel side armor plates + Jersey buttresses + U lifting lugs)
    for d in ("N", "E", "S", "W"):
        is_x = d in ("E", "W")
        sign = 1.0 if d in ("E", "N") else -1.0
        arm_len = 0.312
        u_mid = sign * 0.350
        cx, cy = (u_mid, 0.0) if is_x else (0.0, u_mid)
        before = set(bpy.data.objects)

        kit.box(f"Lv3_ASkirt_{d}", (arm_len if is_x else 0.45, 0.45 if is_x else arm_len, 0.138), (cx, cy, 0.069), mat=mats["precast_conc"], bevel=0.012, segs=2, taper_top=(1.0 if is_x else 0.74, 0.74 if is_x else 1.0))
        kit.box(f"Lv3_ACore_{d}", (arm_len if is_x else 0.31, 0.31 if is_x else arm_len, 0.225), (cx, cy, 0.250), mat=mats["precast_conc"], bevel=0.008, segs=2)
        kit.box(f"Lv3_AOchre_{d}", (arm_len + 0.002 if is_x else 0.342, 0.342 if is_x else arm_len + 0.002, 0.030), (cx, cy, 0.275), mat=mats["ochre_stripe"], bevel=0.003, segs=1)
        kit.box(f"Lv3_ACap_{d}", (arm_len if is_x else 0.36, 0.36 if is_x else arm_len, 0.066), (cx, cy, 0.396), mat=mats["precast_conc"], bevel=0.012, segs=2)

        for s_perp in (-1.0, 1.0):
            # Segmented bolted steel armor plates above & below the ochre warning stripe
            for pz, ph in ((0.198, 0.105), (0.324, 0.056)):
                if is_x:
                    kit.box(f"Lv3_APlate_{d}_{s_perp:.0f}_{pz:.2f}", (arm_len - 0.018, 0.024, ph), (cx, s_perp * 0.160, pz), mat=mats["armor_plate"], bevel=0.004, segs=1)
                else:
                    kit.box(f"Lv3_APlate_{d}_{s_perp:.0f}_{pz:.2f}", (0.024, arm_len - 0.018, ph), (s_perp * 0.160, cy, pz), mat=mats["armor_plate"], bevel=0.004, segs=1)
            # Corner bolts on lower steel armor plate + angled concrete buttress ribs + drainage slot
            for bu in (0.24, 0.44):
                if is_x:
                    kit.cyl(f"Lv3_ABolt_{d}_{s_perp:.0f}_{bu:.2f}", r=0.006, depth=0.010, loc=(sign * bu, s_perp * 0.172, 0.228), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["wire_metal"], verts=6)
                    kit.box(f"Lv3_ABut_{d}_{s_perp:.0f}_{bu:.2f}", (0.044, 0.052, 0.142), (sign * bu, s_perp * 0.205, 0.070), rot=(-s_perp * 0.24, 0.0, 0.0), mat=mats["precast_conc"], bevel=0.005, segs=1)
                else:
                    kit.cyl(f"Lv3_ABolt_{d}_{s_perp:.0f}_{bu:.2f}", r=0.006, depth=0.010, loc=(s_perp * 0.172, sign * bu, 0.228), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["wire_metal"], verts=6)
                    kit.box(f"Lv3_ABut_{d}_{s_perp:.0f}_{bu:.2f}", (0.052, 0.044, 0.142), (s_perp * 0.205, sign * bu, 0.070), rot=(0.0, s_perp * 0.24, 0.0), mat=mats["precast_conc"], bevel=0.005, segs=1)
            if is_x:
                kit.box(f"Lv3_ASlot_{d}_{s_perp:.0f}", (0.12, 0.030, 0.024), (cx, s_perp * 0.220, 0.013), mat=mats["dark_steel"], bevel=0.002, segs=1)
            else:
                kit.box(f"Lv3_ASlot_{d}_{s_perp:.0f}", (0.030, 0.12, 0.024), (s_perp * 0.220, cy, 0.013), mat=mats["dark_steel"], bevel=0.002, segs=1)

        # Twin crane lifting lugs atop wing concrete cap
        for lu in (0.285, 0.425):
            lx, ly = (sign * lu, 0.0) if is_x else (0.0, sign * lu)
            _add_crane_lug(f"Lv3_ALug_{d}_{lu:.2f}", lx, ly, 0.429, "x" if is_x else "y", mats["wire_metal"])

        _collect_new(before, arms[d])

    return c_common, arms, closed, None, None, None, None


def render_wall_level_masks(lv, setup_sprite_scene, add_shadow_catcher, out_dir, asset_rel):
    """Renders all 16 neighbor-connection masks (m0..m15) for wall tier lv (1..3)."""
    log_w, log_h, origin_x, origin_y = 120, 132, 60, 86
    scene = setup_sprite_scene(log_w, log_h, origin_y, samples=96)
    mats = build_wall_materials(f"W{lv}")
    add_shadow_catcher(size=2.5)

    if lv <= 1:
        c_common, arms, closed, c_ew, c_ns, c_4w, c_solo = _build_lv1_scene(scene, mats)
        key_prefix = "wall_lv1_m"
    elif lv == 2:
        c_common, arms, closed, c_ew, c_ns, c_4w, c_solo = _build_lv2_scene(scene, mats)
        key_prefix = "wall_m"
    else:
        c_common, arms, closed, c_ew, c_ns, c_4w, c_solo = _build_lv3_scene(scene, mats)
        key_prefix = "wall_lv3_m"

    out = {}
    bit_map = (("N", 1), ("E", 2), ("S", 4), ("W", 8))

    for mask in range(16):
        is_solo = (mask == 0)
        c_common.hide_render = (lv <= 1 and is_solo)

        for d, bit in bit_map:
            has_arm = bool(mask & bit)
            arms[d].hide_render = not has_arm
            if d in closed:
                closed[d].hide_render = has_arm

        if lv <= 1:
            is_pure_ew = mask in (2, 8, 10)
            is_pure_ns = mask in (1, 4, 5)
            c_ew.hide_render = (is_solo or not is_pure_ew)
            c_ns.hide_render = (is_solo or not is_pure_ns)
            c_4w.hide_render = (is_solo or is_pure_ew or is_pure_ns)
            c_solo.hide_render = not is_solo
        elif lv == 2:
            is_ns = bool((mask & 5) and not (mask & 10))
            c_ew.hide_render = is_ns
            c_ns.hide_render = not is_ns

        bpy.context.view_layer.update()
        key = f"{key_prefix}{mask}"
        scene.render.filepath = os.path.join(out_dir, f"{key}.webp")
        bpy.ops.render.render(write_still=True)
        out[key] = {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}

    return out
