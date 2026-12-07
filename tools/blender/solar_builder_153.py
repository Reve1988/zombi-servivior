"""High-detail #153 Solar Panel Lv.1~3 procedural miniature builder faithful to share/design/solar/solar_lv1..3_concept.jpg.

Strict visual rules:
  - Camera: ortho 2:1 iso from (+X, -Y, +Z), rotation (60, 0, 45) deg via setup_sprite_scene.
  - Zero #5EF2FF cyan anywhere on power generator solar_array; PV cells are sapphire navy + silver grid, indicators warm amber.
  - Dimensions: 116x94 logical px -> 464x376 native 4x WebP, filling 1 tile crisply.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit


def make_pv_cell_mat(name, cols, rows):
    """Procedural glossy deep sapphire silicon wafer with diagonal sheen + crisp silver grid."""
    mat, nb, bsdf = kit.new_material(name)
    gen = nb.coord("Generated")
    u, v, _ = nb.sep(gen)

    # Diagonal sky sheen streak across panel glass
    diag = nb.math("ADD", nb.math("MULTIPLY", u, 0.65), nb.math("MULTIPLY", v, 0.45))
    sheen_up = nb.mr(diag, 0.28, 0.56, 0.0, 1.0, smooth=True)
    sheen_dn = nb.mr(diag, 0.58, 0.88, 1.0, 0.0, smooth=True)
    sheen = nb.math("MULTIPLY", sheen_up, sheen_dn)

    si_col = nb.mix(nb.mr(v, 0.0, 1.0, 0.25, 0.85), kit.hex_lin("#0F2342"), kit.hex_lin("#1F4373"))
    si_col = nb.mix(nb.math("MULTIPLY", sheen, 0.55), si_col, kit.hex_lin("#3A68A3"))

    # Crisp silver cell grid lines along U (cols) and V (rows)
    fu = nb.math("FRACT", nb.math("MULTIPLY", u, float(cols)))
    du = nb.math("ABSOLUTE", nb.math("SUBTRACT", fu, 0.5))
    gu = nb.mr(du, 0.452, 0.480, 0.0, 1.0)

    fv = nb.math("FRACT", nb.math("MULTIPLY", v, float(rows)))
    dv = nb.math("ABSOLUTE", nb.math("SUBTRACT", fv, 0.5))
    gv = nb.mr(dv, 0.452, 0.480, 0.0, 1.0)

    grid = nb.math("MAXIMUM", gu, gv)
    col = nb.mix(grid, si_col, kit.hex_lin("#CBD9EB"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.18)
    kit.bsdf_set(bsdf, "Metallic", 0.25)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.68)
    return mat


def build_solar_materials():
    """High-contrast miniature model-kit PBR materials for Solar Lv.1~3."""
    mats = {}

    # 1. Weathered Warm Concrete Pad
    m_con, nb, bsdf = kit.new_material("Sol_ConcretePad")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.0, 2.5), 0.30, 0.72), kit.hex_lin("#777369"), kit.hex_lin("#969184"))
    crack = nb.mr(nb.voronoi(co, 2.6, "DISTANCE_TO_EDGE"), 0.0, 0.015, 1.0, 0.0)
    base = nb.mix(nb.math("MULTIPLY", crack, 0.52), base, kit.hex_lin("#45423D"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#B5AFA3"), "SCREEN")
    ao = nb.ao(0.16, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.54, 0.0), base, kit.hex_lin("#2A2824"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.85)
    nb.links.new(nb.bump(nb.noise(co, 14.0, 2.0), 0.11, 0.008), bsdf.inputs["Normal"])
    mats["concrete_pad"] = m_con

    # 2. Brushed Anodized Aluminum Frame
    m_al, nb, bsdf = kit.new_material("Sol_Aluminum")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.0, 2.0), 0.32, 0.68), kit.hex_lin("#7C8693"), kit.hex_lin("#A4AFBD"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.45)
    base = nb.mix(edge, base, kit.hex_lin("#D0D9E3"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.36)
    kit.bsdf_set(bsdf, "Metallic", 0.72)
    mats["aluminum_frame"] = m_al

    # 3. Dark Structural Steel (legs, post, corner brackets, conduits)
    m_st, nb, bsdf = kit.new_material("Sol_DarkSteel")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.0), 0.32, 0.70), kit.hex_lin("#2A313A"), kit.hex_lin("#414B57"))
    edge = nb.mr(nb.geom("Pointiness"), 0.512, 0.59, 0.0, 0.48)
    base = nb.mix(edge, base, kit.hex_lin("#8591A0"), "SCREEN")
    ao = nb.ao(0.14, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.52, 0.0), base, kit.hex_lin("#13171C"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.44)
    kit.bsdf_set(bsdf, "Metallic", 0.64)
    mats["dark_steel"] = m_st

    # 4. Lv.2 Light Grey Painted Steel Inverter Cabinet
    m_cab, nb, bsdf = kit.new_material("Sol_CabinetLight")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.8, 2.0), 0.30, 0.70), kit.hex_lin("#8B9198"), kit.hex_lin("#B5BBC2"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.36)
    base = nb.mix(edge, base, kit.hex_lin("#D5DBE0"), "SCREEN")
    ao = nb.ao(0.14, samples=10)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.46, 0.0), base, kit.hex_lin("#363A3F"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.56)
    kit.bsdf_set(bsdf, "Metallic", 0.30)
    mats["cabinet_light"] = m_cab

    # 5. Lv.3 Olive-Grey Weathered Industrial Transformer
    m_tr, nb, bsdf = kit.new_material("Sol_TransformerOlive")
    co = nb.coord("Object")
    streaks = nb.noise(nb.vmath("MULTIPLY", co, (2.2, 2.2, 0.6)), 2.5, 2.5)
    base = nb.mix(nb.mr(streaks, 0.30, 0.72), kit.hex_lin("#54574C"), kit.hex_lin("#737668"))
    edge = nb.mr(nb.geom("Pointiness"), 0.515, 0.59, 0.0, 0.40)
    base = nb.mix(edge, base, kit.hex_lin("#9CA18E"), "SCREEN")
    ao = nb.ao(0.15, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.54, 0.0), base, kit.hex_lin("#22241F"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.55)
    kit.bsdf_set(bsdf, "Metallic", 0.38)
    mats["transformer_olive"] = m_tr

    # 6. Diagonal Hazard Stripes (Lv.2 & Lv.3)
    m_haz, nb, bsdf = kit.new_material("Sol_HazardStripes")
    co = nb.coord("Object")
    x, y, z = nb.sep(co)
    diag = nb.math("ADD", nb.math("ADD", x, y), z)
    phase = nb.math("FRACT", nb.math("MULTIPLY", diag, 14.0))
    stripe = nb.mr(phase, 0.48, 0.52, 0.0, 1.0)
    col = nb.mix(stripe, kit.hex_lin("#1D2024"), kit.hex_lin("#E4A827"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.58)
    mats["hazard_stripes"] = m_haz

    # 7. Warm Tactical Amber LED (zero #5EF2FF!)
    m_amb, nb, bsdf = kit.new_material("Sol_AmberCore")
    amb = kit.hex_lin("#FF8C1A")
    nb._in(bsdf.inputs["Base Color"], amb)
    kit.bsdf_set(bsdf, "Roughness", 0.20)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), amb)
    kit.bsdf_set(bsdf, "Emission Strength", 5.6)
    mats["amber_core"] = m_amb

    # 8. Worn White Stencil Paint ("01" ~ "03")
    m_stenc, nb, bsdf = kit.new_material("Sol_StencilWhite")
    co = nb.coord("Object")
    col = nb.mix(nb.mr(nb.noise(co, 18.0, 2.0), 0.3, 0.7), kit.hex_lin("#D0D5CE"), kit.hex_lin("#ECEFE8"))
    nb.links.new(col, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.78)
    mats["stencil_white"] = m_stenc

    # 9. Photovoltaic Glass Wafers
    mats["pv_4x3"] = make_pv_cell_mat("Sol_PV_4x3", 4, 3)
    mats["pv_2x4"] = make_pv_cell_mat("Sol_PV_2x4", 2, 4)

    return mats


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _add_stencil(num_str, mode, pos_xyz, mat):
    """Creates flat-on-slab ('flat') or vertical-on-SW-edge ('vert') white stencil digits."""
    segs_map = {
        "0": ("A", "B", "C", "D", "E", "F"),
        "1": ("B", "C"),
        "2": ("A", "B", "G", "E", "D"),
        "3": ("A", "B", "G", "C", "D"),
    }
    dw = 0.032
    dh = 0.056
    st = 0.009
    thick = 0.004
    hw, hh = dw * 0.5, dh * 0.5
    bar_specs = {
        "A": ((0.0, hh - st * 0.5), (dw, st)),
        "G": ((0.0, 0.0), (dw, st)),
        "D": ((0.0, -hh + st * 0.5), (dw, st)),
        "F": ((-hw + st * 0.5, hh * 0.5), (st, hh + st * 0.4)),
        "E": ((-hw + st * 0.5, -hh * 0.5), (st, hh + st * 0.4)),
        "B": ((hw - st * 0.5, hh * 0.5), (st, hh + st * 0.4)),
        "C": ((hw - st * 0.5, -hh * 0.5), (st, hh + st * 0.4)),
    }

    x0, y0, z0 = pos_xyz
    for idx, ch in enumerate(num_str):
        cx = x0 + idx * 0.044
        bm = bmesh.new()
        for seg in segs_map[ch]:
            (bx, by), (sx, sy) = bar_specs[seg]
            g = bmesh.ops.create_cube(bm, size=1.0)
            for v in g["verts"]:
                if mode == "flat":
                    v.co.x = v.co.x * sx + bx
                    v.co.y = v.co.y * sy + by
                    v.co.z = v.co.z * thick
                else:
                    v.co.x = v.co.x * sx + bx
                    v.co.y = v.co.y * thick
                    v.co.z = v.co.z * sy + by
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        obj = kit.mesh_obj(f"SolStencil_{ch}_{idx}", bm, mat)
        obj.location = (cx, y0, z0)


def _add_corner_bolts(slab_half, slab_top, mats):
    """4 washer + hex bolt assemblies near slab corners (Lv.1 & Lv.2)."""
    off = slab_half - 0.068
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bx, by = sx * off, sy * off
            kit.cyl(f"CornerWasher_{int(sx)}_{int(sy)}", r=0.022, depth=0.008, loc=(bx, by, slab_top + 0.004), mat=mats["dark_steel"], verts=12)
            kit.cyl(f"CornerBolt_{int(sx)}_{int(sy)}", r=0.013, depth=0.016, loc=(bx, by, slab_top + 0.012), mat=mats["aluminum_frame"], verts=6, smooth=False)


def _add_corner_brackets(slab_w, slab_h, mats):
    """4 bolted L-shaped dark steel armor corner brackets clamping Lv.3 slab corners."""
    half = slab_w * 0.5
    arm = 0.145
    thick = 0.022
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * (half - arm * 0.42), sy * (half - arm * 0.42)
            kit.box(f"BracketCap_{int(sx)}_{int(sy)}", (arm, arm, 0.020), (cx, cy, slab_h + 0.004), mat=mats["dark_steel"], bevel=0.005, segs=2)
            kit.box(f"BracketFaceX_{int(sx)}_{int(sy)}", (arm, thick, slab_h + 0.010), (cx, sy * (half + 0.002), (slab_h + 0.006) * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)
            kit.box(f"BracketFaceY_{int(sx)}_{int(sy)}", (thick, arm, slab_h + 0.010), (sx * (half + 0.002), cy, (slab_h + 0.006) * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)
            for dx, dy in ((-0.036 * sx, -0.036 * sy), (-0.036 * sx, 0.022 * sy), (0.022 * sx, -0.036 * sy)):
                kit.cyl(f"BrBolt_{int(sx)}_{int(sy)}_{dx:.2f}", r=0.009, depth=0.012, loc=(cx + dx, cy + dy, slab_h + 0.016), mat=mats["aluminum_frame"], verts=8)


def _add_pipe_path(name, pts, radius, mat):
    """Connects polyline points with steel cylinder runs + rounded elbow spheres."""
    for i in range(len(pts) - 1):
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        vec = p1 - p0
        if vec.length < 1e-4:
            continue
        kit.cyl(f"{name}_Seg_{i}", r=radius, depth=vec.length, loc=(p0 + p1) * 0.5, rot=vec.normalized().to_track_quat("Z", "Y").to_euler(), mat=mat, verts=12)
    for j, p in enumerate(pts):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=radius * 1.15)
        obj = kit.mesh_obj(f"{name}_Joint_{j}", bm, mat, smooth=True)
        obj.location = p


def _add_pv_row_with_trusses(row_idx, px, cy, span_y, chord_x, tilt_rad, base_z, center_z, mats):
    """Builds 1 coplanar 3-module tilted solar array row supported by 3 A-frame steel trusses."""
    piv = bpy.data.objects.new(f"SolarRowPivot_{row_idx}", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = (px, cy, center_z)
    piv.rotation_euler = (0.0, tilt_rad, 0.0)

    def lp(o):
        o.parent = piv
        return o

    # Outer aluminum frame + dark backing plate
    lp(kit.box(f"RowFrame_{row_idx}", (chord_x, span_y, 0.024), (0.0, 0.0, 0.0), mat=mats["aluminum_frame"], bevel=0.005, segs=1))
    lp(kit.box(f"RowBack_{row_idx}", (chord_x - 0.026, span_y - 0.026, 0.012), (0.0, 0.0, -0.004), mat=mats["dark_steel"], bevel=0.0, segs=1))

    # 3 Sub-panels separated by 2 vertical aluminum mullions along Y
    sub_len = (span_y - 0.056) / 3.0
    mull_gap = 0.014
    for s_idx in range(3):
        sy_loc = -((span_y - 0.032) * 0.5) + sub_len * (s_idx + 0.5) + s_idx * mull_gap * 0.5
        # No bevel on PV cell wafer so Generated UV [0..1] stays razor-exact
        lp(kit.box(f"SubGlass_{row_idx}_{s_idx}", (chord_x - 0.028, sub_len - 0.006, 0.010), (0.0, sy_loc, 0.010), mat=mats["pv_2x4"], bevel=0.0, segs=1))
    for m_idx in range(2):
        my_loc = -((span_y - 0.032) * 0.5) + sub_len * (m_idx + 1) + m_idx * (mull_gap * 0.5) + mull_gap * 0.25
        lp(kit.box(f"RowMull_{row_idx}_{m_idx}", (chord_x - 0.018, mull_gap, 0.018), (0.0, my_loc, 0.008), mat=mats["aluminum_frame"], bevel=0.002, segs=1))

    # 3 A-frame steel trusses beneath the row (at front -Y, center, rear +Y)
    sin_t = math.sin(tilt_rad)
    cos_t = math.cos(tilt_rad)
    dx_attach = chord_x * 0.34
    p_rear = Vector((px - dx_attach * cos_t, 0.0, center_z + dx_attach * sin_t - 0.010))
    p_front = Vector((px + dx_attach * cos_t, 0.0, center_z - dx_attach * sin_t - 0.010))

    truss_ys = (cy - span_y * 0.40, cy, cy + span_y * 0.40)
    for ti, ty in enumerate(truss_ys):
        f_rear = Vector((p_rear.x, ty, base_z))
        f_front = Vector((p_front.x, ty, base_z))
        t_rear = Vector((p_rear.x, ty, p_rear.z))
        t_front = Vector((p_front.x, ty, p_front.z))
        # Bolted footpads
        kit.box(f"FootR_{row_idx}_{ti}", (0.046, 0.044, 0.014), (f_rear.x, ty, base_z + 0.007), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box(f"FootF_{row_idx}_{ti}", (0.046, 0.044, 0.014), (f_front.x, ty, base_z + 0.007), mat=mats["dark_steel"], bevel=0.003, segs=1)
        # Rear tall leg, front short leg, angled brace & crossbar
        kit.cyl(f"LegR_{row_idx}_{ti}", r=0.011, depth=max(0.02, (t_rear - f_rear).length), loc=(f_rear + t_rear) * 0.5, mat=mats["dark_steel"], verts=8)
        kit.cyl(f"LegF_{row_idx}_{ti}", r=0.011, depth=max(0.02, (t_front - f_front).length), loc=(f_front + t_front) * 0.5, mat=mats["dark_steel"], verts=8)
        cross_z = base_z + (t_front.z - base_z) * 0.52
        kit.box(f"Cross_{row_idx}_{ti}", (max(0.04, abs(f_front.x - f_rear.x)), 0.016, 0.016), ((f_front.x + f_rear.x) * 0.5, ty, cross_z), mat=mats["dark_steel"], bevel=0.002, segs=1)
        # Diagonal brace from front base to rear top
        diag_v = t_rear - Vector((f_front.x, ty, base_z + 0.014))
        kit.cyl(f"Diag_{row_idx}_{ti}", r=0.0085, depth=diag_v.length, loc=(t_rear + Vector((f_front.x, ty, base_z + 0.014))) * 0.5, rot=diag_v.normalized().to_track_quat("Z", "Y").to_euler(), mat=mats["dark_steel"], verts=8)


# ---------------------------------------------------------------------------
# Main Level Builder (Lv.1, Lv.2, Lv.3)
# ---------------------------------------------------------------------------

def render_solar_level_detailed(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 116, 94, 58, 65
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=128)
    mats = build_solar_materials()

    if lv == 1:
        slab_w, slab_h = 0.94, 0.068
        kit.box("Sol1Pad", (slab_w, slab_w, slab_h), (0.0, 0.0, slab_h * 0.5), mat=mats["concrete_pad"], bevel=0.012, segs=2)
        _add_corner_bolts(slab_w * 0.5, slab_h, mats)
        _add_stencil("01", "flat", (-0.025, -slab_w * 0.405, slab_h + 0.002), mats["stencil_white"])

        # Center circular flange + 4 bolts + central steel post
        kit.cyl("Sol1Flange", r=0.095, r2=0.088, depth=0.020, loc=(0.0, 0.0, slab_h + 0.010), mat=mats["dark_steel"], verts=18)
        for bi in range(4):
            ang = bi * math.pi * 0.5 + math.pi * 0.25
            kit.cyl(f"FlangeBolt_{bi}", r=0.009, depth=0.012, loc=(0.068 * math.cos(ang), 0.068 * math.sin(ang), slab_h + 0.022), mat=mats["aluminum_frame"], verts=8)
        kit.cyl("Sol1Post", r=0.044, r2=0.040, depth=0.285, loc=(0.0, 0.0, slab_h + 0.148), mat=mats["dark_steel"], verts=16)

        # Weatherproof junction box on -Y side + ringed vertical conduit pipe
        kit.box("Sol1JBox", (0.092, 0.052, 0.072), (0.0, -0.052, slab_h + 0.165), mat=mats["dark_steel"], bevel=0.006, segs=2)
        kit.cyl("Sol1Conduit", r=0.013, depth=0.14, loc=(-0.018, -0.056, slab_h + 0.072), mat=mats["dark_steel"], verts=10)
        for ri in range(4):
            kit.cyl(f"CondRing_{ri}", r=0.018, depth=0.008, loc=(-0.018, -0.056, slab_h + 0.032 + ri * 0.024), mat=mats["aluminum_frame"], verts=10)
        kit.cyl("Sol1CondFoot", r=0.020, depth=0.020, loc=(-0.018, -0.056, slab_h + 0.022), mat=mats["dark_steel"], verts=10)

        # Single tilted 4x3 panel facing SW (-Y) via parent pivot
        tilt = math.radians(33.0)
        piv = bpy.data.objects.new("Sol1PanelPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (0.0, -0.008, slab_h + 0.300)
        piv.rotation_euler = (tilt, 0.0, 0.0)
        for o in (
            kit.box("Sol1Frame", (0.56, 0.40, 0.030), (0.0, 0.0, 0.0), mat=mats["aluminum_frame"], bevel=0.007, segs=2),
            kit.box("Sol1Back", (0.52, 0.36, 0.016), (0.0, 0.0, -0.008), mat=mats["dark_steel"], bevel=0.0, segs=1),
            kit.box("Sol1Glass", (0.505, 0.345, 0.010), (0.0, 0.0, 0.012), mat=mats["pv_4x3"], bevel=0.0, segs=1),
            kit.box("Sol1RearArm", (0.16, 0.14, 0.044), (0.0, 0.04, -0.032), mat=mats["dark_steel"], bevel=0.004, segs=1),
        ):
            o.parent = piv

        key = "solar_lv1"

    elif lv == 2:
        slab_w, slab_h = 0.98, 0.070
        kit.box("Sol2Pad", (slab_w, slab_w, slab_h), (0.0, 0.0, slab_h * 0.5), mat=mats["concrete_pad"], bevel=0.012, segs=2)
        _add_corner_bolts(slab_w * 0.5, slab_h, mats)
        _add_stencil("02", "flat", (-0.035, -slab_w * 0.41, slab_h + 0.002), mats["stencil_white"])

        # NW (-X) Light-Grey Inverter Cabinet
        inv_x, inv_y = -0.345, -0.035
        kit.box("Inv2Plinth", (0.155, 0.215, 0.026), (inv_x, inv_y, slab_h + 0.013), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Inv2Body", (0.140, 0.200, 0.295), (inv_x, inv_y, slab_h + 0.024 + 0.1475), mat=mats["cabinet_light"], bevel=0.009, segs=2)
        # Side -Y louvers & front +X recessed panel + hazard band + warm amber LED
        for li in range(5):
            kit.box(f"Inv2Louvre_{li}", (0.088, 0.010, 0.009), (inv_x, inv_y - 0.102, slab_h + 0.155 + li * 0.022), mat=mats["dark_steel"], bevel=0.001, segs=1)
        kit.box("Inv2DoorTrim", (0.012, 0.148, 0.220), (inv_x + 0.068, inv_y, slab_h + 0.165), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box("Inv2Haz", (0.016, 0.142, 0.044), (inv_x + 0.071, inv_y, slab_h + 0.115), mat=mats["hazard_stripes"], bevel=0.002, segs=1)
        kit.cyl("Inv2Led", r=0.010, depth=0.014, loc=(inv_x + 0.074, inv_y - 0.046, slab_h + 0.268), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber_core"], verts=10)

        # Slab Conduit Manifold Pipes (curved cables from inverter -Y side along SW margin)
        _add_pipe_path("Cond2Main", [
            (inv_x, inv_y - 0.10, slab_h + 0.12),
            (inv_x, -0.24, slab_h + 0.09),
            (inv_x, -0.34, slab_h + 0.016),
            (0.36, -0.34, slab_h + 0.016),
            (0.36, -0.18, slab_h + 0.016),
        ], 0.012, mats["dark_steel"])
        _add_pipe_path("Cond2Side", [
            (inv_x - 0.025, inv_y - 0.10, slab_h + 0.09),
            (inv_x - 0.035, -0.22, slab_h + 0.05),
            (inv_x - 0.035, -0.34, slab_h + 0.016),
        ], 0.010, mats["dark_steel"])
        for bx in (-0.06, 0.23):
            _add_pipe_path(f"Cond2Branch_{bx:.2f}", [(bx, -0.34, slab_h + 0.016), (bx, -0.24, slab_h + 0.016)], 0.012, mats["dark_steel"])

        # Twin Parallel 3-Module Rows facing SE (+X) with A-Frame Trusses
        tilt = math.radians(32.0)
        for ri, rx in enumerate((-0.070, 0.230)):
            _add_pv_row_with_trusses(ri, rx, 0.060, span_y=0.62, chord_x=0.255, tilt_rad=tilt, base_z=slab_h, center_z=slab_h + 0.165, mats=mats)

        key = "solar_array"

    else:  # lv == 3
        slab_w, slab_h = 1.02, 0.090
        kit.box("Sol3Pad", (slab_w, slab_w, slab_h), (0.0, 0.0, slab_h * 0.5), mat=mats["concrete_pad"], bevel=0.012, segs=2)
        _add_corner_brackets(slab_w, slab_h, mats)
        _add_stencil("03", "vert", (-0.035, -(slab_w * 0.5 + 0.004), slab_h * 0.48), mats["stencil_white"])

        # SW Recessed Cable Trench + 3-Conduit Bundle
        kit.box("Sol3Trench", (0.76, 0.095, 0.022), (-0.02, -0.355, slab_h + 0.006), mat=mats["dark_steel"], bevel=0.004, segs=1)
        for ci, cy_off in enumerate((-0.372, -0.355, -0.338)):
            _add_pipe_path(f"Cond3Bundle_{ci}", [(-0.34, cy_off, slab_h + 0.020), (0.36, cy_off, slab_h + 0.020)], 0.0085, mats["dark_steel"])

        # Twin Olive-Grey Finned Transformers along NW (-X) Edge
        for ti, ty in enumerate((-0.145, 0.215)):
            tx = -0.365
            kit.box(f"Tr3Foot_{ti}", (0.175, 0.220, 0.028), (tx, ty, slab_h + 0.014), mat=mats["dark_steel"], bevel=0.004, segs=1)
            kit.box(f"Tr3Body_{ti}", (0.150, 0.195, 0.285), (tx, ty, slab_h + 0.026 + 0.1425), mat=mats["transformer_olive"], bevel=0.009, segs=2)
            kit.box(f"Tr3Cap_{ti}", (0.166, 0.212, 0.026), (tx, ty, slab_h + 0.322), mat=mats["dark_steel"], bevel=0.005, segs=2)
            # Upper & lower hazard stripe bands
            kit.box(f"Tr3HazTop_{ti}", (0.156, 0.202, 0.020), (tx, ty, slab_h + 0.295), mat=mats["hazard_stripes"], bevel=0.002, segs=1)
            kit.box(f"Tr3HazBot_{ti}", (0.156, 0.202, 0.020), (tx, ty, slab_h + 0.050), mat=mats["hazard_stripes"], bevel=0.002, segs=1)
            # 8 Vertical Radiator Cooling Fins on +X inner face & sides
            for fi in range(8):
                fy = ty - 0.072 + fi * 0.0205
                kit.box(f"Tr3Fin_{ti}_{fi}", (0.028, 0.009, 0.195), (tx + 0.084, fy, slab_h + 0.172), mat=mats["dark_steel"], bevel=0.001, segs=1)
            # Amber status window on -Y face + thick curved flanged HV conduit elbow
            kit.box(f"Tr3WinFrame_{ti}", (0.068, 0.018, 0.032), (tx, ty - 0.099, slab_h + 0.252), mat=mats["dark_steel"], bevel=0.002, segs=1)
            kit.box(f"Tr3WinGlow_{ti}", (0.048, 0.012, 0.016), (tx, ty - 0.104, slab_h + 0.252), mat=mats["amber_core"], bevel=0.001, segs=1)
            _add_pipe_path(f"Tr3Elbow_{ti}", [
                (tx, ty - 0.095, slab_h + 0.175),
                (tx, ty - 0.145, slab_h + 0.175),
                (tx, ty - 0.155, slab_h + 0.145),
                (tx, ty - 0.155, slab_h + 0.018),
            ], 0.022, mats["dark_steel"])
            kit.cyl(f"Tr3ElbowBase_{ti}", r=0.034, depth=0.022, loc=(tx, ty - 0.155, slab_h + 0.012), mat=mats["dark_steel"], verts=14)

        # 3 Dense Parallel 3-Module Rows facing SE (+X)
        tilt = math.radians(33.0)
        for ri, rx in enumerate((-0.115, 0.105, 0.325)):
            _add_pv_row_with_trusses(ri, rx, 0.075, span_y=0.63, chord_x=0.210, tilt_rad=tilt, base_z=slab_h, center_z=slab_h + 0.165, mats=mats)

        key = "solar_lv3"

    add_shadow_catcher_fn(size=2.4)
    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
