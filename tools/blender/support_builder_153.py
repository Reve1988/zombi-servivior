"""High-detail #153 Support Facilities: Repair Bay (Lv.1~3) & LED Floodlight (Lv.1~3) builders.

Faithful to share/design/repair_bay/repair_bay_lv1..3_concept.jpg
and share/design/led_floodlight/led_floodlight_lv1..3_concept.jpg:
  - repair_bay (unpowered -> ZERO #5EF2FF cyan): vibrant emerald green glow with R_lin > B_lin.
  - led_floodlight (powered -> #5EF2FF cyan flood lenses & cabinet status LEDs).
  - Uniform canvases: repair_bay 128x116 (512x464 4x), led_floodlight 132x122 (528x488 4x).
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

import miniature_kit as kit
import battery_builder_153 as shared
import wind_builder_153 as wind_kit


# ---------------------------------------------------------------------------
# Shared Helpers for Support & Floodlight Builders
# ---------------------------------------------------------------------------

def _build_repair_materials(prefix="Rep"):
    mats = shared.build_infra_materials(prefix)

    # Emerald green healing glow: keep R_lin > B_lin so AgX highlights never trigger cyan threshold
    m, nb, bsdf = kit.new_material(f"{prefix}_HealGreen")
    grn = (0.055, 0.78, 0.035, 1.0)
    nb._in(bsdf.inputs["Base Color"], grn)
    kit.bsdf_set(bsdf, "Roughness", 0.20)
    kit.bsdf_set(bsdf, ("Emission Color", "Emission"), grn)
    kit.bsdf_set(bsdf, "Emission Strength", 2.8)
    mats["heal_green"] = m

    # Ochre yellow articulated forearm paint
    m, nb, bsdf = kit.new_material(f"{prefix}_OchreYellow")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 2.6, 2.0), 0.30, 0.70), kit.hex_lin("#BA7E1A"), kit.hex_lin("#DF9E2C"))
    edge = nb.mr(nb.geom("Pointiness"), 0.514, 0.59, 0.0, 0.34)
    base = nb.mix(edge, base, kit.hex_lin("#F0BF58"), "SCREEN")
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.48)
    kit.bsdf_set(bsdf, "Metallic", 0.14)
    mats["ochre_yellow"] = m

    # Coiled welding hose maroon-red
    m, nb, bsdf = kit.new_material(f"{prefix}_HoseRed")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#7A2D26"))
    kit.bsdf_set(bsdf, "Roughness", 0.68)
    mats["hose_red"] = m

    return mats


def _build_torus_ring(name, center_xyz, r_major, r_minor, z_scale, mat, rot_euler=(0.0, 0.0, 0.0), maj_segs=22, min_segs=10):
    bm = bmesh.new()
    verts_grid = []
    for i in range(maj_segs):
        theta = i * (2.0 * math.pi / maj_segs)
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(min_segs):
            phi = j * (2.0 * math.pi / min_segs)
            rr = r_major + r_minor * math.cos(phi)
            zz = r_minor * math.sin(phi) * z_scale
            ring.append(bm.verts.new((rr * ct, rr * st, zz)))
        verts_grid.append(ring)
    for i in range(maj_segs):
        i2 = (i + 1) % maj_segs
        for j in range(min_segs):
            j2 = (j + 1) % min_segs
            bm.faces.new((verts_grid[i][j], verts_grid[i2][j], verts_grid[i2][j2], verts_grid[i][j2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = kit.mesh_obj(name, bm, mat, smooth=True)
    obj.location = center_xyz
    obj.rotation_euler = rot_euler
    return obj


def _add_repair_turntable(cx, cy, z0, mats):
    """Circular segmented dark-steel turntable with glowing recessed emerald ring."""
    kit.cyl("RepRim", r=0.312, depth=0.018, loc=(cx, cy, z0 + 0.009), mat=mats["dark_steel"], verts=28)
    kit.cyl("RepGlowRing", r=0.268, depth=0.020, loc=(cx, cy, z0 + 0.011), mat=mats["heal_green"], verts=28)
    kit.cyl("RepDeck", r=0.236, depth=0.024, loc=(cx, cy, z0 + 0.012), mat=mats["dark_steel"], verts=28)
    kit.cyl("RepHub", r=0.085, depth=0.028, loc=(cx, cy, z0 + 0.014), mat=mats["steel_grey"], verts=20)
    for si in range(6):
        ang = si * (math.pi / 3.0)
        sx, sy = cx + math.cos(ang) * 0.16, cy + math.sin(ang) * 0.16
        kit.box(f"RepSeam_{si}", (0.145, 0.008, 0.004), (sx, sy, z0 + 0.0245), rot=(0.0, 0.0, ang), mat=mats["steel_grey"], bevel=0.001, segs=1)


def _add_ibeam_span(name, p0, p1, depth_z, flange_w, mat_web, mat_flange):
    """Builds a horizontal or sloped steel I-beam between two 3D endpoints."""
    a, b = Vector(p0), Vector(p1)
    vec = b - a
    length = vec.length
    mid = (a + b) * 0.5
    rot = vec.normalized().to_track_quat("X", "Z").to_euler()
    kit.box(f"{name}_Web", (length, flange_w * 0.28, depth_z * 0.84), mid, rot=rot, mat=mat_web, bevel=0.002, segs=1)
    up = Vector((0.0, 0.0, depth_z * 0.44))
    up.rotate(rot)
    kit.box(f"{name}_TopF", (length + 0.01, flange_w, depth_z * 0.16), mid + up, rot=rot, mat=mat_flange, bevel=0.003, segs=1)
    kit.box(f"{name}_BotF", (length + 0.01, flange_w, depth_z * 0.16), mid - up, rot=rot, mat=mat_flange, bevel=0.003, segs=1)


def _add_olive_control_cabinet(name, loc_xyz, size_xyz, mats, corner_facing="xp_yn"):
    w, d, h = size_xyz
    cx, cy, z0 = loc_xyz
    kit.box(f"{name}_Plinth", (w + 0.016, d + 0.016, 0.022), (cx, cy, z0 + 0.011), mat=mats["dark_steel"], bevel=0.004, segs=1)
    kit.box(f"{name}_Body", (w, d, h - 0.018), (cx, cy, z0 + 0.018 + (h - 0.018) * 0.5), mat=mats["olive_metal"], bevel=0.008, segs=2)
    kit.box(f"{name}_Cap", (w + 0.010, d + 0.010, 0.014), (cx, cy, z0 + h + 0.004), mat=mats["dark_steel"], bevel=0.003, segs=1)

    # Louvered vent on -Y or +X side + front recessed door + 3 emerald status LEDs
    if corner_facing == "xp_yn":
        # Facing -X / -Y toward pad center from (+0.28, +0.22)
        kit.box(f"{name}_VentB", (0.010, d * 0.56, h * 0.34), (cx - w * 0.5 + 0.002, cy, z0 + h * 0.62), mat=mats["dark_steel"], bevel=0.002, segs=1)
        for li in range(4):
            kit.box(f"{name}_Slat_{li}", (0.012, d * 0.52, 0.007), (cx - w * 0.5 - 0.002, cy, z0 + h * 0.50 + li * (h * 0.07)), mat=mats["steel_grey"], bevel=0.001, segs=1)
        kit.box(f"{name}_Door", (w * 0.72, 0.010, h * 0.76), (cx, cy - d * 0.5 - 0.001, z0 + h * 0.52), mat=mats["steel_grey"], bevel=0.002, segs=1)
        for di in range(3):
            kit.cyl(f"{name}_Led_{di}", r=0.008, depth=0.009, loc=(cx - w * 0.22 + di * 0.024, cy - d * 0.5 - 0.005, z0 + h * 0.78), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["heal_green"], verts=8)
    else:
        # Facing +X / -Y from (-0.31, -0.14)
        kit.box(f"{name}_VentB", (w * 0.56, 0.010, h * 0.34), (cx, cy - d * 0.5 + 0.002, z0 + h * 0.62), mat=mats["dark_steel"], bevel=0.002, segs=1)
        for li in range(4):
            kit.box(f"{name}_Slat_{li}", (w * 0.52, 0.012, 0.007), (cx, cy - d * 0.5 - 0.002, z0 + h * 0.50 + li * (h * 0.07)), mat=mats["steel_grey"], bevel=0.001, segs=1)
        kit.box(f"{name}_Door", (0.010, d * 0.72, h * 0.76), (cx + w * 0.5 + 0.001, cy, z0 + h * 0.52), mat=mats["steel_grey"], bevel=0.002, segs=1)
        for di in range(3):
            kit.cyl(f"{name}_Led_{di}", r=0.008, depth=0.009, loc=(cx + w * 0.5 + 0.005, cy - d * 0.20 + di * 0.024, z0 + h * 0.78), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["heal_green"], verts=8)


# ---------------------------------------------------------------------------
# Part A: Repair Bay Lv.1 ~ Lv.3 (512x464 4x WebP)
# ---------------------------------------------------------------------------

def render_repair_level(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 128, 116, 64, 86
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    mats = _build_repair_materials(f"Rep{lv}")

    if lv == 1:
        # Smooth beveled concrete slab (no corner bolts) + flat '01' stencil
        slab_w, pad_z = 0.96, 0.068
        kit.box("PadPlinth", (slab_w + 0.034, slab_w + 0.034, 0.022), (0.0, 0.0, 0.011), mat=mats["dark_steel"], bevel=0.007, segs=2)
        kit.box("PadConcrete", (slab_w, slab_w, pad_z - 0.018), (0.0, 0.0, 0.018 + (pad_z - 0.018) * 0.5), mat=mats["concrete_pad"], bevel=0.012, segs=2)
        shared.add_stencil("01", "flat", (0.10, -0.41, pad_z + 0.002), mats["stencil_white"])

        # Recessed ribbed floor bay grate
        kit.box("Rep1GrateRim", (0.50, 0.46, 0.012), (0.03, -0.05, pad_z + 0.004), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for ri in range(10):
            ry = -0.24 + ri * 0.042
            kit.box(f"Rep1Bar_{ri}", (0.44, 0.016, 0.010), (0.03, ry, pad_z + 0.009), mat=mats["steel_grey"], bevel=0.002, segs=1)

        # Twin A-frame gantry legs & overhead I-beam along X (centered y=+0.07)
        gy, gh = 0.07, pad_z + 0.65
        for side_idx, gx in enumerate((-0.22, 0.24)):
            for foot_y in (-0.17, 0.0, 0.17):
                kit.box(f"Rep1Foot_{side_idx}_{foot_y:.2f}", (0.052, 0.052, 0.016), (gx, gy + foot_y, pad_z + 0.008), mat=mats["dark_steel"], bevel=0.002, segs=1)
            kit.box(f"Rep1Post_{side_idx}", (0.040, 0.044, gh - pad_z), (gx, gy, (pad_z + gh) * 0.5), mat=mats["dark_steel"], bevel=0.003, segs=1)
            shared.add_pipe_path(f"Rep1AFrameA_{side_idx}", [(gx, gy - 0.17, pad_z + 0.016), (gx, gy, gh - 0.02)], 0.017, mats["dark_steel"], verts=8)
            shared.add_pipe_path(f"Rep1AFrameB_{side_idx}", [(gx, gy + 0.17, pad_z + 0.016), (gx, gy, gh - 0.02)], 0.017, mats["dark_steel"], verts=8)
            kit.box(f"Rep1Tie_{side_idx}", (0.028, 0.24, 0.026), (gx, gy, pad_z + 0.23), mat=mats["dark_steel"], bevel=0.002, segs=1)

        _add_ibeam_span("Rep1TopBeam", (-0.28, gy, gh + 0.025), (0.30, gy, gh + 0.025), 0.070, 0.056, mats["dark_steel"], mats["steel_grey"])

        # Center chain pulley hoist + forged hook
        hx, hy = 0.01, gy
        kit.box("Rep1Trolley", (0.088, 0.074, 0.030), (hx, hy, gh - 0.015), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.cyl("Rep1HoistDrum", r=0.048, depth=0.056, loc=(hx, hy, gh - 0.068), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel_grey"], verts=14)
        for cy_off in (-0.016, 0.016):
            kit.cyl(f"Rep1Chain_{cy_off:.2f}", r=0.006, depth=0.22, loc=(hx, hy + cy_off, gh - 0.21), mat=mats["dark_steel"], verts=8)
        kit.box("Rep1HookBlock", (0.036, 0.048, 0.036), (hx, hy, gh - 0.32), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.cyl("Rep1HookStem", r=0.008, depth=0.035, loc=(hx, hy, gh - 0.35), mat=mats["steel_grey"], verts=8)
        _build_torus_ring("Rep1HookCurve", (hx, hy, gh - 0.382), 0.022, 0.008, 1.0, mats["steel_grey"], rot_euler=(math.pi * 0.5, 0.0, 0.0), maj_segs=14, min_segs=8)

        # Workshop pole, switch box with emerald LED & warm gooseneck shade lamp
        kit.box("Rep1LampPost", (0.032, 0.032, 0.54), (0.16, 0.23, pad_z + 0.27), mat=mats["dark_steel"], bevel=0.003, segs=1)
        kit.box("Rep1SwBox", (0.048, 0.048, 0.068), (0.16, 0.20, pad_z + 0.26), mat=mats["olive_metal"], bevel=0.004, segs=1)
        kit.cyl("Rep1SwLed", r=0.007, depth=0.008, loc=(0.16, 0.174, pad_z + 0.27), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["heal_green"], verts=8)
        shared.add_pipe_path("Rep1Goose", [(0.16, 0.23, pad_z + 0.53), (0.14, 0.18, pad_z + 0.56), (0.10, 0.14, pad_z + 0.52)], 0.008, mats["steel_grey"], verts=8)
        kit.cyl("Rep1Shade", r=0.036, r2=0.012, depth=0.024, loc=(0.10, 0.14, pad_z + 0.51), mat=mats["steel_grey"], verts=14)
        kit.cyl("Rep1Bulb", r=0.018, depth=0.026, loc=(0.10, 0.14, pad_z + 0.49), mat=mats["amber"], verts=12)
        shared.add_point_light("Rep1LampPt", (0.08, 0.10, pad_z + 0.44), color=(1.0, 0.65, 0.22), energy=0.85, radius=0.06)

        # Olive mechanic tool chest at (-0.33, -0.13)
        tcx, tcy = -0.33, -0.13
        kit.box("Rep1Chest", (0.17, 0.28, 0.21), (tcx, tcy, pad_z + 0.105), mat=mats["olive_metal"], bevel=0.008, segs=2)
        kit.box("Rep1ChestLid", (0.178, 0.288, 0.028), (tcx, tcy, pad_z + 0.212), mat=mats["olive_metal"], bevel=0.005, segs=1)
        for di in range(3):
            dz = pad_z + 0.045 + di * 0.048
            kit.box(f"Rep1Drw_{di}", (0.010, 0.22, 0.032), (tcx + 0.086, tcy, dz), mat=mats["dark_steel"], bevel=0.002, segs=1)
            kit.box(f"Rep1Hnd_{di}", (0.014, 0.08, 0.008), (tcx + 0.092, tcy, dz), mat=mats["steel_grey"], bevel=0.001, segs=1)

        # 2-wheeled welding cart with dual gas cylinders & coiled red hose at (-0.15, -0.29)
        wx, wy = -0.15, -0.29
        kit.box("Rep1CartDeck", (0.13, 0.14, 0.018), (wx, wy, pad_z + 0.028), mat=mats["dark_steel"], bevel=0.003, segs=1)
        for wsy in (-0.075, 0.075):
            kit.cyl(f"Rep1Wheel_{wsy:.2f}", r=0.026, depth=0.014, loc=(wx - 0.04, wy + wsy, pad_z + 0.026), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=12)
        shared.add_pipe_path("Rep1CartHandle", [(wx - 0.05, wy - 0.055, pad_z + 0.03), (wx - 0.05, wy - 0.055, pad_z + 0.23), (wx - 0.05, wy + 0.055, pad_z + 0.23), (wx - 0.05, wy + 0.055, pad_z + 0.03)], 0.007, mats["steel_grey"], verts=8)
        for ci, (cy_o, cmat) in enumerate(((-0.028, "olive_metal"), (0.032, "dark_steel"))):
            kit.cyl(f"Rep1Tank_{ci}", r=0.028, depth=0.17, loc=(wx + 0.015, wy + cy_o, pad_z + 0.12), mat=mats[cmat], verts=12)
            kit.cyl(f"Rep1Reg_{ci}", r=0.011, depth=0.024, loc=(wx + 0.015, wy + cy_o, pad_z + 0.215), mat=mats["copper"], verts=8)
        _build_torus_ring("Rep1HoseCoil", (wx + 0.055, wy - 0.055, pad_z + 0.10), 0.036, 0.007, 1.0, mats["hose_red"], rot_euler=(0.0, math.pi * 0.5, 0.0), maj_segs=16, min_segs=8)

        # Leaning riveted steel armor plate rack at (+0.33, +0.19)
        ax, ay = 0.33, 0.19
        kit.box("Rep1RackBase", (0.14, 0.20, 0.016), (ax, ay, pad_z + 0.008), mat=mats["dark_steel"], bevel=0.002, segs=1)
        for rx_r in (ax - 0.055, ax + 0.055):
            for ry_r in (ay - 0.085, ay + 0.085):
                kit.cyl(f"Rep1RackP_{rx_r:.2f}_{ry_r:.2f}", r=0.008, depth=0.22, loc=(rx_r, ry_r, pad_z + 0.115), mat=mats["dark_steel"], verts=8)
        for pi in range(2):
            kit.box(f"Rep1Armor_{pi}", (0.016, 0.135, 0.22), (ax - 0.018 + pi * 0.034, ay, pad_z + 0.115), rot=(0.0, 0.18, 0.0), mat=mats["steel_grey"], bevel=0.003, segs=1)

        key = "repair_bay"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.98, 0.070, mats, lv=2, stencil="02")
        _add_repair_turntable(0.03, -0.04, pad_z, mats)

        # Offset riveted I-beam gantry along -X (x = -0.28, y = -0.23 .. +0.25)
        gx = -0.28
        for side_idx, gy in enumerate((-0.23, 0.25)):
            kit.box(f"Rep2ColFoot_{side_idx}", (0.11, 0.10, 0.022), (gx, gy, pad_z + 0.011), mat=mats["dark_steel"], bevel=0.003, segs=1)
            kit.box(f"Rep2ColWeb_{side_idx}", (0.075, 0.068, 0.61), (gx, gy, pad_z + 0.315), mat=mats["dark_steel"], bevel=0.006, segs=1)
            kit.box(f"Rep2ColFace_{side_idx}", (0.088, 0.020, 0.59), (gx, gy + (-0.032 if side_idx == 0 else 0.032), pad_z + 0.315), mat=mats["steel_grey"], bevel=0.003, segs=1)
        _add_ibeam_span("Rep2CrossBeam", (gx, -0.27, pad_z + 0.635), (gx, 0.29, pad_z + 0.635), 0.082, 0.082, mats["dark_steel"], mats["steel_grey"])

        # Top emerald beacon dome + point light
        kit.cyl("Rep2BcnBase", r=0.038, depth=0.016, loc=(gx, 0.24, pad_z + 0.682), mat=mats["dark_steel"], verts=14)
        kit.cyl("Rep2BcnDome", r=0.030, r2=0.020, depth=0.048, loc=(gx, 0.24, pad_z + 0.712), mat=mats["heal_green"], verts=14)
        shared.add_point_light("Rep2BcnPt", (gx + 0.02, 0.22, pad_z + 0.74), color=(0.24, 1.0, 0.16), energy=0.65, radius=0.06)

        # Articulated hazard-striped robotic repair arm + laser tip
        kit.box("Rep2Carriage", (0.075, 0.11, 0.050), (gx + 0.01, 0.01, pad_z + 0.575), mat=mats["dark_steel"], bevel=0.004, segs=1)
        p_sh = (gx + 0.03, 0.01, pad_z + 0.56)
        p_el = (-0.01, -0.01, pad_z + 0.43)
        p_wr = (0.03, -0.04, pad_z + 0.25)
        vec_u = Vector(p_el) - Vector(p_sh)
        kit.box("Rep2UpperBoom", (vec_u.length, 0.046, 0.046), (Vector(p_sh) + Vector(p_el)) * 0.5, rot=vec_u.normalized().to_track_quat("X", "Z").to_euler(), mat=mats["hazard_stripes"], bevel=0.004, segs=1)
        shared.add_pipe_path("Rep2Piston", [(p_sh[0], p_sh[1], p_sh[2] + 0.045), (p_el[0] - 0.02, p_el[1], p_el[2] + 0.035)], 0.011, mats["steel_grey"], verts=8)
        kit.cyl("Rep2Elbow", r=0.032, depth=0.056, loc=p_el, rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["dark_steel"], verts=12)
        vec_f = Vector(p_wr) - Vector(p_el)
        kit.box("Rep2Forearm", (vec_f.length, 0.038, 0.038), (Vector(p_el) + Vector(p_wr)) * 0.5, rot=vec_f.normalized().to_track_quat("X", "Z").to_euler(), mat=mats["ochre_yellow"], bevel=0.004, segs=1)
        kit.cyl("Rep2Nozzle", r=0.022, r2=0.009, depth=0.058, loc=(p_wr[0], p_wr[1], p_wr[2] - 0.030), mat=mats["steel_grey"], verts=12)
        kit.cyl("Rep2Laser", r=0.007, depth=0.085, loc=(p_wr[0], p_wr[1], p_wr[2] - 0.095), mat=mats["heal_green"], verts=10)
        shared.add_point_light("Rep2PadPt", (0.03, -0.04, pad_z + 0.14), color=(0.24, 1.0, 0.16), energy=0.95, radius=0.06)

        # Olive control cabinet at (+0.28, +0.22) + twin cables across slab
        _add_olive_control_cabinet("Rep2Cab", (0.28, 0.22, pad_z), (0.17, 0.21, 0.23), mats, corner_facing="xp_yn")
        shared.add_pipe_path("Rep2CblA", [(0.20, 0.18, pad_z + 0.02), (0.12, 0.26, pad_z + 0.012), (-0.23, 0.24, pad_z + 0.012)], 0.010, mats["dark_steel"], verts=8)
        shared.add_pipe_path("Rep2CblB", [(0.20, 0.22, pad_z + 0.02), (0.13, 0.29, pad_z + 0.012), (-0.23, 0.27, pad_z + 0.012)], 0.010, mats["dark_steel"], verts=8)

        key = "repair_bay_lv2"

    else:  # lv == 3
        pad_z = shared.add_foundation_pad(1.00, 0.074, mats, lv=3, stencil="03", brackets=True)
        _add_repair_turntable(0.03, -0.05, pad_z, mats)

        # Heavy brushed-steel portal arch along +Y (y = +0.25)
        ay = 0.25
        arch_pts = [(-0.25, ay, pad_z), (-0.25, ay, pad_z + 0.56), (-0.16, ay, pad_z + 0.70), (0.22, ay, pad_z + 0.70), (0.31, ay, pad_z + 0.56), (0.31, ay, pad_z)]
        for ax in (-0.25, 0.31):
            kit.box(f"Rep3ArchFoot_{ax:.2f}", (0.10, 0.11, 0.026), (ax, ay, pad_z + 0.013), mat=mats["dark_steel"], bevel=0.004, segs=1)
        for si in range(len(arch_pts) - 1):
            pa, pb = Vector(arch_pts[si]), Vector(arch_pts[si + 1])
            v = pb - pa
            rot = v.normalized().to_track_quat("Z", "Y").to_euler()
            kit.box(f"Rep3ArchSeg_{si}", (0.076, 0.088, v.length + 0.048), (pa + pb) * 0.5, rot=rot, mat=mats["light_metal"], bevel=0.008, segs=2)
            kit.box(f"Rep3ArchRib_{si}", (0.082, 0.032, v.length + 0.040), (pa + pb) * 0.5, rot=rot, mat=mats["dark_steel"], bevel=0.004, segs=1)

        kit.cyl("Rep3BcnBase", r=0.040, depth=0.018, loc=(0.03, ay, pad_z + 0.745), mat=mats["dark_steel"], verts=14)
        kit.cyl("Rep3BcnDome", r=0.032, r2=0.022, depth=0.052, loc=(0.03, ay, pad_z + 0.778), mat=mats["heal_green"], verts=14)
        shared.add_point_light("Rep3BcnPt", (0.03, ay - 0.02, pad_z + 0.80), color=(0.24, 1.0, 0.16), energy=0.65, radius=0.06)

        # Autonomous hovering quad-rotor repair drone centered at (0.02, -0.04, pad_z + 0.41)
        dr_piv = bpy.data.objects.new("Rep3DronePivot", None)
        bpy.context.scene.collection.objects.link(dr_piv)
        dr_piv.location = (0.02, -0.04, pad_z + 0.41)
        dr_piv.rotation_euler = (0.0, math.radians(6.0), math.radians(-12.0))
        def dp(o):
            o.parent = dr_piv
            return o
        dp(kit.box("Rep3DroneBody", (0.21, 0.105, 0.064), (0.0, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.014, segs=2, taper_top=(0.82, 0.78)))
        dp(kit.box("Rep3DroneSpine", (0.17, 0.062, 0.024), (-0.01, 0.0, 0.036), mat=mats["steel_grey"], bevel=0.006, segs=1))
        dp(kit.cyl("Rep3DroneLensRim", r=0.030, depth=0.022, loc=(0.105, 0.0, -0.004), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=14))
        dp(kit.cyl("Rep3DroneLens", r=0.023, depth=0.016, loc=(0.114, 0.0, -0.004), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["heal_green"], verts=14))
        for rx_o, ry_o in ((-0.125, -0.120), (0.125, -0.120), (0.125, 0.120), (-0.125, 0.120)):
            vec_arm = Vector((rx_o, ry_o, 0.0))
            dp(kit.box(f"Rep3Arm_{rx_o:.2f}_{ry_o:.2f}", (vec_arm.length, 0.020, 0.016), vec_arm * 0.5, rot=(0.0, 0.0, math.atan2(ry_o, rx_o)), mat=mats["dark_steel"], bevel=0.003, segs=1))
            dp(_build_torus_ring(f"Rep3Duct_{rx_o:.2f}_{ry_o:.2f}", (rx_o, ry_o, 0.006), 0.072, 0.012, 1.35, mats["steel_grey"], maj_segs=20, min_segs=8))
            dp(kit.cyl(f"Rep3Mot_{rx_o:.2f}_{ry_o:.2f}", r=0.018, depth=0.022, loc=(rx_o, ry_o, 0.006), mat=mats["dark_steel"], verts=10))
            dp(kit.box(f"Rep3PropA_{rx_o:.2f}_{ry_o:.2f}", (0.115, 0.014, 0.004), (rx_o, ry_o, 0.012), rot=(0.0, 0.0, 0.55), mat=mats["dark_steel"], bevel=0.001, segs=1))
            dp(kit.box(f"Rep3PropB_{rx_o:.2f}_{ry_o:.2f}", (0.115, 0.014, 0.004), (rx_o, ry_o, 0.012), rot=(0.0, 0.0, 0.55 + math.pi * 0.5), mat=mats["dark_steel"], bevel=0.001, segs=1))
        shared.add_point_light("Rep3DronePt", (0.03, -0.05, pad_z + 0.25), color=(0.24, 1.0, 0.16), energy=1.05, radius=0.08)

        # Olive telemetry cabinet at (-0.31, -0.14) + twin floor cables into arch foot
        _add_olive_control_cabinet("Rep3Cab", (-0.31, -0.14, pad_z), (0.16, 0.20, 0.24), mats, corner_facing="xp_yn_left")
        shared.add_pipe_path("Rep3CblA", [(-0.29, -0.03, pad_z + 0.02), (-0.30, 0.14, pad_z + 0.012), (-0.25, 0.22, pad_z + 0.012)], 0.010, mats["dark_steel"], verts=8)
        shared.add_pipe_path("Rep3CblB", [(-0.26, -0.03, pad_z + 0.02), (-0.26, 0.12, pad_z + 0.012), (-0.22, 0.21, pad_z + 0.012)], 0.010, mats["dark_steel"], verts=8)

        key = "repair_bay_lv3"

    add_shadow_catcher_fn(size=2.6)
    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}


# ---------------------------------------------------------------------------
# Part B: LED Floodlight Lv.1 ~ Lv.3 (528x488 4x WebP, powered -> #5EF2FF cyan)
# ---------------------------------------------------------------------------

def _add_flood_cabinet(name, loc_xyz, size_xyz, mats, two_stripes=False, dual_led=False):
    w, d, h = size_xyz
    cx, cy, z0 = loc_xyz
    kit.box(f"{name}_Plinth", (w + 0.016, d + 0.016, 0.024), (cx, cy, z0 + 0.012), mat=mats["dark_steel"], bevel=0.004, segs=1)
    kit.box(f"{name}_Body", (w, d, h - 0.020), (cx, cy, z0 + 0.020 + (h - 0.020) * 0.5), mat=mats["light_metal"], bevel=0.008, segs=2)
    kit.box(f"{name}_Cap", (w + 0.010, d + 0.010, 0.016), (cx, cy, z0 + h + 0.006), mat=mats["steel_grey"], bevel=0.004, segs=1)
    kit.box(f"{name}_LouverBack", (w * 0.62, 0.010, h * 0.34), (cx, cy - d * 0.5 + 0.002, z0 + h * 0.62), mat=mats["dark_steel"], bevel=0.002, segs=1)
    for li in range(5):
        lz = z0 + h * 0.49 + li * (h * 0.062)
        kit.box(f"{name}_Slat_{li}", (w * 0.58, 0.012, 0.007), (cx, cy - d * 0.5 - 0.002, lz), mat=mats["steel_grey"], bevel=0.001, segs=1)
    kit.box(f"{name}_Door", (0.010, d * 0.80, h * 0.80), (cx + w * 0.5 + 0.001, cy, z0 + h * 0.52), mat=mats["steel_grey"], bevel=0.002, segs=1)
    if two_stripes:
        kit.box(f"{name}_HazTop", (0.012, d * 0.78, h * 0.13), (cx + w * 0.5 + 0.004, cy, z0 + h * 0.58), mat=mats["hazard_stripes"], bevel=0.001, segs=1)
    kit.box(f"{name}_HazBot", (0.012, d * 0.78, h * 0.14), (cx + w * 0.5 + 0.004, cy, z0 + h * 0.23), mat=mats["hazard_stripes"], bevel=0.001, segs=1)

    kit.cyl(f"{name}_CyanLed", r=0.009, depth=0.010, loc=(cx + w * 0.5 + 0.005, cy + d * 0.24, z0 + h * 0.82), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=10)
    kit.box(f"{name}_BackCyanLed", (0.012, d * 0.38, 0.022), (cx - w * 0.5 - 0.004, cy, z0 + h * 0.80), mat=mats["cyan"], bevel=0.002, segs=1)
    if dual_led:
        kit.cyl(f"{name}_AmbLed", r=0.008, depth=0.010, loc=(cx + w * 0.5 + 0.005, cy + d * 0.24, z0 + h * 0.70), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["amber"], verts=10)


def _add_rect_flood_head(name, center_xyz, size_xyz, pitch_rad, yaw_rad, mats, caged=False):
    hx, hy, hz = size_xyz
    piv = bpy.data.objects.new(f"{name}_Pivot", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = center_xyz
    piv.rotation_euler = (0.0, pitch_rad, yaw_rad)
    def fp(o):
        o.parent = piv
        return o

    # Yoke arms below head
    fp(kit.box(f"{name}_YokeBar", (0.028, hy + 0.044, 0.022), (0.0, 0.0, -hz * 0.5 - 0.032), mat=mats["steel_grey"], bevel=0.003, segs=1))
    for sy in (-hy * 0.5 - 0.016, hy * 0.5 + 0.016):
        fp(kit.box(f"{name}_YokeArm_{sy:.2f}", (0.030, 0.016, hz * 0.58), (0.0, sy, -hz * 0.22), mat=mats["steel_grey"], bevel=0.002, segs=1))

    # Housing + heatsink fins + bright cyan LED emitter plate + optional wire cage
    fp(kit.box(f"{name}_Case", (hx, hy, hz), (0.0, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.010, segs=2))
    fp(kit.box(f"{name}_Bezel", (0.022, hy + 0.012, hz + 0.012), (hx * 0.45, 0.0, 0.0), mat=mats["steel_grey"], bevel=0.004, segs=1))
    fp(kit.box(f"{name}_Lens", (0.016, hy * 0.80, hz * 0.74), (hx * 0.50, 0.0, 0.0), mat=mats["cyan"], bevel=0.002, segs=1))
    n_fins = 7
    for fi in range(n_fins):
        fy = -hy * 0.36 + (hy * 0.72 * fi) / (n_fins - 1)
        fp(kit.box(f"{name}_Fin_{fi}", (0.030, 0.010, hz * 0.78), (-hx * 0.5 - 0.012, fy, 0.0), mat=mats["steel_grey"], bevel=0.001, segs=1))
    fp(kit.box(f"{name}_BackCyanBar", (0.018, hy * 0.56, 0.022), (-hx * 0.5 - 0.014, 0.0, hz * 0.34), mat=mats["cyan"], bevel=0.002, segs=1))

    if caged:
        for gz in (-hz * 0.16, hz * 0.16):
            fp(kit.box(f"{name}_CageH_{gz:.2f}", (0.010, hy * 0.86, 0.008), (hx * 0.56, 0.0, gz), mat=mats["dark_steel"], bevel=0.001, segs=1))
        for gi in range(4):
            gy = -hy * 0.30 + (hy * 0.60 * gi) / 3.0
            fp(kit.box(f"{name}_CageV_{gi}", (0.010, 0.008, hz * 0.80), (hx * 0.56, gy, 0.0), mat=mats["dark_steel"], bevel=0.001, segs=1))


def render_floodlight_level_dirs(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 132, 122, 66, 92
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=96)
    pre_objs = set(bpy.data.objects)
    mats = wind_kit.build_wind_materials(f"Fld{lv}")

    # Brighter cyan core tint for searchlight inner reflectors while keeping base #5EF2FF bezel
    m_c, nb_c, bsdf_c = kit.new_material(f"Fld{lv}_CyanCore")
    ccol = kit.hex_lin("#A6FAFF")
    nb_c._in(bsdf_c.inputs["Base Color"], ccol)
    kit.bsdf_set(bsdf_c, "Roughness", 0.12)
    kit.bsdf_set(bsdf_c, ("Emission Color", "Emission"), ccol)
    kit.bsdf_set(bsdf_c, "Emission Strength", 5.5)
    mats["cyan_core"] = m_c

    if lv == 1:
        pad_z = shared.add_foundation_pad(0.96, 0.068, mats, lv=1, stencil="01")
        mx, my = 0.03, -0.02

        # Folding steel tripod legs, footpads, spreader struts & telescoping column
        kit.cyl("Fld1MastLow", r=0.028, depth=0.32, loc=(mx, my, pad_z + 0.22), mat=mats["dark_steel"], verts=12)
        kit.cyl("Fld1MastUp", r=0.021, depth=0.28, loc=(mx, my, pad_z + 0.44), mat=mats["steel_grey"], verts=12)
        for cz in (pad_z + 0.14, pad_z + 0.35, pad_z + 0.48):
            kit.cyl(f"Fld1Collar_{cz:.2f}", r=0.034, depth=0.028, loc=(mx, my, cz), mat=mats["dark_steel"], verts=12)

        for li, deg in enumerate((-35.0, 85.0, -155.0)):
            rad = math.radians(deg)
            fx, fy = mx + math.cos(rad) * 0.22, my + math.sin(rad) * 0.22
            kit.box(f"Fld1Foot_{li}", (0.056, 0.056, 0.014), (fx, fy, pad_z + 0.007), rot=(0.0, 0.0, rad), mat=mats["dark_steel"], bevel=0.002, segs=1)
            shared.add_pipe_path(f"Fld1Leg_{li}", [(mx, my, pad_z + 0.35), (fx, fy, pad_z + 0.014)], 0.014, mats["steel_grey"], verts=10)
            shared.add_pipe_path(f"Fld1Spreader_{li}", [(mx, my, pad_z + 0.14), (mx + (fx - mx) * 0.65, my + (fy - my) * 0.65, pad_z + 0.13)], 0.009, mats["dark_steel"], verts=8)

        # Field battery box + coiled power cable + top cyan telemetry bar
        kit.box("Fld1BatBody", (0.14, 0.18, 0.11), (-0.19, 0.07, pad_z + 0.055), mat=mats["ochre_yellow"], bevel=0.008, segs=2)
        kit.box("Fld1BatLid", (0.148, 0.188, 0.026), (-0.19, 0.07, pad_z + 0.112), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Fld1BatCyanLed", (0.052, 0.026, 0.014), (-0.19, 0.07, pad_z + 0.128), mat=mats["cyan"], bevel=0.002, segs=1)
        for ci, rr in enumerate((0.088, 0.104)):
            _build_torus_ring(f"Fld1Coil_{ci}", (-0.23, -0.09, pad_z + 0.009), rr, 0.0085, 0.95, mats["dark_steel"], maj_segs=20, min_segs=8)
        shared.add_pipe_path("Fld1Cord", [(-0.18, -0.01, pad_z + 0.09), (-0.12, -0.04, pad_z + 0.012), (mx, my, pad_z + 0.08), (mx - 0.02, my, pad_z + 0.52)], 0.008, mats["dark_steel"], verts=8)

        _add_rect_flood_head("Fld1Head", (mx, my, pad_z + 0.63), (0.11, 0.26, 0.165), math.radians(15.0), math.radians(-8.0), mats, caged=True)
        shared.add_point_light("Fld1GlowPt", (0.28, -0.08, pad_z + 0.25), color=(0.35, 0.94, 1.0), energy=1.35, radius=0.09)
        key_prefix = "led_floodlight"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.98, 0.070, mats, lv=2, stencil="02")
        mx, my = 0.02, 0.0

        # Bolted circular steel base + 4 gussets + 3-section telescoping olive mast
        kit.cyl("Fld2Base", r=0.145, depth=0.022, loc=(mx, my, pad_z + 0.011), mat=mats["dark_steel"], verts=18)
        for bi in range(6):
            ang = bi * (math.pi / 3.0)
            kit.cyl(f"Fld2Bolt_{bi}", r=0.009, depth=0.016, loc=(mx + math.cos(ang) * 0.115, my + math.sin(ang) * 0.115, pad_z + 0.022), mat=mats["steel_grey"], verts=6, smooth=False)
        for gi in range(4):
            ang = gi * (math.pi * 0.5)
            fin = wind_kit._swept_prism_x(f"Fld2Gus_{gi}", 0.055, 0.135, pad_z + 0.018, pad_z + 0.130, pad_z + 0.018, pad_z + 0.030, 0.016, mats["dark_steel"], bevel_amt=0.002)
            fin.location = (mx, my, 0.0)
            fin.rotation_euler = (0.0, 0.0, ang)

        for si, (z0, z1, r) in enumerate(((0.02, 0.30, 0.056), (0.30, 0.56, 0.046), (0.56, 0.80, 0.037))):
            kit.cyl(f"Fld2Pole_{si}", r=r, depth=z1 - z0, loc=(mx, my, pad_z + (z0 + z1) * 0.5), mat=mats["olive_metal"], verts=16)
            kit.cyl(f"Fld2Collar_{si}", r=r + 0.008, depth=0.024, loc=(mx, my, pad_z + z1), mat=mats["dark_steel"], verts=16)

        # Control cabinet + floor conduit loop
        _add_flood_cabinet("Fld2Cab", (-0.27, -0.02, pad_z), (0.145, 0.215, 0.275), mats, two_stripes=True, dual_led=False)
        shared.add_pipe_path("Fld2PipeF", [(-0.27, -0.125, pad_z + 0.095), (-0.32, -0.18, pad_z + 0.05), (-0.32, -0.22, pad_z + 0.012), (0.04, -0.34, pad_z + 0.012), (0.26, -0.11, pad_z + 0.012), (0.12, -0.02, pad_z + 0.025)], 0.011, mats["dark_steel"], verts=10)
        shared.add_pipe_path("Fld2PipeT", [(-0.10, -0.22, pad_z + 0.012), (-0.04, -0.11, pad_z + 0.028)], 0.011, mats["dark_steel"], verts=10)

        # Crossbar + twin rectangular cyan floodlights
        top_z = pad_z + 0.82
        kit.box("Fld2Crossbar", (0.046, 0.48, 0.044), (mx, my, top_z), rot=(0.0, 0.0, math.radians(-8.0)), mat=mats["steel_grey"], bevel=0.005, segs=1)
        for sy in (-0.155, 0.155):
            px = mx - math.sin(math.radians(-8.0)) * sy
            py = my + math.cos(math.radians(-8.0)) * sy
            _add_rect_flood_head(f"Fld2Head_{sy:.2f}", (px + 0.01, py, top_z + 0.105), (0.11, 0.21, 0.145), math.radians(15.0), math.radians(-8.0), mats, caged=False)
        shared.add_point_light("Fld2GlowPt", (0.30, -0.06, pad_z + 0.35), color=(0.35, 0.94, 1.0), energy=1.35, radius=0.09)
        key_prefix = "led_floodlight_lv2"

    else:  # lv == 3
        pad_z = wind_kit.add_pad_square_plates(1.00, 0.074, mats)

        # 4-leg tapered olive steel lattice truss tower (z = pad_z .. pad_z + 0.86)
        b_hw, t_hw, th = 0.115, 0.056, 0.84
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                p0 = (sx * b_hw, sy * b_hw, pad_z)
                p1 = (sx * t_hw, sy * t_hw, pad_z + th)
                kit.box(f"Fld3Foot_{int(sx)}_{int(sy)}", (0.054, 0.054, 0.024), (p0[0], p0[1], pad_z + 0.012), mat=mats["dark_steel"], bevel=0.003, segs=1)
                shared.add_pipe_path(f"Fld3Leg_{int(sx)}_{int(sy)}", [p0, p1], 0.016, mats["olive_metal"], verts=8)
        for ti in range(4):
            frac0 = ti / 4.0
            frac1 = (ti + 1) / 4.0
            z0 = pad_z + frac0 * th
            z1 = pad_z + frac1 * th
            hw0 = b_hw + (t_hw - b_hw) * frac0
            hw1 = b_hw + (t_hw - b_hw) * frac1
            ring = [(-hw1, -hw1, z1), (hw1, -hw1, z1), (hw1, hw1, z1), (-hw1, hw1, z1)]
            for ei in range(4):
                c0, c1 = ring[ei], ring[(ei + 1) % 4]
                shared.add_pipe_path(f"Fld3H_{ti}_{ei}", [c0, c1], 0.009, mats["olive_metal"], verts=6)
                b0 = [(-hw0, -hw0, z0), (hw0, -hw0, z0), (hw0, hw0, z0), (-hw0, hw0, z0)][ei]
                b1 = [(-hw0, -hw0, z0), (hw0, -hw0, z0), (hw0, hw0, z0), (-hw0, hw0, z0)][(ei + 1) % 4]
                shared.add_pipe_path(f"Fld3XA_{ti}_{ei}", [b0, c1], 0.0065, mats["dark_steel"], verts=6)
                shared.add_pipe_path(f"Fld3XB_{ti}_{ei}", [b1, c0], 0.0065, mats["dark_steel"], verts=6)

        # Twin parallel cabinets + conduit
        _add_flood_cabinet("Fld3CabA", (-0.285, -0.095, pad_z), (0.150, 0.180, 0.245), mats, two_stripes=False, dual_led=True)
        _add_flood_cabinet("Fld3CabB", (-0.285, +0.115, pad_z), (0.150, 0.180, 0.245), mats, two_stripes=False, dual_led=False)
        shared.add_pipe_path("Fld3Pipe", [(-0.285, -0.185, pad_z + 0.032), (-0.34, -0.24, pad_z + 0.013), (-0.115, -0.24, pad_z + 0.013), (-0.115, -0.115, pad_z + 0.025)], 0.012, mats["dark_steel"], verts=8)

        # 2x2 quad cylindrical armored searchlights at z = pad_z + 0.84 & 1.05
        bank_piv = bpy.data.objects.new("Fld3BankPivot", None)
        bpy.context.scene.collection.objects.link(bank_piv)
        bank_piv.location = (0.01, 0.0, pad_z + 0.93)
        bank_piv.rotation_euler = (0.0, 0.0, math.radians(-8.0))
        def bp(o):
            o.parent = bank_piv
            return o
        bp(kit.box("Fld3Spine", (0.075, 0.080, 0.26), (-0.01, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.006, segs=1))
        for sy in (-0.135, 0.135):
            bp(kit.box(f"Fld3Arm_{sy:.2f}", (0.050, 0.13, 0.044), (0.0, sy * 0.55, 0.0), mat=mats["steel_grey"], bevel=0.004, segs=1))
            for sz in (-0.105, 0.105):
                hpiv = bpy.data.objects.new(f"Fld3Drum_{sy:.2f}_{sz:.2f}", None)
                bpy.context.scene.collection.objects.link(hpiv)
                hpiv.parent = bank_piv
                hpiv.location = (0.04, sy, sz)
                hpiv.rotation_euler = (0.0, math.radians(14.0), 0.0)
                def hp(o):
                    o.parent = hpiv
                    return o
                hp(kit.box(f"Fld3U_{sy:.2f}_{sz:.2f}", (0.045, 0.185, 0.022), (0.0, 0.0, -0.095), mat=mats["dark_steel"], bevel=0.002, segs=1))
                hp(kit.cyl(f"Fld3Casing_{sy:.2f}_{sz:.2f}", r=0.078, r2=0.068, depth=0.145, loc=(0.0, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["steel_grey"], verts=18))
                hp(kit.cyl(f"Fld3Bezel_{sy:.2f}_{sz:.2f}", r=0.084, depth=0.032, loc=(0.072, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=18))
                hp(kit.cyl(f"Fld3LensRim_{sy:.2f}_{sz:.2f}", r=0.068, depth=0.014, loc=(0.084, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=18))
                hp(kit.cyl(f"Fld3LensCore_{sy:.2f}_{sz:.2f}", r=0.045, depth=0.016, loc=(0.085, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan_core"], verts=16))
                # Upper protruding glare hood + rear cooling fins
                hp(kit.box(f"Fld3Visor_{sy:.2f}_{sz:.2f}", (0.062, 0.110, 0.024), (0.102, 0.0, 0.072), mat=mats["steel_grey"], bevel=0.006, segs=1))
                for fi in range(5):
                    fy = -0.044 + fi * 0.022
                    hp(kit.box(f"Fld3Fin_{sy:.2f}_{sz:.2f}_{fi}", (0.032, 0.009, 0.110), (-0.085, fy, 0.0), mat=mats["dark_steel"], bevel=0.001, segs=1))
                hp(kit.cyl(f"Fld3BackDisc_{sy:.2f}_{sz:.2f}", r=0.028, depth=0.016, loc=(-0.095, 0.0, 0.0), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["cyan"], verts=14))

        shared.add_point_light("Fld3GlowPt", (0.34, -0.06, pad_z + 0.45), color=(0.35, 0.94, 1.0), energy=1.65, radius=0.10)
        key_prefix = "led_floodlight_lv3"

    whole_piv = bpy.data.objects.new(f"Fld{lv}WholePivot", None)
    bpy.context.scene.collection.objects.link(whole_piv)
    whole_piv.location = (0.0, 0.0, 0.0)
    for obj in list(bpy.data.objects):
        if obj not in pre_objs and obj != whole_piv and obj.parent is None and not obj.name.startswith("Stencil_"):
            obj.parent = whole_piv

    add_shadow_catcher_fn(size=2.8)
    out = {}
    for d_idx in range(4):
        whole_piv.rotation_euler = (0.0, 0.0, -d_idx * (math.pi * 0.5))
        bpy.context.view_layer.update()
        key = f"{key_prefix}_d{d_idx}"
        out_path = os.path.join(out_dir, f"{key}.webp")
        bpy.context.scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        out[key] = {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
    return out
