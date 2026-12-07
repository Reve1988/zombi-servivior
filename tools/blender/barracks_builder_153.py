"""High-detail #153 Barracks / Field Tent Lv.1~4 procedural miniature builder.

Faithful to share/design/field_tent/field_tent_lv1..4_concept.jpg:
  - Camera: ortho 2:1 iso (+X, -Y, +Z), rotation (60, 0, 45) deg via setup_sprite_scene.
  - Dimensions: 128x128 logical px -> 512x512 native 4x WebP for uniform pad sizing across Lv.1~4.
  - Semantic color: Unpowered residential facility -> ZERO #5EF2FF cyan; warm #FF8C1A amber glow.
"""

import math
import os
import bpy
import bmesh

import miniature_kit as kit
import battery_builder_153 as shared


def _build_barracks_materials():
    mats = shared.build_infra_materials("Bar")

    # Canvas olive fabric (Lv.1 tent + Lv.2 rooftop tarp roll)
    m, nb, bsdf = kit.new_material("Bar_CanvasOlive")
    co = nb.coord("Object")
    base = nb.mix(nb.mr(nb.noise(co, 3.2, 2.5), 0.30, 0.70), kit.hex_lin("#6A6D4E"), kit.hex_lin("#8A8D67"))
    ao = nb.ao(0.16, samples=12)
    base = nb.mix(nb.mr(ao, 0.0, 1.0, 0.52, 0.0), base, kit.hex_lin("#2E3021"))
    nb.links.new(base, bsdf.inputs["Base Color"])
    kit.bsdf_set(bsdf, "Roughness", 0.92)
    kit.bsdf_set(bsdf, ("Specular IOR Level", "Specular"), 0.22)
    weave = nb.math(
        "ADD",
        nb.noise(nb.vmath("MULTIPLY", co, (26.0, 3.0, 3.0)), 1.0),
        nb.noise(nb.vmath("MULTIPLY", co, (3.0, 26.0, 3.0)), 1.0),
    )
    nb.links.new(nb.bump(weave, 0.18, 0.006), bsdf.inputs["Normal"])
    mats["canvas_olive"] = m

    # Dark tent interior shell
    m, nb, bsdf = kit.new_material("Bar_InteriorDark")
    nb._in(bsdf.inputs["Base Color"], kit.hex_lin("#2A1D12"))
    kit.bsdf_set(bsdf, "Roughness", 0.95)
    mats["interior_dark"] = m

    return mats


def _add_corner_sandbags(pad_z, mats, seed_base):
    spots = [
        (-0.375, -0.345, math.pi * 0.25),
        (0.375, -0.355, -math.pi * 0.25),
        (0.375, 0.355, math.pi * 0.25),
    ]
    for idx, (bx, by, rz) in enumerate(spots):
        for tier in range(2):
            shared.add_sandbag(
                f"BarBag_{idx}_{tier}",
                0.158,
                0.102,
                0.048,
                (bx + tier * 0.004, by + tier * 0.003, pad_z + 0.022 + tier * 0.040),
                rz,
                mats["sandbag"],
                seed_base + idx * 11 + tier,
            )


def _add_aframe_tent(cx, cy, z0, mats):
    """Pitched A-frame olive canvas tent with ridge overhang, parted SW doorway flaps, lantern & guy lines."""
    hx, hy, wall_h, peak_h = 0.30, 0.33, 0.16, 0.34
    bm = bmesh.new()
    # Profile at -Y (front), mid, +Y (rear)
    def ring(y, w_scale=1.0):
        px = hx * w_scale
        return [
            bm.verts.new((cx - px, cy + y, z0)),
            bm.verts.new((cx - px, cy + y, z0 + wall_h)),
            bm.verts.new((cx, cy + y, z0 + wall_h + peak_h)),
            bm.verts.new((cx + px, cy + y, z0 + wall_h)),
            bm.verts.new((cx + px, cy + y, z0)),
        ]
    r0 = ring(-hy, 1.0)
    r1 = ring(0.0, 0.98)
    r2 = ring(hy, 1.0)
    for a, b in ((r0, r1), (r1, r2)):
        for i in range(4):
            bm.faces.new([a[i], a[i + 1], b[i + 1], b[i]])
    bm.faces.new(r2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    tent = kit.mesh_obj("TentCanvasShell", bm, mats["canvas_olive"])
    kit.add_bevel(tent, 0.008, 2)

    # Interior dark recess + bright warm lantern inside -Y doorway
    kit.box("TentIntBack", (0.34, 0.24, 0.24), (cx, cy - 0.10, z0 + 0.13), mat=mats["interior_dark"], bevel=0.0, segs=1)
    kit.cyl("TentLantern", r=0.028, depth=0.075, loc=(cx - 0.025, cy - 0.245, z0 + 0.055), mat=mats["amber"], verts=12)
    kit.cyl("TentLanternCap", r=0.032, r2=0.012, depth=0.020, loc=(cx - 0.025, cy - 0.245, z0 + 0.098), mat=mats["dark_steel"], verts=12)
    shared.add_point_light("TentLanternPt", (cx, cy - 0.26, z0 + 0.11), color=(1.0, 0.62, 0.18), energy=0.65, radius=0.06)

    # Parted front tent flaps on -Y framing doorway
    for sx in (-1.0, 1.0):
        kit.box(f"TentFlap_{int(sx)}", (0.145, 0.024, 0.24), (cx + sx * 0.17, cy - hy + 0.012, z0 + 0.13), rot=(0.0, sx * 0.26, sx * -0.18), mat=mats["canvas_olive"], bevel=0.006, segs=1)
    kit.cyl("TentCenterPole", r=0.011, depth=wall_h + peak_h + 0.10, loc=(cx, cy - hy + 0.01, z0 + (wall_h + peak_h + 0.06) * 0.5), mat=mats["steel_grey"], verts=10)
    kit.cyl("TentRearPole", r=0.011, depth=wall_h + peak_h + 0.10, loc=(cx, cy + hy - 0.01, z0 + (wall_h + peak_h + 0.06) * 0.5), mat=mats["steel_grey"], verts=10)
    kit.cyl("TentRidgeBeam", r=0.012, depth=hy * 2.0 + 0.04, loc=(cx, cy, z0 + wall_h + peak_h), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["steel_grey"], verts=10)

    # 4 Guy ropes from eaves to stakes
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            shared.add_pipe_path(
                f"TentGuy_{int(sx)}_{int(sy)}",
                [(cx + sx * hx, cy + sy * (hy * 0.85), z0 + wall_h), (cx + sx * (hx + 0.11), cy + sy * (hy * 0.90), z0 + 0.015)],
                0.0055,
                mats["dark_steel"],
                verts=8,
            )

    # +X Side warm glowing window + rolled canvas flap above it
    wx = cx + hx + 0.004
    kit.box("TentSideWinFrame", (0.020, 0.145, 0.105), (wx, cy, z0 + 0.105), mat=mats["dark_steel"], bevel=0.003, segs=1)
    kit.box("TentSideWinGlow", (0.014, 0.125, 0.085), (wx + 0.006, cy, z0 + 0.105), mat=mats["amber"], bevel=0.002, segs=1)
    kit.cyl("TentRollFlap", r=0.018, depth=0.16, loc=(wx + 0.014, cy, z0 + 0.168), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["khaki_tan"], verts=12)
    shared.add_point_light("TentWinPt", (wx + 0.06, cy, z0 + 0.11), color=(1.0, 0.65, 0.22), energy=0.25, radius=0.04)


def _add_rooftop_tank(name, loc_xyz, mats):
    """Horizontal cylindrical field utility tank on steel saddle cradles."""
    x, y, z0 = loc_xyz
    for sy in (-0.085, 0.085):
        kit.box(f"{name}_Cradle_{sy:.2f}", (0.145, 0.022, 0.052), (x, y + sy, z0 + 0.026), mat=mats["dark_steel"], bevel=0.003, segs=1)
    kit.cyl(f"{name}_Drum", r=0.072, depth=0.27, loc=(x, y, z0 + 0.095), rot=(math.pi * 0.5, 0.0, 0.0), mat=mats["olive_metal"], verts=18)
    kit.cyl(f"{name}_Cap", r=0.022, depth=0.024, loc=(x, y - 0.04, z0 + 0.172), mat=mats["dark_steel"], verts=10)


def _add_vent_hood(name, loc_xyz, mats):
    """Boxed louvred exhaust hood mounted near roof ridge."""
    x, y, z0 = loc_xyz
    kit.box(f"{name}_Body", (0.115, 0.115, 0.075), (x, y, z0 + 0.036), mat=mats["steel_grey"], bevel=0.005, segs=1)
    for zi in range(4):
        kit.box(f"{name}_Slit_{zi}", (0.012, 0.088, 0.010), (x + 0.058, y, z0 + 0.018 + zi * 0.016), mat=mats["dark_steel"], bevel=0.001, segs=1)


def render_barracks_level_detailed(lv, setup_sprite_scene_fn, add_shadow_catcher_fn, out_dir, asset_rel):
    log_w, log_h, origin_x, origin_y = 128, 128, 64, 100
    setup_sprite_scene_fn(log_w, log_h, origin_y, samples=128)
    mats = _build_barracks_materials()

    if lv == 1:
        pad_z = shared.add_foundation_pad(0.94, 0.068, mats, lv=1, stencil="01", stencil_pos=(-0.295, -0.405, 0.070))
        _add_corner_sandbags(pad_z, mats, 1510)

        # Wooden pallet porch at -Y doorway + duckboards along +X edge
        kit.box("TentPorchDeck", (0.24, 0.17, 0.022), (-0.11, -0.355, pad_z + 0.011), mat=mats["wood"], bevel=0.004, segs=1)
        for pi in range(5):
            kit.box(f"DuckPlank_{pi}", (0.135, 0.044, 0.014), (0.355, -0.18 + pi * 0.082, pad_z + 0.007), mat=mats["wood"], bevel=0.002, segs=1)

        # Entrance supply crate + field backpack
        shared.add_ammo_crate("TentCrate", (0.125, 0.095, 0.075), (0.085, -0.355, pad_z + 0.038), mats["khaki_tan"], mats["wood"])
        kit.box("TentPack", (0.080, 0.068, 0.110), (0.195, -0.335, pad_z + 0.055), mat=mats["olive_metal"], bevel=0.014, segs=2)

        _add_aframe_tent(-0.025, 0.030, pad_z, mats)
        key = "field_tent"

    elif lv == 2:
        pad_z = shared.add_foundation_pad(0.94, 0.068, mats, lv=2, stencil="02", stencil_pos=(-0.035, -0.405, 0.070))
        _add_corner_sandbags(pad_z, mats, 1520)

        cx, cy = -0.02, 0.02
        sx, sy, sz = 0.68, 0.66, 0.36
        shared.add_corrugated_container("Bar2Cont", (cx, cy), pad_z, (sx, sy, sz), mats["olive_metal"], mats["steel_grey"])

        # -Y steel door + canopy + grate step
        shared.add_door_assembly("Bar2Door", "-Y", (cx - 0.11, cy - sy * 0.5, pad_z), 0.19, 0.255, mats["dark_steel"], mats["steel_grey"], mats["amber"], canopy=True, step=True)

        # +X two mullioned warm amber windows + AC condenser unit beneath left window
        rx = cx + sx * 0.5
        shared.add_mullioned_window("Bar2WinA", "+X", (rx, cy - 0.15, pad_z + 0.22), 0.15, 0.135, 2, 2, mats["dark_steel"], mats["amber"], energy=0.22)
        shared.add_mullioned_window("Bar2WinB", "+X", (rx, cy + 0.15, pad_z + 0.22), 0.15, 0.135, 2, 2, mats["dark_steel"], mats["amber"], energy=0.22)
        kit.box("Bar2ACBox", (0.068, 0.150, 0.105), (rx + 0.036, cy - 0.15, pad_z + 0.065), mat=mats["light_metal"], bevel=0.006, segs=1)
        kit.cyl("Bar2ACFan", r=0.038, depth=0.012, loc=(rx + 0.072, cy - 0.175, pad_z + 0.065), rot=(0.0, math.pi * 0.5, 0.0), mat=mats["dark_steel"], verts=14)

        # Rooftop canvas bundle, tactical case, and stove chimney
        roof_z = pad_z + sz + 0.010
        kit.box("Bar2Roll", (0.20, 0.25, 0.088), (-0.11, -0.04, roof_z + 0.042), mat=mats["khaki_tan"], bevel=0.018, segs=2)
        kit.box("Bar2RollStrapA", (0.21, 0.018, 0.094), (-0.11, -0.10, roof_z + 0.042), mat=mats["dark_steel"], bevel=0.002, segs=1)
        kit.box("Bar2RollStrapB", (0.21, 0.018, 0.094), (-0.11, 0.02, roof_z + 0.042), mat=mats["dark_steel"], bevel=0.002, segs=1)
        shared.add_ammo_crate("Bar2RoofCase", (0.14, 0.16, 0.082), (0.15, 0.11, roof_z + 0.041), mats["khaki_tan"], mats["dark_steel"])
        shared.add_capped_chimney("Bar2Chimney", (-0.06, 0.22, roof_z), 0.21, 0.024, mats)
        key = "field_tent_lv2"

    elif lv == 3:
        pad_z = shared.add_foundation_pad(0.96, 0.070, mats, lv=3, stencil="03", stencil_pos=(-0.035, -0.415, 0.072))
        _add_corner_sandbags(pad_z, mats, 1530)

        cx, cy = -0.02, 0.02
        sx, sy, wall_h, pitch_h = 0.72, 0.68, 0.34, 0.20
        kit.box("Bar3Hull", (sx, sy, wall_h), (cx, cy, pad_z + wall_h * 0.5), mat=mats["olive_metal"], bevel=0.012, segs=2)
        for px_s in (-1.0, 1.0):
            for py_s in (-1.0, 1.0):
                kit.box(f"Bar3Pillar_{int(px_s)}_{int(py_s)}", (0.040, 0.040, wall_h + 0.01), (cx + px_s * (sx * 0.5 - 0.004), cy + py_s * (sy * 0.5 - 0.004), pad_z + wall_h * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)

        # Gable roof + triangular olive gable ends
        eave_z = pad_z + wall_h
        shared.add_gable_triangle_fill("Bar3GableF", (cx, cy), eave_z, sx - 0.02, pitch_h, cy - sy * 0.5 + 0.012, mats["olive_metal"])
        shared.add_gable_triangle_fill("Bar3GableB", (cx, cy), eave_z, sx - 0.02, pitch_h, cy + sy * 0.5 - 0.012, mats["olive_metal"])
        shared.add_gable_roof("Bar3Roof", (cx, cy), eave_z, sx, sy, pitch_h, 0.045, mats["roof_metal"], mats["dark_steel"])

        # -Y Door + bulkhead warm lamp + 2 tall flanking warm windows
        fy = cy - sy * 0.5
        shared.add_door_assembly("Bar3Door", "-Y", (cx - 0.02, fy, pad_z), 0.175, 0.245, mats["dark_steel"], mats["steel_grey"], mats["amber"], canopy=False, step=True)
        kit.box("Bar3BulkLightWrap", (0.088, 0.024, 0.042), (cx - 0.02, fy - 0.010, pad_z + 0.285), mat=mats["dark_steel"], bevel=0.004, segs=1)
        kit.box("Bar3BulkLightGlow", (0.068, 0.018, 0.026), (cx - 0.02, fy - 0.018, pad_z + 0.285), mat=mats["amber"], bevel=0.002, segs=1)
        shared.add_mullioned_window("Bar3WinL", "-Y", (cx - 0.225, fy, pad_z + 0.175), 0.12, 0.155, 2, 3, mats["dark_steel"], mats["amber"], energy=0.18)
        shared.add_mullioned_window("Bar3WinR", "-Y", (cx + 0.185, fy, pad_z + 0.175), 0.12, 0.155, 2, 3, mats["dark_steel"], mats["amber"], energy=0.18)

        # +X wide 5x2 warm amber panoramic window
        shared.add_mullioned_window("Bar3SideWin", "+X", (cx + sx * 0.5, cy, pad_z + 0.185), 0.39, 0.165, 5, 2, mats["dark_steel"], mats["amber"], energy=0.25)

        # Rooftop utility tank + vent hood + chimney
        _add_rooftop_tank("Bar3Tank", (cx - 0.145, cy + 0.06, eave_z + pitch_h * 0.56), mats)
        _add_vent_hood("Bar3Vent", (cx + 0.125, cy - 0.02, eave_z + pitch_h * 0.58), mats)
        shared.add_capped_chimney("Bar3Chim", (cx + 0.16, cy + 0.23, eave_z + pitch_h * 0.52), 0.22, 0.024, mats)
        key = "field_tent_lv3"

    else:  # lv == 4
        pad_z = shared.add_foundation_pad(0.98, 0.072, mats, lv=4, stencil="04", stencil_pos=(-0.055, -0.425, 0.074))
        _add_corner_sandbags(pad_z, mats, 1540)

        # Shift main 2-story block slightly to (-X) so +X exterior steel stair & 2F balcony sit cleanly on the pad
        cx, cy = -0.075, 0.02
        sx, sy = 0.64, 0.66
        h1, belt_h, h2, pitch_h = 0.34, 0.065, 0.32, 0.19
        z_f2 = pad_z + h1 + belt_h
        eave_z = z_f2 + h2

        # 1F body + mid-floor bolted dark-steel armor belt + 2F body + corner steel pilasters
        kit.box("Bar4F1", (sx, sy, h1), (cx, cy, pad_z + h1 * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2)
        kit.box("Bar4Belt", (sx + 0.018, sy + 0.018, belt_h), (cx, cy, pad_z + h1 + belt_h * 0.5), mat=mats["dark_steel"], bevel=0.005, segs=1)
        kit.box("Bar4F2", (sx, sy, h2), (cx, cy, z_f2 + h2 * 0.5), mat=mats["olive_metal"], bevel=0.010, segs=2)
        for px_s in (-1.0, 1.0):
            for py_s in (-1.0, 1.0):
                kit.box(f"Bar4Col_{int(px_s)}_{int(py_s)}", (0.042, 0.042, h1 + belt_h + h2), (cx + px_s * (sx * 0.5 - 0.004), cy + py_s * (sy * 0.5 - 0.004), pad_z + (h1 + belt_h + h2) * 0.5), mat=mats["dark_steel"], bevel=0.004, segs=1)

        # Gable roof + gable ends
        shared.add_gable_triangle_fill("Bar4GableF", (cx, cy), eave_z, sx - 0.02, pitch_h, cy - sy * 0.5 + 0.012, mats["olive_metal"])
        shared.add_gable_triangle_fill("Bar4GableB", (cx, cy), eave_z, sx - 0.02, pitch_h, cy + sy * 0.5 - 0.012, mats["olive_metal"])
        shared.add_gable_roof("Bar4Roof", (cx, cy), eave_z, sx, sy, pitch_h, 0.045, mats["roof_metal"], mats["dark_steel"])

        # -Y 1F canopied door + 2 tall windows; 2F wide 7x2 warm window ribbon
        fy = cy - sy * 0.5
        shared.add_door_assembly("Bar4DoorF1", "-Y", (cx - 0.02, fy, pad_z), 0.165, 0.24, mats["dark_steel"], mats["steel_grey"], mats["amber"], canopy=True, step=True)
        shared.add_mullioned_window("Bar4WinF1L", "-Y", (cx - 0.205, fy, pad_z + 0.175), 0.115, 0.15, 2, 3, mats["dark_steel"], mats["amber"], energy=0.16)
        shared.add_mullioned_window("Bar4WinF1R", "-Y", (cx + 0.165, fy, pad_z + 0.175), 0.115, 0.15, 2, 3, mats["dark_steel"], mats["amber"], energy=0.16)
        shared.add_mullioned_window("Bar4WinF2", "-Y", (cx, fy, z_f2 + 0.165), 0.48, 0.15, 7, 2, mats["dark_steel"], mats["amber"], energy=0.25)

        # +X 1F wide window, 2F balcony landing + side canopied door + 2F 3x2 window, exterior staircase
        rx = cx + sx * 0.5
        shared.add_mullioned_window("Bar4SideWinF1", "+X", (rx, cy + 0.01, pad_z + 0.175), 0.34, 0.15, 4, 2, mats["dark_steel"], mats["amber"], energy=0.22)
        shared.add_mullioned_window("Bar4SideWinF2", "+X", (rx, cy - 0.13, z_f2 + 0.165), 0.24, 0.14, 3, 2, mats["dark_steel"], mats["amber"], energy=0.18)
        shared.add_door_assembly("Bar4DoorF2", "+X", (rx, cy + 0.165, z_f2 - 0.02), 0.155, 0.225, mats["dark_steel"], mats["steel_grey"], mats["amber"], canopy=True, step=False)

        # 2F Cantilevered Steel Grate Balcony & Railing on +X rear-right
        land_w, land_d, land_y = 0.145, 0.24, cy + 0.165
        kit.box("Bar4BalcDeck", (land_w, land_d, 0.024), (rx + land_w * 0.5, land_y, z_f2 - 0.012), mat=mats["steel_grey"], bevel=0.004, segs=1)
        for bx in (rx + 0.015, rx + land_w - 0.012):
            for by in (land_y - land_d * 0.44, land_y + land_d * 0.44):
                kit.cyl(f"BalcPost_{bx:.2f}_{by:.2f}", r=0.008, depth=0.12, loc=(bx, by, z_f2 + 0.06), mat=mats["dark_steel"], verts=8)
        kit.box("BalcRailOut", (0.014, land_d, 0.014), (rx + land_w - 0.012, land_y, z_f2 + 0.12), mat=mats["dark_steel"], bevel=0.002, segs=1)
        kit.box("BalcRailRear", (land_w, 0.014, 0.014), (rx + land_w * 0.5, land_y + land_d * 0.44, z_f2 + 0.12), mat=mats["dark_steel"], bevel=0.002, segs=1)

        # Exterior steel stairs ascending from -Y apron (y=-0.28, pad_z) up to +Y balcony (y=+0.05, z_f2)
        st_x = rx + 0.072
        y_bot, y_top = cy - 0.30, land_y - land_d * 0.5
        n_steps = 8
        for si in range(n_steps):
            t = (si + 0.5) / n_steps
            kit.box(f"StairTread_{si}", (0.115, 0.048, 0.014), (st_x, y_bot + (y_top - y_bot) * t, pad_z + (z_f2 - pad_z) * t), mat=mats["steel_grey"], bevel=0.002, segs=1)
        stair_ang = math.atan2(z_f2 - pad_z, y_top - y_bot)
        stair_len = math.hypot(y_top - y_bot, z_f2 - pad_z)
        mid_sy, mid_sz = (y_bot + y_top) * 0.5, (pad_z + z_f2) * 0.5
        for side_dx in (-0.058, 0.058):
            kit.box(f"StairStringer_{side_dx:.2f}", (0.016, stair_len, 0.026), (st_x + side_dx, mid_sy, mid_sz - 0.008), rot=(stair_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)
        kit.box("StairHandrail", (0.014, stair_len, 0.014), (st_x + 0.058, mid_sy, mid_sz + 0.115), rot=(stair_ang, 0.0, 0.0), mat=mats["dark_steel"], bevel=0.002, segs=1)
        for ti in (0.1, 0.5, 0.9):
            kit.cyl(f"StairRPost_{ti:.1f}", r=0.007, depth=0.12, loc=(st_x + 0.058, y_bot + (y_top - y_bot) * ti, pad_z + (z_f2 - pad_z) * ti + 0.058), mat=mats["dark_steel"], verts=8)

        # Rooftop tank + vent hood + twin chimneys
        _add_rooftop_tank("Bar4Tank", (cx - 0.13, cy + 0.04, eave_z + pitch_h * 0.56), mats)
        _add_vent_hood("Bar4Vent", (cx + 0.10, cy - 0.02, eave_z + pitch_h * 0.58), mats)
        shared.add_capped_chimney("Bar4ChimA", (cx + 0.13, cy + 0.16, eave_z + pitch_h * 0.52), 0.21, 0.021, mats)
        shared.add_capped_chimney("Bar4ChimB", (cx + 0.13, cy + 0.24, eave_z + pitch_h * 0.52), 0.19, 0.021, mats)
        key = "field_tent_lv4"

    add_shadow_catcher_fn(size=2.6)
    out_path = os.path.join(out_dir, f"{key}.webp")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"src": asset_rel + f"{key}.webp", "logW": log_w, "logH": log_h, "originX": origin_x, "originY": origin_y}
